"""Control-flow, data-flow and expression-DAG passes over TAC."""

from collections import Counter
from dataclasses import dataclass, replace

from sada.tac import Const, Instr, Ref, SadaError, evaluate

PURE = {"mov", "cast", "neg", "not", "+", "-", "*", "<", "<=", ">", ">=", "==", "!="}
FOLDABLE = PURE | {"/", "%"}
TERMINATORS = {"jmp", "jf", "jt", "ret", "unreachable"}


@dataclass
class Block:
    start: int
    code: list
    successors: set
    predecessors: set


def blocks(code):
    if not code:
        return []
    leaders = {0}
    for index, instruction in enumerate(code):
        if instruction.op == "label":
            leaders.add(index)
        if instruction.op in TERMINATORS and index + 1 < len(code):
            leaders.add(index + 1)
    starts = sorted(leaders)
    result = [Block(start, code[start:end], set(), set()) for start, end in zip(starts, starts[1:] + [len(code)])]
    labels = {block.code[0].args[0]: i for i, block in enumerate(result) if block.code[0].op == "label"}
    for index, block in enumerate(result):
        last = block.code[-1]
        if last.op in {"jmp", "jf", "jt"}:
            block.successors.add(labels[last.args[-1]])
        if last.op not in {"jmp", "ret", "unreachable"} and index + 1 < len(result):
            block.successors.add(index + 1)
        for successor in block.successors:
            result[successor].predecessors.add(index)
    return result


def cfg_listing(program):
    parts = []
    for fn in program.values():
        parts.append(f"{fn.name}")
        for index, block in enumerate(blocks(fn.code)):
            edges = ", ".join(f"B{i}" for i in sorted(block.successors)) or "(exit)"
            parts.append(f"B{index} [TAC {block.start + 1}..{block.start + len(block.code)}] -> {edges}")
            parts.extend(str(ins) for ins in block.code)
    return "\n".join(parts)


def reachable(graph):
    found = set()
    todo = [0] if graph else []
    while todo:
        block = todo.pop()
        if block not in found:
            found.add(block)
            todo.extend(graph[block].successors - found)
    return found


def kill(state, dest):
    if dest is None:
        return
    for key, value in list(state.items()):
        if key == dest or value == dest:
            del state[key]


def rewrite(ins, state):
    args = tuple(state.get(arg, arg) if isinstance(arg, Ref) else arg for arg in ins.args)
    new = replace(ins, args=args)
    if ins.op in FOLDABLE - {"mov"} and all(isinstance(arg, Const) for arg in args):
        try:
            value = evaluate(ins.op, [arg.value for arg in args], ins.dest.type)
        except SadaError:
            # Preserve operations that report a runtime error.
            return new
        return Instr("mov", ins.dest, (Const(value, ins.dest.type),), ins.line)
    return new


def transfer(ins, state):
    new = rewrite(ins, state)
    kill(state, new.dest)
    if new.op == "mov" and new.args[0] != new.dest:
        state[new.dest] = new.args[0]
    return new


def propagation(code, stats):
    graph = blocks(code)
    live = reachable(graph)
    outputs = [{} for _ in graph]
    inputs = [{} for _ in graph]
    changed = True
    rounds = 0
    while changed:
        rounds += 1
        if rounds > max(16, 2 * len(graph)):
            # For unusually complex cycles, keep propagation inside each block.
            inputs = [{} for _ in graph]
            break
        changed = False
        for index in sorted(live):
            preds = sorted(graph[index].predecessors & live)
            common = {}
            if index and preds:
                common = {ref: value for ref, value in outputs[preds[0]].items()
                          if all(outputs[p].get(ref) == value for p in preds[1:])}
            inputs[index] = common
            state = dict(common)
            for ins in graph[index].code:
                transfer(ins, state)
            if outputs[index] != state:
                changed = True
                outputs[index] = state

    result = []
    for index, block in enumerate(graph):
        state = dict(inputs[index])
        for ins in block.code:
            args = [state.get(arg, arg) if isinstance(arg, Ref) else arg for arg in ins.args]
            for old, new in zip(ins.args, args):
                if old != new:
                    stats["constant propagation" if isinstance(new, Const) else "copy propagation"] += 1
            new = transfer(ins, state)
            if new.op == "mov" and ins.op != "mov":
                stats["constant folding"] += 1
            if new.op in {"jf", "jt"} and isinstance(new.args[0], Const):
                stats["constant branches"] += 1
                if new.args[0].value == (new.op == "jt"):
                    result.append(Instr("jmp", None, (new.args[1],), new.line))
            else:
                result.append(new)
    return result


def expression_dag(code, stats=None):
    """Value-number each block. An expression node points to older value nodes."""
    result, report = [], []
    for index, block in enumerate(blocks(code)):
        nodes, values, owners, expressions = [], {}, {}, {}
        report.append(f"B{index}")

        def add(key, label, children=()):
            number = len(nodes)
            nodes.append((label, children))
            expressions[key] = number
            return number

        def value(arg):
            if arg not in values:
                values[arg] = add(("leaf", arg, len(nodes)), str(arg))
            return values[arg]

        for ins in block.code:
            dest = ins.dest
            replacement = ins
            if ins.op == "mov":
                number = value(ins.args[0])
            elif ins.op in PURE:
                children = tuple(value(arg) for arg in ins.args)
                key = (ins.op, dest.type, children)
                number = expressions[key] if key in expressions else add(key, ins.op, children)
                previous = owners.get(number, set()) - {dest}
                if previous:
                    source = min(previous, key=lambda ref: ref.name)
                    replacement = Instr("mov", dest, (source,), ins.line)
                    if stats is not None:
                        stats["DAG common subexpressions"] += 1
            elif dest is not None:
                number = add(("effect", len(nodes)), ins.op)
            if dest is not None:
                if dest in values:
                    owners.get(values[dest], set()).discard(dest)
                values[dest] = number
                owners.setdefault(number, set()).add(dest)
            result.append(replacement)
        report.extend(
            f"  n{i} = {label}" + (" (" + ", ".join(f"n{child}" for child in children) + ")" if children else "")
            for i, (label, children) in enumerate(nodes)
        )
    return result, "\n".join(report)


def strip_unreachable(code, stats):
    graph = blocks(code)
    live = reachable(graph)
    stats["unreachable instructions"] += sum(len(b.code) for i, b in enumerate(graph) if i not in live)
    return [ins for i, block in enumerate(graph) if i in live for ins in block.code]


def dead_code(code, stats):
    graph = blocks(code)
    live_in = [set() for _ in graph]
    live_out = [set() for _ in graph]
    changed = True
    while changed:
        changed = False
        for index in reversed(range(len(graph))):
            block = graph[index]
            live_out[index] = set().union(*(live_in[s] for s in block.successors))
            needed = set(live_out[index])
            for ins in reversed(block.code):
                needed.discard(ins.dest)
                needed.update(arg for arg in ins.args if isinstance(arg, Ref))
            if needed != live_in[index]:
                live_in[index] = needed
                changed = True

    result = []
    for index, block in enumerate(graph):
        needed = set(live_out[index])
        retained = []
        for ins in reversed(block.code):
            if ins.dest is not None and ins.dest not in needed and ins.op in PURE:
                stats["dead assignments"] += 1
                continue
            needed.discard(ins.dest)
            needed.update(arg for arg in ins.args if isinstance(arg, Ref))
            retained.append(ins)
        result.extend(reversed(retained))
    return result


def hoist_loop_invariants(code, stats, params):
    graph = blocks(code)
    if len(graph) < 2:
        return code
    dominators = [set(range(len(graph))) for block in graph]
    dominators[0] = {0}
    changed = True
    while changed:
        changed = False
        for i in range(1, len(graph)):
            preds = graph[i].predecessors
            common = set.intersection(*(dominators[p] for p in preds)) if preds else set()
            new = common | {i}
            if new != dominators[i]:
                dominators[i] = new
                changed = True

    loops = {}
    for tail, block in enumerate(graph):
        for head in block.successors & dominators[tail]:
            loop = {head, tail}
            todo = [tail] if tail != head else []
            while todo:
                for predecessor in graph[todo.pop()].predecessors - loop:
                    loop.add(predecessor)
                    todo.append(predecessor)
            loops.setdefault(head, set()).update(loop)

    definitions = {}
    for i, block in enumerate(graph):
        for at, ins in enumerate(block.code):
            if ins.dest:
                definitions.setdefault(ins.dest, []).append((i, at))
    for head, loop in sorted(loops.items(), key=lambda pair: len(pair[1])):
        outside = graph[head].predecessors - loop
        if len(outside) != 1:
            continue
        preheader = next(iter(outside))
        target = graph[preheader].code
        if graph[preheader].successors != {head} or target[-1].op in {"jf", "jt", "ret", "unreachable"}:
            continue
        moved = []
        for member in sorted(loop):
            for at, ins in enumerate(graph[member].code):
                if ins.op not in PURE - {"mov"} or not ins.dest.name.startswith("%t"):
                    continue
                if len(definitions[ins.dest]) != 1:
                    continue
                if any(not isinstance(arg, Const) and arg not in params and (
                    len(definitions.get(arg, [])) != 1
                    or definitions[arg][0][0] in loop
                    or definitions[arg][0][0] not in dominators[preheader]
                ) for arg in ins.args):
                    continue
                moved.append((member, at, ins))
        if moved:
            removed = {(member, at) for member, at, _ in moved}
            insertion = len(target) - (target[-1].op == "jmp")
            target[insertion:insertion] = [ins for _, _, ins in moved]
            stats["loop-invariant expressions hoisted"] += len(moved)
            # Rebuild before considering additional/nested loops.
            return hoist_loop_invariants(
                [ins for i, block in enumerate(graph) for at, ins in enumerate(block.code)
                 if (i, at) not in removed], stats, params
            )
    return code


def optimize(program):
    output, totals, dags = {}, Counter(), []
    for name, fn in program.items():
        code, dag = expression_dag(fn.code, totals)
        dags.append(name + "\n" + dag)
        code = strip_unreachable(propagation(code, totals), totals)
        stable_params = set(fn.params) - {ins.dest for ins in code}
        code = hoist_loop_invariants(code, totals, stable_params)
        while True:
            shorter = dead_code(code, totals)
            if shorter == code:
                break
            code = shorter
        output[name] = replace(fn, code=code)
    return output, dict(totals), "\n\n".join(dags)

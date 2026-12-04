"""Runnable LL(1), recursive descent and LR-family classroom demonstrations."""

import argparse
from collections import defaultdict, deque
from dataclasses import dataclass

EOF, EPS = "$", "eps"


@dataclass
class Grammar:
    start: str
    rules: list

    @property
    def nonterminals(self):
        return {lhs for lhs, _ in self.rules}

    @property
    def terminals(self):
        return {token for _, rhs in self.rules for token in rhs} - self.nonterminals | {EOF}


def grammar(start, rules):
    return Grammar(start, [(lhs, tuple(rhs.split())) for lhs, rhs in rules])


LL = grammar("E", [
    ("E", "T E_tail"), ("E_tail", "+ T E_tail"), ("E_tail", ""),
    ("T", "F T_tail"), ("T_tail", "* F T_tail"), ("T_tail", ""),
    ("F", "( E )"), ("F", "id"),
])
EXAMPLES = {
    "lr0": (grammar("S", [("S", "C C"), ("C", "c C"), ("C", "d")]), "c d d"),
    "slr": (grammar("E", [("E", "E + T"), ("E", "T"), ("T", "T * F"), ("T", "F"),
                         ("F", "( E )"), ("F", "id")]), "id + id * id"),
    "clr": (grammar("S", [("S", "L = R"), ("S", "R"), ("L", "* R"), ("L", "id"), ("R", "L")]), "id = * id"),
    "lalr": (grammar("S", [("S", "L = R"), ("S", "R"), ("L", "* R"), ("L", "id"), ("R", "L")]), "id = * id"),
    "lr1-only": (grammar("S", [("S", "a A d"), ("S", "b A e"), ("S", "a B e"), ("S", "b B d"),
                              ("A", "c"), ("B", "c")]), "a c d"),
}


def first_seq(sequence, first):
    found = set()
    for symbol in sequence:
        choices = first.get(symbol, {symbol})
        found |= choices - {EPS}
        if EPS not in choices:
            return found
    return found | {EPS}


def first_follow(g):
    first = {name: set() for name in g.nonterminals}
    follow = {name: set() for name in g.nonterminals}
    follow[g.start].add(EOF)

    while True:
        size = sum(map(len, first.values()))
        for lhs, rhs in g.rules:
            first[lhs] |= first_seq(rhs, first)
        if sum(map(len, first.values())) == size:
            break
    while True:
        size = sum(map(len, follow.values()))
        for lhs, rhs in g.rules:
            for index, name in enumerate(rhs):
                if name in follow:
                    suffix = first_seq(rhs[index + 1:], first)
                    follow[name] |= suffix - {EPS}
                    if EPS in suffix:
                        follow[name] |= follow[lhs]
        if sum(map(len, follow.values())) == size:
            return first, follow


def ll_table(g, first, follow):
    table = defaultdict(set)
    for index, (lhs, rhs) in enumerate(g.rules):
        lookahead = first_seq(rhs, first)
        for token in lookahead - {EPS} | (follow[lhs] if EPS in lookahead else set()):
            table[lhs, token].add(index)
    return table


def ll_trace(g, table, tokens):
    stack = [EOF, g.start]
    stream = deque(tokens + [EOF])
    while stack:
        print(f"stack {' '.join(stack):<28} input {' '.join(stream)}")
        top = stack.pop()
        token = stream[0]
        if top not in g.nonterminals:
            if top != token:
                return False
            stream.popleft()
        else:
            entries = table.get((top, token), set())
            if len(entries) != 1:
                return False
            lhs, rhs = g.rules[next(iter(entries))]
            print(f"  expand {lhs} -> {' '.join(rhs) or EPS}")
            stack.extend(reversed(rhs))
    return not stream


class RecursiveDescent:
    """Predictive implementation of the same unambiguous expression grammar."""

    def __init__(self, tokens):
        self.stream = deque(tokens + [EOF])

    def take(self, token):
        if self.stream[0] != token:
            raise ValueError(f"{token} chahiye, {self.stream[0]} mila")
        self.stream.popleft()

    def parse(self):
        result = self.expression()
        self.take(EOF)
        return result

    def chain(self, parse_operand, operator):
        result = parse_operand()
        while self.stream[0] == operator:
            self.take(operator)
            result = (operator, result, parse_operand())
        return result

    def expression(self):
        return self.chain(self.term, "+")

    def term(self):
        return self.chain(self.factor, "*")

    def factor(self):
        if self.stream[0] == "(":
            self.take("(")
            result = self.expression()
            self.take(")")
            return result
        self.take("id")
        return "id"


def canonical(g, lr1, first):
    by_head = defaultdict(list)
    for index, (lhs, _) in enumerate(g.rules):
        by_head[lhs].append(index)

    def closure(seed):
        found = set(seed)
        todo = list(found)
        while todo:
            rule, dot, look = todo.pop()
            _, rhs = g.rules[rule]
            if dot >= len(rhs) or rhs[dot] not in by_head:
                continue
            ahead = first_seq(rhs[dot + 1:] + (look,), first) if lr1 else {""}
            for r in by_head[rhs[dot]]:
                for token in ahead:
                    item = (r, 0, token)
                    if item not in found:
                        found.add(item)
                        todo.append(item)
        return frozenset(found)

    initial = closure([(0, 0, EOF if lr1 else "")])
    states, known, edges = [initial], {initial: 0}, {}
    for index, state in enumerate(states):
        moves = defaultdict(set)
        for rule, dot, look in state:
            _, rhs = g.rules[rule]
            if dot < len(rhs):
                moves[rhs[dot]].add((rule, dot + 1, look))
        for symbol in sorted(moves):
            target = closure(moves[symbol])
            if target not in known:
                known[target] = len(states)
                states.append(target)
            edges[index, symbol] = known[target]
    return states, edges


def merge_lr1(states, edges):
    cores, mapping, merged = {}, {}, []
    for index, state in enumerate(states):
        core = frozenset((rule, dot) for rule, dot, _ in state)
        if core not in cores:
            cores[core] = len(merged)
            merged.append(set())
        mapping[index] = cores[core]
        merged[cores[core]].update(state)
    return merged, {(mapping[origin], symbol): mapping[target] for (origin, symbol), target in edges.items()}


def lr_tables(original, mode):
    root = original.start + "'"
    g = Grammar(root, [(root, (original.start,)), *original.rules])
    first, follow = first_follow(g)
    states, edges = canonical(g, mode in {"clr", "lalr"}, first)
    if mode == "lalr":
        states, edges = merge_lr1(states, edges)
    action, goto = defaultdict(set), {}
    for (origin, symbol), target in edges.items():
        if symbol in g.nonterminals:
            goto[origin, symbol] = target
        else:
            action[origin, symbol].add(("shift", target))
    for index, state in enumerate(states):
        for rule, dot, token in state:
            lhs, rhs = g.rules[rule]
            if dot != len(rhs):
                continue
            if rule == 0:
                action[index, EOF].add(("accept", 0))
                continue
            lookaheads = g.terminals if mode == "lr0" else follow[lhs] if mode == "slr" else {token}
            for lookahead in lookaheads:
                action[index, lookahead].add(("reduce", rule))
    return g, states, action, goto


def lr_trace(g, action, goto, tokens):
    stack = [0]
    stream = deque(tokens + [EOF])
    while stream:
        index, token = stack[-1], stream[0]
        candidates = action.get((index, token), set())
        print(f"stack {stack}  input {' '.join(stream)}  action {sorted(candidates)}")
        if len(candidates) != 1:
            return False
        operation, parameter = next(iter(candidates))
        if operation == "accept":
            return True
        if operation == "shift":
            stream.popleft()
            stack.append(parameter)
        else:
            lhs, rhs = g.rules[parameter]
            if rhs:
                del stack[-len(rhs):]
            stack.append(goto[stack[-1], lhs])
            print(f"  reduce {lhs} -> {' '.join(rhs) or EPS}")
    return False


def main():
    parser = argparse.ArgumentParser(description="Sada ke parsing algorithms ki classroom demos")
    parser.add_argument("mode", choices=["ll", "rd", "lr0", "slr", "clr", "lalr"])
    parser.add_argument("--grammar", choices=EXAMPLES)
    parser.add_argument("--input", help="Space-separated tokens")
    args = parser.parse_args()
    if args.mode in {"ll", "rd"}:
        tokens = (args.input or "id + id * id").split()
        if args.mode == "rd":
            try:
                print(RecursiveDescent(tokens).parse())
                return 0
            except ValueError as exc:
                print(exc)
                return 1
        first, follow = first_follow(LL)
        table = ll_table(LL, first, follow)
        for name in sorted(LL.nonterminals):
            print(f"FIRST({name}) = {sorted(first[name])}; FOLLOW({name}) = {sorted(follow[name])}")
        for key, entries in sorted(table.items()):
            print(f"M{key} = {[LL.rules[i] for i in sorted(entries)]}")
        passed = ll_trace(LL, table, tokens)
    else:
        original, default_input = EXAMPLES[args.grammar or args.mode]
        g, states, action, goto = lr_tables(original, args.mode)
        for index, state in enumerate(states):
            print(f"I{index}")
            for rule, dot, token in sorted(state):
                lhs, rhs = g.rules[rule]
                rhs = rhs[:dot] + (".",) + rhs[dot:]
                print(f"  {rule}: {lhs} -> {' '.join(rhs)}" + (f" , {token}" if token else ""))
        for key, entries in sorted(action.items()):
            print(f"ACTION{key} = {sorted(entries)}" + ("  CONFLICT" if len(entries) > 1 else ""))
        for key, target in sorted(goto.items()):
            print(f"GOTO{key} = {target}")
        print(f"States: {len(states)} | Conflicts: {sum(len(entries) > 1 for entries in action.values())}")
        passed = lr_trace(g, action, goto, (args.input or default_input).split())
    print("Qabool" if passed else "Rad / conflict")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

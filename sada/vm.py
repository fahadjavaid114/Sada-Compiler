"""Bounded TAC interpreter for browser runs and differential tests."""

from dataclasses import dataclass
import math
import re

from sada.tac import Const, DEFAULTS, SadaError, evaluate

INT = re.compile(r"[+-]?[0-9]+\Z")
FLOAT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")


def read_value(raw, type_):
    if len(raw.encode("utf-8")) > 4095:
        raise SadaError("Input ki line bohat lambi hai")
    if type_ == "matn":
        return raw
    if type_ == "harf" and len(raw) == 1 and ord(raw) <= 127:
        return ord(raw)
    value = raw.strip(" \t\v\f\r")
    if type_ == "adad" and INT.fullmatch(value):
        number = int(value)
        if -(1 << 63) <= number < (1 << 63):
            return number
    if type_ == "ashari" and FLOAT.fullmatch(value):
        number = float(value)
        if math.isfinite(number):
            return number
    if type_ == "bool" and value in {"sach", "jhoot"}:
        return value == "sach"
    raise SadaError(f"Input ko {type_} mein nahin parh sakte")


def print_value(value, type_):
    if type_ == "bool":
        return "sach" if value else "jhoot"
    if type_ == "harf":
        return chr(value)
    if type_ == "ashari":
        return format(value, ".15g")
    return str(value)


@dataclass
class Frame:
    name: str
    locals: dict
    pc: int = 0
    return_to: object = None


def execute(program, stdin="", *, max_steps=100_000, max_output=32_768):
    lines = iter(stdin.replace("\r\n", "\n").split("\n"))
    if not stdin:
        lines = iter(())
    elif stdin.endswith("\n"):
        lines = iter(stdin.replace("\r\n", "\n")[:-1].split("\n"))
    output = []
    output_size = 0
    labels = {
        name: {ins.args[0]: i for i, ins in enumerate(fn.code) if ins.op == "label"}
        for name, fn in program.items()
    }
    stack = [Frame("<main>", {})]
    count = 0

    def index_of(array, index):
        if index < 0 or index >= len(array):
            raise SadaError(f"Array index {index} range se bahar hai (size {len(array)})")
        return index

    while stack:
        if count >= max_steps:
            raise SadaError(f"Runtime: {max_steps} steps ki had poori ho gayi")
        count += 1
        frame = stack[-1]
        ins = program[frame.name].code[frame.pc]
        frame.pc += 1
        op, dest, args = ins.op, ins.dest, ins.args

        def get(arg):
            return arg.value if isinstance(arg, Const) else frame.locals[arg]

        try:
            if op == "mov":
                frame.locals[dest] = get(args[0])
            elif op == "label":
                continue
            elif op == "jmp":
                frame.pc = labels[frame.name][args[0]]
            elif op in {"jt", "jf"}:
                if get(args[0]) == (op == "jt"):
                    frame.pc = labels[frame.name][args[1]]
            elif op == "call":
                if len(stack) >= 128:
                    raise SadaError("Function calls ki had poori ho gayi")
                name, *values = args
                stack.append(Frame(name, dict(zip(program[name].params, map(get, values))), return_to=dest))
            elif op == "ret":
                returned = get(args[0])
                stack.pop()
                if stack:
                    stack[-1].locals[frame.return_to] = returned
            elif op == "array":
                ref, size = args
                frame.locals[ref] = [DEFAULTS[ref.type]] * size
            elif op in {"load", "store", "bounds"}:
                array = get(args[0])
                index = index_of(array, get(args[1]))
                if op == "load":
                    frame.locals[dest] = array[index]
                if op == "store":
                    array[index] = get(args[2])
            elif op == "read":
                raw = next(lines, None)
                if raw is None:
                    raise SadaError("Input ki agli line chahiye")
                frame.locals[dest] = read_value(raw, dest.type)
            elif op == "print":
                line = print_value(get(args[0]), args[0].type) + "\n"
                output_size += len(line.encode("utf-8"))
                if output_size > max_output:
                    raise SadaError("Output ki had poori ho gayi")
                output.append(line)
            elif op == "unreachable":
                raise SadaError("Kaam se wapas value nahin mili")
            else:
                frame.locals[dest] = evaluate(op, list(map(get, args)), dest.type)
        except SadaError as exc:
            raise SadaError(f"Runtime, line {ins.line}: {exc}") from exc
    return "".join(output)

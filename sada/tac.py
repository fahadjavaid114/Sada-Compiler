"""Typed three-address code shared by the compiler targets."""

from dataclasses import dataclass, field
import math
import struct

NUMERIC = {"adad", "ashari"}
DEFAULTS = {"adad": 0, "ashari": 0.0, "harf": 0, "matn": "", "bool": False}


class SadaError(Exception):
    pass


@dataclass(frozen=True)
class Ref:
    name: str
    type: str


@dataclass(frozen=True, eq=False)
class Const:
    value: object
    type: str

    def key(self):
        value = struct.pack(">d", self.value) if self.type == "ashari" else self.value
        return self.type, value

    def __hash__(self):
        return hash(self.key())

    def __eq__(self, other):
        return isinstance(other, Const) and self.key() == other.key()


@dataclass(frozen=True)
class Instr:
    op: str
    dest: Ref | None
    args: tuple
    line: int = 1

    def __str__(self):
        def show(arg):
            if isinstance(arg, Ref):
                return arg.name
            if isinstance(arg, Const):
                if arg.type == "bool":
                    return "sach" if arg.value else "jhoot"
                if arg.type == "harf":
                    return repr(chr(arg.value))
                return repr(arg.value)
            return str(arg)

        if self.op == "label":
            return self.args[0] + ":"
        result = f"{self.dest.name} = " if self.dest else ""
        return "  " + result + self.op + (" " + ", ".join(map(show, self.args)) if self.args else "")


@dataclass
class Function:
    name: str
    type: str
    params: list[Ref] = field(default_factory=list)
    slots: dict[Ref, int | None] = field(default_factory=dict)
    code: list[Instr] = field(default_factory=list)


def listing(program):
    return "\n\n".join(
        f"kaam {fn.type} {fn.name}(" + ", ".join(f"{p.type} {p.name}" for p in fn.params)
        + "):\n" + "\n".join(map(str, fn.code))
        for fn in program.values()
    )


def int64(value):
    return (value + (1 << 63)) % (1 << 64) - (1 << 63)


def evaluate(op, args, type_):
    if op == "cast":
        return float(args[0])
    if op == "neg":
        result = -args[0]
    elif op == "not":
        return not args[0]
    else:
        left, right = args
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        if op == ">=":
            return left >= right
        if op == "+":
            result = left + right
        elif op == "-":
            result = left - right
        elif op == "*":
            result = left * right
        elif op in {"/", "%"}:
            if right == 0:
                raise SadaError("Zero se divide nahin kar sakte")
            if type_ == "adad":
                quotient = abs(left) // abs(right)
                if (left < 0) != (right < 0):
                    quotient = -quotient
                result = quotient if op == "/" else left - quotient * right
            else:
                result = left / right if op == "/" else (
                    float("nan") if math.isinf(left) else math.fmod(left, right)
                )
        else:
            raise ValueError(op)
    return int64(result) if type_ == "adad" else result

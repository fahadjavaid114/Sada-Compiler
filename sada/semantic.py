"""Scope, type checking, and syntax-directed translation to TAC."""

import ast
import math

from sada.tac import Const, DEFAULTS, Function, Instr, NUMERIC, Ref, SadaError

LITERALS = {"int": "adad", "float": "ashari", "char": "harf", "string": "matn", "bool": "bool"}
COMPARISONS = {"<", "<=", ">", ">=", "==", "!="}


def tag(node):
    return node[0]


def fail(node, message):
    raise SadaError(f"Semantic, line {node[1]}, column {node[2]}: {message}")


def literal(node, negative=False):
    kind, _, _, raw = node
    type_ = LITERALS[kind]
    if kind == "int":
        if len(raw.lstrip("0")) > 19:
            fail(node, "Integer signed 64-bit range se bahar hai")
        value = int(raw.lstrip("0") or "0")
        if negative:
            value = -value
        if not -(1 << 63) <= value < (1 << 63):
            fail(node, "Integer signed 64-bit range se bahar hai")
    elif kind == "float":
        value = float(raw)
        if not math.isfinite(value):
            fail(node, "Float literal finite hona chahiye")
    elif kind in {"char", "string"}:
        value = ast.literal_eval(raw)
        if kind == "char":
            value = ord(value)
            if value > 127:
                fail(node, "Harf ASCII hona chahiye")
        elif "\x00" in value:
            fail(node, "Matn mein NUL allowed nahin")
    else:
        value = raw == "sach"
    return Const(value, type_)


class Translation:
    def __init__(self, signatures, name, result, params):
        self.signatures = signatures
        self.fn = Function(name, result)
        self.scopes = [{}]
        self.serial = 0
        for param in params:
            ref = self.declare(param, param[4][3])
            self.fn.params.append(ref)

    def temp(self, type_, prefix="t"):
        self.serial += 1
        ref = Ref(f"%{prefix}{self.serial}", type_)
        self.fn.slots[ref] = None
        return ref

    def label(self, prefix):
        self.serial += 1
        return f"{prefix}_{self.serial}"

    def emit(self, node, op, dest=None, *args):
        self.fn.code.append(Instr(op, dest, args, node[1]))
        return dest

    def declare(self, node, type_, size=None):
        name = node[3]
        if name in self.scopes[-1]:
            fail(node, f"'{name}' isi scope mein pehle declare hua hai")
        self.serial += 1
        ref = Ref(f"${name}.{self.serial}", type_)
        self.scopes[-1][name] = ref
        self.fn.slots[ref] = size
        return ref

    def find(self, node):
        for scope in reversed(self.scopes):
            if node[3] in scope:
                return scope[node[3]]
        fail(node, f"'{node[3]}' declare nahin hua")

    def convert(self, node, value, wanted):
        if value.type == wanted:
            return value
        if value.type == "adad" and wanted == "ashari":
            return self.emit(node, "cast", self.temp(wanted), value)
        fail(node, f"{wanted} chahiye, {value.type} mila")

    def condition(self, node):
        return self.convert(node, self.expr(node), "bool")

    def lhs(self, node):
        ref = self.find(node)
        is_array = self.fn.slots[ref] is not None
        if is_array != (tag(node) == "index"):
            fail(node, "Array index chahiye" if is_array else "Is naam par array index nahin lag sakta")
        index = self.convert(node[4], self.expr(node[4]), "adad") if is_array else None
        return ref, index

    def expr(self, node):
        kind, _, _, text, *children = node
        if kind in LITERALS:
            return literal(node)
        if kind in {"var", "index"}:
            ref, index = self.lhs(node)
            dest = self.temp(ref.type)
            if index is None:
                return self.emit(node, "mov", dest, ref)
            return self.emit(node, "load", dest, ref, index)
        if kind == "call":
            if text not in self.signatures:
                fail(node, f"Kaam '{text}' declare nahin hua")
            result, params = self.signatures[text]
            arguments = children[0][4:]
            if len(arguments) != len(params):
                fail(node, f"'{text}' ke liye {len(params)} arguments chahiye")
            values = [self.convert(arg, self.expr(arg), expected) for arg, expected in zip(arguments, params)]
            return self.emit(node, "call", self.temp(result), text, *values)
        if kind == "un":
            if text == "-" and tag(children[0]) == "int":
                return literal(children[0], negative=True)
            value = self.expr(children[0])
            if text == "nahin":
                return self.emit(node, "not", self.temp("bool"), self.convert(node, value, "bool"))
            if value.type not in NUMERIC:
                fail(node, "Unary minus ko number chahiye")
            return self.emit(node, "neg", self.temp(value.type), value)
        left_node, right_node = children
        if text in {"aur", "ya"}:
            out = self.temp("bool", "logic")
            done = self.label("logic_done")
            left = self.condition(left_node)
            self.emit(node, "mov", out, left)
            self.emit(node, "jf" if text == "aur" else "jt", None, left, done)
            self.emit(node, "mov", out, self.condition(right_node))
            self.emit(node, "label", None, done)
            return out
        left, right = self.expr(left_node), self.expr(right_node)
        if left.type in NUMERIC and right.type in NUMERIC:
            common = "ashari" if "ashari" in {left.type, right.type} else "adad"
            left = self.convert(left_node, left, common)
            right = self.convert(right_node, right, common)
        elif left.type == right.type and (text in {"==", "!="} or (
            left.type == "harf" and text in COMPARISONS
        )):
            common = left.type
        else:
            fail(node, f"Operator '{text}' {left.type} aur {right.type} ke liye durust nahin")
        result = "bool" if text in COMPARISONS else common
        return self.emit(node, text, self.temp(result), left, right)

    def block(self, statements, scoped=True):
        if scoped:
            self.scopes.append({})
        returned = False
        for statement in statements:
            statement_returns = self.statement(statement)
            returned = returned or statement_returns
        if scoped:
            self.scopes.pop()
        return returned

    def statement(self, node):
        kind, _, _, text, *children = node
        if kind in {"decl", "array"}:
            type_ = children[0][3]
            if kind == "decl":
                init = children[1]
                value = Const(DEFAULTS[type_], type_) if tag(init) == "empty" else self.convert(init, self.expr(init), type_)
                ref = self.declare(node, type_)
                self.emit(node, "mov", ref, value)
            else:
                size = literal(children[1]).value
                if not 1 <= size <= 1024:
                    fail(children[1], "Array size 1 se 1024 ke darmiyan chahiye")
                initializers = children[2][4:]
                if len(initializers) > size:
                    fail(node, "Array ke size se zyada initial values hain")
                values = [self.convert(item, self.expr(item), type_) for item in initializers]
                ref = self.declare(node, type_, size)
                self.emit(node, "array", None, ref, size)
                for index, value in enumerate(values):
                    self.emit(node, "store", None, ref, Const(index, "adad"), value)
        elif kind in {"assign", "read"}:
            ref, index = self.lhs(children[0])
            if kind == "read":
                if index is not None:
                    self.emit(node, "bounds", None, ref, index)
                value = self.emit(node, "read", self.temp(ref.type))
            else:
                value = self.convert(children[1], self.expr(children[1]), ref.type)
            if index is None:
                self.emit(node, "mov", ref, value)
            else:
                self.emit(node, "store", None, ref, index, value)
        elif kind == "print":
            self.emit(node, "print", None, self.expr(children[0]))
        elif kind == "discard":
            self.expr(children[0])
        elif kind == "block":
            return self.block(children)
        elif kind == "return":
            if self.fn.name == "<main>":
                fail(node, "'wapas' sirf kaam ke andar chalega")
            value = self.convert(children[0], self.expr(children[0]), self.fn.type)
            self.emit(node, "ret", None, value)
            return True
        elif kind == "if":
            condition, yes, no = children
            otherwise, done = self.label("warna"), self.label("agar_done")
            self.emit(node, "jf", None, self.condition(condition), otherwise)
            yes_returns = self.statement(yes)
            self.emit(node, "jmp", None, done)
            self.emit(node, "label", None, otherwise)
            no_returns = self.statement(no)
            self.emit(node, "label", None, done)
            return yes_returns and no_returns
        elif kind == "switch":
            return self.switch(node, *children)
        elif kind == "while":
            test, body = children
            start, done = self.label("jabtak"), self.label("jabtak_done")
            self.emit(node, "label", None, start)
            self.emit(node, "jf", None, self.condition(test), done)
            self.statement(body)
            self.emit(node, "jmp", None, start)
            self.emit(node, "label", None, done)
        elif kind == "do":
            body, test = children
            start = self.label("karo")
            self.emit(node, "label", None, start)
            returned = self.statement(body)
            self.emit(node, "jt", None, self.condition(test), start)
            return returned
        elif kind == "for":
            init, test, step, body = children
            self.scopes.append({})
            self.statement(init)
            start, done = self.label("gin"), self.label("gin_done")
            self.emit(node, "label", None, start)
            self.emit(node, "jf", None, self.condition(test), done)
            self.statement(body)
            self.statement(step)
            self.emit(node, "jmp", None, start)
            self.emit(node, "label", None, done)
            self.scopes.pop()
        elif kind != "empty":
            raise ValueError(kind)
        return False

    def switch(self, node, expression, cases, fallback):
        value = self.expr(expression)
        if value.type not in {"adad", "harf", "matn", "bool"}:
            fail(expression, "chuno ke liye adad, harf, matn ya bool chahiye")
        done = self.label("chuno_done")
        scheduled = []
        seen = set()
        for case in cases[4:]:
            case_node, body = case[4:]
            if tag(case_node) == "un":
                constant = literal(case_node[4], negative=True)
            else:
                constant = literal(case_node)
            if constant.type != value.type:
                fail(case_node, "case literal ki type chuno expression jaisi honi chahiye")
            if constant in seen:
                fail(case_node, "Yeh case pehle se maujood hai")
            seen.add(constant)
            label = self.label("case")
            match = self.emit(case, "==", self.temp("bool"), value, constant)
            self.emit(case, "jt", None, match, label)
            scheduled.append((label, body))
        default_returns = self.statement(fallback)
        self.emit(node, "jmp", None, done)
        all_return = default_returns
        for label, body in scheduled:
            self.emit(body, "label", None, label)
            body_returns = self.statement(body)
            all_return = all_return and body_returns
            self.emit(body, "jmp", None, done)
        self.emit(node, "label", None, done)
        return all_return


def lower(tree):
    signatures = {}
    for node in tree[4:]:
        if tag(node) == "fn":
            name = node[3]
            if name in signatures:
                fail(node, f"Kaam '{name}' pehle declare hua hai")
            signatures[name] = (node[4][3], [param[4][3] for param in node[5][4:]])

    program = {}
    for node in tree[4:]:
        if tag(node) == "fn":
            name = node[3]
            tr = Translation(signatures, name, signatures[name][0], node[5][4:])
            if not tr.block(node[6][4:], scoped=False):
                fail(node, f"Kaam '{name}' ke har raaste par wapas chahiye")
            tr.emit(node, "unreachable")
            program[name] = tr.fn
    main = Translation(signatures, "<main>", "adad", [])
    main.block([node for node in tree[4:] if tag(node) != "fn"], scoped=False)
    main.emit(tree, "ret", None, Const(0, "adad"))
    program[main.fn.name] = main.fn
    return program

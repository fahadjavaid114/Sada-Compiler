"""Lower TAC to textual LLVM IR using a small, typed instruction selector."""

from collections import Counter
import struct

from sada.optimizer import blocks
from sada.tac import Const, Ref

TYPES = {"adad": "i64", "ashari": "double", "harf": "i8", "matn": "ptr", "bool": "i1"}
CMP = {"==", "!=", "<", "<=", ">", ">="}
INT_CMP = {"==": "eq", "!=": "ne", "<": "slt", "<=": "sle", ">": "sgt", ">=": "sge"}
FLOAT_CMP = {"==": "oeq", "!=": "une", "<": "olt", "<=": "ole", ">": "ogt", ">=": "oge"}
INTEGER = {"+": "add", "-": "sub", "*": "mul"}
FLOAT = {"+": "fadd", "-": "fsub", "*": "fmul", "/": "fdiv", "%": "frem"}


class Emitter:
    def __init__(self, fuse=True):
        self.globals = {}
        self.instructions = Counter()
        self.fused = 0
        self.temporary_registers = {}
        self.fuse = fuse

    def line(self, statement):
        operation = statement.split(" = ")[-1].split()[0]
        self.instructions[operation] += 1
        self.body.append("  " + statement)

    def result(self, expression):
        self.counter += 1
        register = f"%v{self.counter}"
        self.line(f"{register} = {expression}")
        return register

    def slot(self, operand):
        return self.slots[operand]

    def value(self, operand):
        if isinstance(operand, Ref):
            return self.result(f"load {TYPES[operand.type]}, ptr {self.slot(operand)}")
        if operand.type == "matn":
            if not operand.value:
                return "null"
            data = operand.value.encode("utf-8") + b"\x00"
            return self.globals.setdefault(data, f"@sada_str_{len(self.globals)}")
        if operand.type == "ashari":
            bits = struct.pack(">d", operand.value).hex().upper()
            return "0x" + bits
        return str(int(operand.value))

    def typed(self, operand):
        return f"{TYPES[operand.type]} {self.value(operand)}"

    def store(self, ref, register):
        if ref.name.startswith("%t") and register.startswith("%v"):
            self.temporary_registers[f"{self.name} {ref.name}"] = register
        self.line(f"store {TYPES[ref.type]} {register}, ptr {self.slot(ref)}")

    def address(self, array, index, line):
        size = self.fn.slots[array]
        checked = self.result(f"call i64 @sada_bounds({self.typed(index)}, i64 {size}, i32 {line})")
        return self.result(f"getelementptr inbounds [{size} x {TYPES[array.type]}], ptr {self.slot(array)}, i64 0, i64 {checked}")

    def comparison(self, ins):
        a, b = ins.args
        left, right = self.value(a), self.value(b)
        if a.type == "ashari":
            return self.result(f"fcmp {FLOAT_CMP[ins.op]} double {left}, {right}")
        if a.type == "matn":
            equal = self.result(f"call i8 @sada_equal(ptr {left}, ptr {right})")
            predicate = "ne" if ins.op == "==" else "eq"
            return self.result(f"icmp {predicate} i8 {equal}, 0")
        return self.result(f"icmp {INT_CMP[ins.op]} {TYPES[a.type]} {left}, {right}")

    def instruction(self, ins, next_block, branch_condition=None):
        op, dest, args = ins.op, ins.dest, ins.args
        if op == "label":
            return
        if op == "mov":
            self.store(dest, self.value(args[0]))
        elif op == "cast":
            self.store(dest, self.result(f"sitofp {self.typed(args[0])} to double"))
        elif op == "neg":
            value = self.value(args[0])
            formula = f"fneg double {value}" if dest.type == "ashari" else f"sub i64 0, {value}"
            self.store(dest, self.result(formula))
        elif op == "not":
            self.store(dest, self.result(f"xor {self.typed(args[0])}, true"))
        elif op in CMP:
            self.store(dest, self.comparison(ins))
        elif op in {"+", "-", "*", "/", "%"}:
            left, right = self.value(args[0]), self.value(args[1])
            if op in {"/", "%"}:
                operation = "rem" if op == "%" else "div"
                if dest.type == "adad":
                    self.store(dest, self.result(f"call i64 @sada_{operation}(i64 {left}, i64 {right}, i32 {ins.line})"))
                    return
                self.line(f"call void @sada_float_check(double {right}, i32 {ins.line})")
            opcode = FLOAT[op] if dest.type == "ashari" else INTEGER[op]
            self.store(dest, self.result(f"{opcode} {TYPES[dest.type]} {left}, {right}"))
        elif op == "array":
            ref, size = args
            self.line(f"store [{size} x {TYPES[ref.type]}] zeroinitializer, ptr {self.slot(ref)}")
        elif op in {"load", "store", "bounds"}:
            ref, index, *rest = args
            if op == "bounds":
                size = self.fn.slots[ref]
                self.line(f"call i64 @sada_bounds({self.typed(index)}, i64 {size}, i32 {ins.line})")
            else:
                address = self.address(ref, index, ins.line)
                if op == "load":
                    self.store(dest, self.result(f"load {TYPES[ref.type]}, ptr {address}"))
                else:
                    value = self.typed(rest[0])
                    self.line(f"store {value}, ptr {address}")
        elif op == "call":
            name, *operands = args
            values = ", ".join(map(self.typed, operands))
            self.store(dest, self.result(f"call {TYPES[dest.type]} @sada_fn_{name}({values})"))
        elif op == "print":
            arg = args[0]
            value = self.typed(arg)
            if arg.type == "bool":
                value = "i8 " + self.result(f"zext {value} to i8")
            self.line(f"call void @sada_print_{arg.type}({value})")
        elif op == "read":
            type_ = "i8" if dest.type == "bool" else TYPES[dest.type]
            value = self.result(f"call {type_} @sada_read_{dest.type}(i32 {ins.line})")
            if dest.type == "bool":
                value = self.result(f"trunc i8 {value} to i1")
            self.store(dest, value)
        elif op == "jmp":
            self.line(f"br label %{self.labels[args[0]]}")
        elif op in {"jt", "jf"}:
            target = self.labels[args[1]]
            yes, no = (target, next_block) if op == "jt" else (next_block, target)
            condition = branch_condition or self.value(args[0])
            self.line(f"br i1 {condition}, label %{yes}, label %{no}")
        elif op == "ret":
            self.line("ret i32 0" if self.name == "<main>" else f"ret {self.typed(args[0])}")
        elif op == "unreachable":
            self.line("unreachable")
        else:
            raise ValueError(op)

    def function(self, fn):
        self.fn = fn
        self.name = fn.name
        self.counter = 0
        graph = blocks(fn.code)
        self.labels = {b.code[0].args[0]: f"b{i}" for i, b in enumerate(graph) if b.code[0].op == "label"}
        self.slots = {ref: f"%s{i}" for i, ref in enumerate(fn.slots)}
        self.body = []
        for ref, size in fn.slots.items():
            type_ = TYPES[ref.type]
            storage = type_ if size is None else f"[{size} x {type_}]"
            self.line(f"{self.slot(ref)} = alloca {storage}")
        for i, param in enumerate(fn.params):
            self.store(param, f"%p{i}")
        self.line("br label %b0")
        uses = Counter(arg for ins in fn.code for arg in ins.args if isinstance(arg, Ref))
        for i, block in enumerate(graph):
            self.body.append(f"b{i}:")
            next_block = f"b{i + 1}"
            branch = None
            code = block.code
            fused = (
                self.fuse and len(code) >= 2 and code[-2].op in CMP and code[-1].op in {"jt", "jf"}
                and code[-1].args[0] == code[-2].dest and uses[code[-2].dest] == 1
            )
            for ins in code[:-2] if fused else code:
                self.instruction(ins, next_block)
            if fused:
                branch = self.comparison(code[-2])
                self.temporary_registers[f"{self.name} {code[-2].dest.name}"] = branch
                self.instruction(code[-1], next_block, branch_condition=branch)
                self.fused += 1
            if code[-1].op not in {"jf", "jt", "jmp", "ret", "unreachable"}:
                self.line(f"br label %{next_block}" if i + 1 < len(graph) else "unreachable")
        name = "main" if fn.name == "<main>" else "sada_fn_" + fn.name
        result = "i32" if fn.name == "<main>" else TYPES[fn.type]
        params = ", ".join(f"{TYPES[p.type]} %p{i}" for i, p in enumerate(fn.params))
        linkage = "" if fn.name == "<main>" else "internal "
        return f"define {linkage}{result} @{name}({params}) {{\nentry:\n" + "\n".join(self.body) + "\n}"

    def emit(self, program):
        functions = [self.function(fn) for fn in program.values()]
        declarations = [
            "declare i8 @sada_equal(ptr, ptr)",
            "declare i64 @sada_bounds(i64, i64, i32)",
            "declare i64 @sada_div(i64, i64, i32)",
            "declare i64 @sada_rem(i64, i64, i32)",
            "declare void @sada_float_check(double, i32)",
        ]
        for type_, llvm in TYPES.items():
            llvm = "i8" if type_ == "bool" else llvm
            declarations.extend([f"declare {llvm} @sada_read_{type_}(i32)", f"declare void @sada_print_{type_}({llvm})"])
        strings = []
        for data, label in self.globals.items():
            encoded = "".join(f"\\{byte:02X}" for byte in data)
            strings.append(f'{label} = private unnamed_addr constant [{len(data)} x i8] c"{encoded}"')
        module = ['; Sada: optimized TAC to LLVM IR', 'source_filename = "sada"', *strings, *declarations, *functions]
        weights = {"alloca": 0, "call": 5, "load": 2, "store": 2, "fmul": 3, "fdiv": 8, "frem": 8}
        estimated_cost = sum(count * weights.get(op, 1) for op, count in self.instructions.items())
        report = {
            "ir_instruction_counts": dict(self.instructions),
            "estimated_cost": estimated_cost,
            "compare_branch_pairs": self.fused,
            "temporary_to_llvm_register": self.temporary_registers,
        }
        return "\n\n".join(module) + "\n", report

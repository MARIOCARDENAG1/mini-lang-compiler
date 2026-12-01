"""Phase 4: Three-Address Code (TAC) generator from the semantically annotated AST."""

COMPARISONS: set[str] = {"<", "<=", ">", ">=", "==", "!="}


class TACGenerator:
    """Translates an annotated Mini-Lang AST into flat Three-Address Code."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self._temp_counter = 0
        self._label_counter = 0

    def new_temp(self) -> str:
        self._temp_counter += 1
        return f"t{self._temp_counter}"

    def new_label(self) -> str:
        self._label_counter += 1
        return f"L{self._label_counter}"

    def emit(self, instruction: str) -> None:
        self.lines.append(instruction)

    def place(self, label: str) -> None:
        self.lines.append(f"{label}:")

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------

    def statement(self, node: dict) -> None:
        method = getattr(self, f"gen_{node['node']}")
        method(node)

    def gen_Program(self, node: dict) -> None:
        for stmt in node["statements"]:
            self.statement(stmt)

    def gen_Block(self, node: dict) -> None:
        for stmt in node["statements"]:
            self.statement(stmt)

    def gen_Declaration(self, node: dict) -> None:
        default = "0" if node["var_type"] == "int" else "false"
        self.emit(f"{node['storage']} := {default}")

    def gen_Assignment(self, node: dict) -> None:
        rhs = self.expression(node["value"])
        self.emit(f"{node['storage']} := {rhs}")

    def gen_Print(self, node: dict) -> None:
        val = self.expression(node["value"])
        self.emit(f"print {val}")

    def condition(self, node: dict) -> str:
        """Format guard expression placed between 'if'/'ifFalse' and 'goto'."""
        if node["node"] == "BinaryOp" and node["operator"] in COMPARISONS:
            left = self.expression(node["left"])    # Fold direct comparisons into the
            right = self.expression(node["right"])  # jump to avoid an extra bool temp
            return f"{left} {node['operator']} {right}"
        return self.expression(node)                # Fallback: boolean var or temp

    def gen_While(self, node: dict) -> None:
        start, end = self.new_label(), self.new_label()
        self.place(start)                           # Loop header label (Lstart:)
        cond = self.condition(node["condition"])    # Re-evaluate guard each iteration
        self.emit(f"ifFalse {cond} goto {end}")     # Exit loop when guard is false
        self.statement(node["body"])
        self.emit(f"goto {start}")                  # Unconditional back-edge
        self.place(end)                             # Loop exit label (Lend:)

    def gen_If(self, node: dict) -> None:
        if node.get("else_branch") is None:
            end = self.new_label()
            cond = self.condition(node["condition"])
            self.emit(f"ifFalse {cond} goto {end}")
            self.statement(node["then_branch"])
            self.place(end)
            return

        then_lbl, end_lbl = self.new_label(), self.new_label()
        cond = self.condition(node["condition"])
        self.emit(f"if {cond} goto {then_lbl}")
        self.statement(node["else_branch"])
        self.emit(f"goto {end_lbl}")
        self.place(then_lbl)
        self.statement(node["then_branch"])
        self.place(end_lbl)

    # ------------------------------------------------------------------
    # Expressions (post-order walk returning an operand string)
    # ------------------------------------------------------------------

    def expression(self, node: dict) -> str:
        kind = node["node"]
        if kind == "IntegerLiteral":
            return str(node["value"])
        if kind == "BooleanLiteral":
            return "true" if node["value"] else "false"
        if kind == "Identifier":
            return node["storage"]
        if kind == "UnaryOp":
            operand = self.expression(node["operand"])
            dst = self.new_temp()
            self.emit(f"{dst} := {node['operator']} {operand}")
            return dst
        if kind == "BinaryOp":
            op = node["operator"]
            if op == "&&":
                dst = self.new_temp()
                end = self.new_label()
                left = self.expression(node["left"])
                self.emit(f"{dst} := {left}")
                self.emit(f"ifFalse {dst} goto {end}")
                right = self.expression(node["right"])
                self.emit(f"{dst} := {right}")
                self.place(end)
                return dst
            if op == "||":
                dst = self.new_temp()
                end = self.new_label()
                left = self.expression(node["left"])
                self.emit(f"{dst} := {left}")
                self.emit(f"if {dst} goto {end}")
                right = self.expression(node["right"])
                self.emit(f"{dst} := {right}")
                self.place(end)
                return dst
            left = self.expression(node["left"])
            right = self.expression(node["right"])
            dst = self.new_temp()
            self.emit(f"{dst} := {left} {op} {right}")
            return dst
        raise ValueError(f"Unsupported expression node kind: {kind!r}")


def generate(annotated_ast: dict) -> list[str]:
    """Generate Three-Address Code lines from a semantically validated AST."""
    gen = TACGenerator()
    gen.statement(annotated_ast)
    return gen.lines

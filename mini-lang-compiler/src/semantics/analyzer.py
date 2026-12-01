"""Phase 3: Static semantic analyzer with block scopes, R1-R4 rules, and storage renaming."""

import copy
from dataclasses import dataclass
import re
from typing import Optional

from src.common import Diagnostic

_RESERVED_TEMP_RE = re.compile(r"^t\d+$")
_ARITH_OPS = {"+", "-", "*", "/", "%"}
_REL_OPS = {"<", "<=", ">", ">="}
_EQ_OPS = {"==", "!="}
_LOGICAL_OPS = {"&&", "||"}


@dataclass
class SymbolEntry:
    """Symbol table record for a declared variable in a lexical scope."""

    name: str
    var_type: str
    scope: int
    storage: str
    line: int
    column: int
    used: bool = False
    assigned: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.var_type,
            "scope": self.scope,
            "storage": self.storage,
            "declared": f"{self.line}:{self.column}",
            "used": "yes" if self.used else "no",
        }


class SemanticAnalyzer:
    """Enforces Mini-Lang static semantics (rules R1-R4) and annotates AST nodes."""

    def __init__(self) -> None:
        self.scopes: list[dict[str, SymbolEntry]] = []
        self.all_symbols: list[SymbolEntry] = []
        self.used_storage: set[str] = set()
        self.errors: list[Diagnostic] = []
        self.warnings: list[Diagnostic] = []

    def _allocate_storage(self, name: str) -> str:
        """Assign a unique flat storage identifier that never collides with t<N>."""
        if not _RESERVED_TEMP_RE.match(name) and name not in self.used_storage:
            self.used_storage.add(name)
            return name
        idx = 1
        while True:
            candidate = f"{name}_{idx}"
            if not _RESERVED_TEMP_RE.match(candidate) and candidate not in self.used_storage:
                self.used_storage.add(candidate)
                return candidate
            idx += 1

    def _push_scope(self) -> None:
        self.scopes.append({})

    def _pop_scope(self) -> None:
        frame = self.scopes.pop()
        for sym in frame.values():
            if not sym.used:
                self.warnings.append(
                    Diagnostic(
                        phase="semantic",
                        line=sym.line,
                        column=sym.column,
                        message=f"unused variable {sym.name!r}",
                        severity="warning",
                    )
                )

    def _lookup(self, name: str) -> Optional[SymbolEntry]:
        for frame in reversed(self.scopes):
            if name in frame:
                return frame[name]
        return None

    # ------------------------------------------------------------------
    # Statement visitors
    # ------------------------------------------------------------------

    def visit(self, node: dict) -> Optional[str]:
        method = getattr(self, f"visit_{node['node']}")
        return method(node)

    def visit_Program(self, node: dict) -> None:
        self._push_scope()
        for stmt in node["statements"]:
            self.visit(stmt)
        self._pop_scope()

    def visit_Block(self, node: dict) -> None:
        self._push_scope()
        for stmt in node["statements"]:
            self.visit(stmt)
        self._pop_scope()

    def visit_Declaration(self, node: dict) -> None:
        name = node["name"]
        var_type = node["var_type"]
        current_frame = self.scopes[-1]
        scope_depth = len(self.scopes) - 1

        # Rule R2: No duplicate identifier in the same scope
        if name in current_frame:
            prev = current_frame[name]
            self.errors.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=(
                        f"duplicate declaration of {name!r} in the same scope "
                        f"(previously declared at {prev.line}:{prev.column})"
                    ),
                    hint="rename the variable or remove the duplicate declaration",
                )
            )
            node["storage"] = prev.storage
            return

        # Check shadowing against outer scopes (non-fatal warning)
        outer = self._lookup(name)
        if outer is not None:
            self.warnings.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=(
                        f"variable {name!r} shadows outer declaration at {outer.line}:{outer.column}"
                    ),
                    severity="warning",
                )
            )

        storage = self._allocate_storage(name)
        entry = SymbolEntry(
            name=name,
            var_type=var_type,
            scope=scope_depth,
            storage=storage,
            line=node["line"],
            column=node["column"],
        )
        current_frame[name] = entry
        self.all_symbols.append(entry)
        node["storage"] = storage

    def visit_Assignment(self, node: dict) -> None:
        target = node["target"]
        sym = self._lookup(target)
        val_type = self.visit(node["value"])

        # Rule R1: Declaration before use
        if sym is None:
            self.errors.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=f"undeclared identifier {target!r}",
                    hint=f"declare {target!r} first, e.g. 'int {target};'",
                )
            )
            node["storage"] = target
            return

        sym.used = True
        sym.assigned = True
        node["storage"] = sym.storage

        # Rule R3: Type consistency in assignment (skip if RHS already failed)
        if val_type is not None and val_type != sym.var_type:
            article = "an" if val_type == "int" else "a"
            self.errors.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=(
                        f"type mismatch: cannot assign {article} {val_type} value "
                        f"to {target!r} of type {sym.var_type}"
                    ),
                )
            )

    def _check_condition(self, cond_node: dict, construct: str) -> None:
        """Rule R4: Conditions in if and while statements must have type bool."""
        cond_type = self.visit(cond_node)
        if cond_type is not None and cond_type != "bool":
            hint = "use a comparison, e.g. (x != 0)" if cond_type == "int" else None
            self.errors.append(
                Diagnostic(
                    phase="semantic",
                    line=cond_node["line"],
                    column=cond_node["column"],
                    message=f"{construct} condition must be bool, but it is {cond_type}",
                    hint=hint,
                )
            )

    def visit_If(self, node: dict) -> None:
        self._check_condition(node["condition"], "if")
        self.visit(node["then_branch"])
        if node.get("else_branch") is not None:
            self.visit(node["else_branch"])

    def visit_While(self, node: dict) -> None:
        self._check_condition(node["condition"], "while")
        self.visit(node["body"])

    def visit_Print(self, node: dict) -> None:
        self.visit(node["value"])

    # ------------------------------------------------------------------
    # Expression visitors (return "int", "bool", or poison None)
    # ------------------------------------------------------------------

    def visit_IntegerLiteral(self, node: dict) -> str:
        node["type"] = "int"
        return "int"

    def visit_BooleanLiteral(self, node: dict) -> str:
        node["type"] = "bool"
        return "bool"

    def visit_Identifier(self, node: dict) -> Optional[str]:
        name = node["name"]
        sym = self._lookup(name)
        if sym is None:
            self.errors.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=f"undeclared identifier {name!r}",
                    hint=f"declare {name!r} before using it",
                )
            )
            node["type"] = None
            return None

        sym.used = True
        if not sym.assigned:
            self.warnings.append(
                Diagnostic(
                    phase="semantic",
                    line=node["line"],
                    column=node["column"],
                    message=f"variable {name!r} read before explicit assignment (uses default)",
                    severity="warning",
                )
            )
        node["storage"] = sym.storage
        node["type"] = sym.var_type
        return sym.var_type

    def visit_UnaryOp(self, node: dict) -> Optional[str]:
        op = node["operator"]
        operand_type = self.visit(node["operand"])
        if operand_type is None:
            node["type"] = None
            return None

        if op == "-":
            if operand_type != "int":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator '-' expects an int operand, but got {operand_type}",
                    )
                )
                node["type"] = None
                return None
            node["type"] = "int"
            return "int"

        if op == "!":
            if operand_type != "bool":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator '!' expects a bool operand, but got {operand_type}",
                    )
                )
                node["type"] = None
                return None
            node["type"] = "bool"
            return "bool"

        node["type"] = None
        return None

    def visit_BinaryOp(self, node: dict) -> Optional[str]:
        op = node["operator"]
        left_type = self.visit(node["left"])
        right_type = self.visit(node["right"])

        # Suppress cascading errors if either child already failed
        if left_type is None or right_type is None:
            node["type"] = None
            return None

        if op in _ARITH_OPS:
            if left_type != "int":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects int operands, but the left side is {left_type}",
                    )
                )
                node["type"] = None
                return None
            if right_type != "int":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects int operands, but the right side is {right_type}",
                    )
                )
                node["type"] = None
                return None
            if op in ("/", "%") and node["right"]["node"] == "IntegerLiteral" and node["right"]["value"] == 0:
                self.warnings.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message="division or modulo by constant 0 will fail at run time",
                        severity="warning",
                    )
                )
            node["type"] = "int"
            return "int"

        if op in _REL_OPS:
            if left_type != "int":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects int operands, but the left side is {left_type}",
                    )
                )
                node["type"] = None
                return None
            if right_type != "int":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects int operands, but the right side is {right_type}",
                    )
                )
                node["type"] = None
                return None
            node["type"] = "bool"
            return "bool"

        if op in _EQ_OPS:
            if left_type != right_type:
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=(
                            f"operator {op!r} requires operands of the same type, "
                            f"but got {left_type} and {right_type}"
                        ),
                    )
                )
                node["type"] = None
                return None
            node["type"] = "bool"
            return "bool"

        if op in _LOGICAL_OPS:
            if left_type != "bool":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects bool operands, but the left side is {left_type}",
                    )
                )
                node["type"] = None
                return None
            if right_type != "bool":
                self.errors.append(
                    Diagnostic(
                        phase="semantic",
                        line=node["line"],
                        column=node["column"],
                        message=f"operator {op!r} expects bool operands, but the right side is {right_type}",
                    )
                )
                node["type"] = None
                return None
            node["type"] = "bool"
            return "bool"

        node["type"] = None
        return None


def analyze(ast: dict) -> dict:
    """Run static semantic analysis on an AST and return a structured report dict."""
    annotated = copy.deepcopy(ast)
    analyzer = SemanticAnalyzer()
    analyzer.visit(annotated)
    status = "PASSED" if not analyzer.errors else "FAILED"
    summary = (
        f"SEMANTIC ANALYSIS: {status}; "
        f"{len(analyzer.all_symbols)} symbols; "
        f"{len(analyzer.errors)} errors; "
        f"{len(analyzer.warnings)} warnings"
    )
    return {
        "status": status,
        "summary": summary,
        "symbol_table": [sym.to_dict() for sym in analyzer.all_symbols],
        "errors": analyzer.errors,
        "warnings": analyzer.warnings,
        "annotated_ast": annotated,
    }

"""AST node schemas and dictionary constructors for the Mini-Lang parser."""

from typing import Any, Optional

NODE_SCHEMAS: dict[str, tuple[str, ...]] = {
    "Program": ("node", "statements", "line", "column"),
    "Declaration": ("node", "var_type", "name", "line", "column"),
    "Assignment": ("node", "target", "value", "line", "column"),
    "If": ("node", "condition", "then_branch", "else_branch", "line", "column"),
    "While": ("node", "condition", "body", "line", "column"),
    "Print": ("node", "value", "line", "column"),
    "Block": ("node", "statements", "line", "column"),
    "BinaryOp": ("node", "operator", "left", "right", "line", "column"),
    "UnaryOp": ("node", "operator", "operand", "line", "column"),
    "IntegerLiteral": ("node", "value", "line", "column"),
    "BooleanLiteral": ("node", "value", "line", "column"),
    "Identifier": ("node", "name", "line", "column"),
}


def make_program(statements: list[dict], line: int = 1, column: int = 1) -> dict[str, Any]:
    return {"node": "Program", "statements": statements, "line": line, "column": column}


def make_declaration(var_type: str, name: str, line: int, column: int) -> dict[str, Any]:
    return {
        "node": "Declaration",
        "var_type": var_type,
        "name": name,
        "line": line,
        "column": column,
    }


def make_assignment(target: str, value: dict, line: int, column: int) -> dict[str, Any]:
    return {
        "node": "Assignment",
        "target": target,
        "value": value,
        "line": line,
        "column": column,
    }


def make_if(
    condition: dict,
    then_branch: dict,
    else_branch: Optional[dict],
    line: int,
    column: int,
) -> dict[str, Any]:
    return {
        "node": "If",
        "condition": condition,
        "then_branch": then_branch,
        "else_branch": else_branch,
        "line": line,
        "column": column,
    }


def make_while(condition: dict, body: dict, line: int, column: int) -> dict[str, Any]:
    return {
        "node": "While",
        "condition": condition,
        "body": body,
        "line": line,
        "column": column,
    }


def make_print(value: dict, line: int, column: int) -> dict[str, Any]:
    return {"node": "Print", "value": value, "line": line, "column": column}


def make_block(statements: list[dict], line: int, column: int) -> dict[str, Any]:
    return {"node": "Block", "statements": statements, "line": line, "column": column}


def make_binary_op(
    operator: str, left: dict, right: dict, line: int, column: int
) -> dict[str, Any]:
    return {
        "node": "BinaryOp",
        "operator": operator,
        "left": left,
        "right": right,
        "line": line,
        "column": column,
    }


def make_unary_op(operator: str, operand: dict, line: int, column: int) -> dict[str, Any]:
    return {
        "node": "UnaryOp",
        "operator": operator,
        "operand": operand,
        "line": line,
        "column": column,
    }


def make_int_literal(value: int, line: int, column: int) -> dict[str, Any]:
    return {"node": "IntegerLiteral", "value": value, "line": line, "column": column}


def make_bool_literal(value: bool, line: int, column: int) -> dict[str, Any]:
    return {"node": "BooleanLiteral", "value": value, "line": line, "column": column}


def make_identifier(name: str, line: int, column: int) -> dict[str, Any]:
    return {"node": "Identifier", "name": name, "line": line, "column": column}


def format_ast(node: Optional[dict], indent: int = 0) -> str:
    """Pretty-print an AST dictionary tree as readable indented text."""
    if node is None:
        return " " * indent + "<none>"
    pad = " " * indent
    kind = node.get("node", "Unknown")
    pos = f"@{node.get('line', 0)}:{node.get('column', 0)}"
    if kind == "Program":
        lines = [f"{pad}Program {pos}"]
        for stmt in node["statements"]:
            lines.append(format_ast(stmt, indent + 2))
        return "\n".join(lines)
    if kind == "Block":
        lines = [f"{pad}Block {pos}"]
        for stmt in node["statements"]:
            lines.append(format_ast(stmt, indent + 2))
        return "\n".join(lines)
    if kind == "Declaration":
        return f"{pad}Declaration({node['var_type']} {node['name']}) {pos}"
    if kind == "Assignment":
        return f"{pad}Assignment({node['target']} =) {pos}\n{format_ast(node['value'], indent + 2)}"
    if kind == "Print":
        return f"{pad}Print {pos}\n{format_ast(node['value'], indent + 2)}"
    if kind == "While":
        return (
            f"{pad}While {pos}\n"
            f"{format_ast(node['condition'], indent + 2)}\n"
            f"{format_ast(node['body'], indent + 2)}"
        )
    if kind == "If":
        base = (
            f"{pad}If {pos}\n"
            f"{format_ast(node['condition'], indent + 2)}\n"
            f"{format_ast(node['then_branch'], indent + 2)}"
        )
        if node.get("else_branch") is not None:
            base += f"\n{pad}  Else:\n{format_ast(node['else_branch'], indent + 4)}"
        return base
    if kind == "BinaryOp":
        return (
            f"{pad}BinaryOp({node['operator']}) {pos}\n"
            f"{format_ast(node['left'], indent + 2)}\n"
            f"{format_ast(node['right'], indent + 2)}"
        )
    if kind == "UnaryOp":
        return f"{pad}UnaryOp({node['operator']}) {pos}\n{format_ast(node['operand'], indent + 2)}"
    if kind in ("IntegerLiteral", "BooleanLiteral"):
        return f"{pad}{kind}({node['value']}) {pos}"
    if kind == "Identifier":
        return f"{pad}Identifier({node['name']}) {pos}"
    return f"{pad}{kind} {pos}"

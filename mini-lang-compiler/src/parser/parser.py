"""Phase 2: Hand-written LL(1) recursive-descent parser with panic-mode error recovery."""

from typing import Optional

from src.common import Diagnostic
from src.lexer import TOKEN_KINDS, Token
from .ast_nodes import (
    make_assignment,
    make_binary_op,
    make_block,
    make_bool_literal,
    make_declaration,
    make_identifier,
    make_if,
    make_int_literal,
    make_print,
    make_program,
    make_unary_op,
    make_while,
)

_VALID_KINDS = set(TOKEN_KINDS)
_STMT_START = {"INT", "BOOL", "IDENTIFIER", "WHILE", "IF", "PRINT", "LBRACE"}


class _ParseAbort(Exception):
    """Internal exception raised to unwind the current statement into panic-mode recovery."""


class RecursiveDescentParser:
    """Predictive LL(1) parser implementing docs/grammar.txt."""

    def __init__(self, tokens: list[Token]) -> None:
        stream = list(tokens)
        for tok in stream:
            if tok.kind not in _VALID_KINDS:
                raise ValueError(f"Unknown token kind {tok.kind!r}; not in TOKEN_KINDS")
        if not stream or stream[-1].kind != "EOF":
            last_line = stream[-1].line if stream else 1
            last_col = (stream[-1].column + len(stream[-1].lexeme)) if stream else 1
            stream.append(Token(kind="EOF", lexeme="", line=last_line, column=last_col))
        self.tokens = stream
        self.pos = 0
        self.brace_depth = 0
        self.diagnostics: list[Diagnostic] = []

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def _expect(self, expected_kind: str, description: str, hint: Optional[str] = None) -> Token:
        tok = self._current()
        if tok.kind == expected_kind:
            return self._advance()
        found = "end of file" if tok.kind == "EOF" else f"{tok.lexeme!r}"
        self.diagnostics.append(
            Diagnostic(
                phase="syntax",
                line=tok.line,
                column=tok.column,
                message=f"expected {description}, found {found}",
                hint=hint,
            )
        )
        raise _ParseAbort()

    def _synchronize(self) -> None:
        """Panic-mode recovery: skip tokens until ';', '}', or the start of a statement."""
        while self._current().kind != "EOF":
            kind = self._current().kind
            if kind == "SEMICOLON":
                self._advance()
                return
            if kind == "RBRACE":
                if self.brace_depth == 0:
                    self._advance()
                return
            if kind in ("INT", "BOOL", "WHILE", "IF", "PRINT", "LBRACE"):
                return
            self._advance()

    # ------------------------------------------------------------------
    # Grammar productions (docs/grammar.txt)
    # ------------------------------------------------------------------

    def parse_program(self) -> dict:
        """program -> stmt_list EOF"""
        first = self._current()
        stmts = self._stmt_list(stop_kinds={"EOF"})
        if self._current().kind != "EOF":
            tok = self._current()
            self.diagnostics.append(
                Diagnostic(
                    phase="syntax",
                    line=tok.line,
                    column=tok.column,
                    message=f"unexpected token {tok.lexeme!r}",
                )
            )
        return make_program(stmts, line=first.line, column=first.column)

    def _stmt_list(self, stop_kinds: set[str]) -> list[dict]:
        """stmt_list -> stmt stmt_list | epsilon"""
        stmts: list[dict] = []
        while self._current().kind not in stop_kinds and self._current().kind != "EOF":
            try:
                stmts.append(self._stmt())
            except _ParseAbort:
                self._synchronize()
        return stmts

    def _stmt(self) -> dict:
        """stmt -> declaration | assignment | while_stmt | if_stmt | print_stmt | block"""
        kind = self._current().kind
        if kind in ("INT", "BOOL"):
            return self._declaration()
        if kind == "IDENTIFIER":
            return self._assignment()
        if kind == "WHILE":
            return self._while_stmt()
        if kind == "IF":
            return self._if_stmt()
        if kind == "PRINT":
            return self._print_stmt()
        if kind == "LBRACE":
            return self._block()

        tok = self._current()
        self.diagnostics.append(
            Diagnostic(
                phase="syntax",
                line=tok.line,
                column=tok.column,
                message=f"unexpected token {tok.lexeme!r} at start of statement",
                hint="statements start with 'int', 'bool', an identifier, 'if', 'while', 'print', or '{'",
            )
        )
        self._advance()
        raise _ParseAbort()

    def _declaration(self) -> dict:
        """declaration -> type IDENTIFIER ;   |   type -> int | bool"""
        type_tok = self._advance()
        name_tok = self._expect("IDENTIFIER", "variable name after type")
        hint = (
            "Mini-Lang declarations cannot include '= expr'; assign on the next line"
            if self._current().kind == "ASSIGN"
            else "terminate declarations with ';'"
        )
        self._expect("SEMICOLON", "';' after variable declaration", hint=hint)
        return make_declaration(
            var_type=type_tok.lexeme,
            name=name_tok.lexeme,
            line=type_tok.line,
            column=type_tok.column,
        )

    def _assignment(self) -> dict:
        """assignment -> IDENTIFIER = expression ;"""
        id_tok = self._advance()
        self._expect("ASSIGN", "'=' in assignment statement", hint="use 'x = expr;' to assign")
        expr = self._expression()
        self._expect("SEMICOLON", "';' after assignment expression", hint="add ';' at end of statement")
        return make_assignment(
            target=id_tok.lexeme,
            value=expr,
            line=id_tok.line,
            column=id_tok.column,
        )

    def _while_stmt(self) -> dict:
        """while_stmt -> while ( expression ) block"""
        kw = self._advance()
        self._expect("LPAREN", "'(' after 'while'")
        cond = self._expression()
        self._expect("RPAREN", "')' after while condition")
        body = self._block()
        return make_while(condition=cond, body=body, line=kw.line, column=kw.column)

    def _if_stmt(self) -> dict:
        """if_stmt -> if ( expression ) block else_part"""
        kw = self._advance()
        self._expect("LPAREN", "'(' after 'if'")
        cond = self._expression()
        self._expect("RPAREN", "')' after if condition")
        then_block = self._block()
        else_branch = self._else_part()
        return make_if(
            condition=cond,
            then_branch=then_block,
            else_branch=else_branch,
            line=kw.line,
            column=kw.column,
        )

    def _else_part(self) -> Optional[dict]:
        """else_part -> else else_body | epsilon   |   else_body -> block | if_stmt"""
        if self._current().kind != "ELSE":
            return None
        self._advance()
        if self._current().kind == "IF":
            return self._if_stmt()
        if self._current().kind == "LBRACE":
            return self._block()
        tok = self._current()
        self.diagnostics.append(
            Diagnostic(
                phase="syntax",
                line=tok.line,
                column=tok.column,
                message=f"expected '{{' or 'if' after 'else', found {tok.lexeme or 'EOF'!r}",
                hint="wrap the else body in braces '{ ... }' or chain 'else if (...) { ... }'",
            )
        )
        raise _ParseAbort()

    def _print_stmt(self) -> dict:
        """print_stmt -> print ( expression ) ;"""
        kw = self._advance()
        self._expect("LPAREN", "'(' after 'print'")
        expr = self._expression()
        self._expect("RPAREN", "')' after print argument")
        self._expect("SEMICOLON", "';' after print statement", hint="add ';' after print(...)")
        return make_print(value=expr, line=kw.line, column=kw.column)

    def _block(self) -> dict:
        """block -> { stmt_list }"""
        lbrace = self._expect("LBRACE", "'{' to open block", hint="control-flow bodies require '{ ... }'")
        self.brace_depth += 1
        try:
            stmts = self._stmt_list(stop_kinds={"RBRACE"})
            self._expect("RBRACE", "'}' to close block")
        finally:
            self.brace_depth -= 1
        return make_block(statements=stmts, line=lbrace.line, column=lbrace.column)

    def _expression(self) -> dict:
        """expression -> or_expr"""
        return self._or_expr()

    def _or_expr(self) -> dict:
        """or_expr -> and_expr or_tail   |   or_tail -> || and_expr or_tail | epsilon"""
        left = self._and_expr()
        while self._current().kind == "OR":
            op = self._advance()
            right = self._and_expr()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _and_expr(self) -> dict:
        """and_expr -> eq_expr and_tail   |   and_tail -> && eq_expr and_tail | epsilon"""
        left = self._eq_expr()
        while self._current().kind == "AND":
            op = self._advance()
            right = self._eq_expr()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _eq_expr(self) -> dict:
        """eq_expr -> rel_expr eq_tail   |   eq_tail -> (== | !=) rel_expr eq_tail | epsilon"""
        left = self._rel_expr()
        while self._current().kind in ("EQUAL", "NOT_EQUAL"):
            op = self._advance()
            right = self._rel_expr()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _rel_expr(self) -> dict:
        """rel_expr -> add_expr rel_tail   |   rel_tail -> (< | <= | > | >=) add_expr rel_tail | epsilon"""
        left = self._add_expr()
        while self._current().kind in ("LESS", "LESS_EQUAL", "GREATER", "GREATER_EQUAL"):
            op = self._advance()
            right = self._add_expr()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _add_expr(self) -> dict:
        """add_expr -> mul_expr add_tail   |   add_tail -> (+ | -) mul_expr add_tail | epsilon"""
        left = self._mul_expr()
        while self._current().kind in ("PLUS", "MINUS"):
            op = self._advance()
            right = self._mul_expr()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _mul_expr(self) -> dict:
        """mul_expr -> unary mul_tail   |   mul_tail -> (* | / | %) unary mul_tail | epsilon"""
        left = self._unary()
        while self._current().kind in ("STAR", "SLASH", "PERCENT"):
            op = self._advance()
            right = self._unary()
            left = make_binary_op(op.lexeme, left, right, op.line, op.column)
        return left

    def _unary(self) -> dict:
        """unary -> ! unary | - unary | primary"""
        if self._current().kind in ("NOT", "MINUS"):
            op = self._advance()
            operand = self._unary()
            return make_unary_op(op.lexeme, operand, op.line, op.column)
        return self._primary()

    def _primary(self) -> dict:
        """primary -> NUMBER | true | false | IDENTIFIER | ( expression )"""
        tok = self._current()
        if tok.kind == "NUMBER":
            self._advance()
            return make_int_literal(int(tok.lexeme), tok.line, tok.column)
        if tok.kind == "TRUE":
            self._advance()
            return make_bool_literal(True, tok.line, tok.column)
        if tok.kind == "FALSE":
            self._advance()
            return make_bool_literal(False, tok.line, tok.column)
        if tok.kind == "IDENTIFIER":
            self._advance()
            return make_identifier(tok.lexeme, tok.line, tok.column)
        if tok.kind == "LPAREN":
            self._advance()
            expr = self._expression()
            self._expect("RPAREN", "')' to close parenthesized expression")
            return expr

        found = "end of file" if tok.kind == "EOF" else f"{tok.lexeme!r}"
        self.diagnostics.append(
            Diagnostic(
                phase="syntax",
                line=tok.line,
                column=tok.column,
                message=f"expected expression, found {found}",
                hint="valid expressions start with a number, 'true', 'false', an identifier, '!', '-', or '('",
            )
        )
        raise _ParseAbort()


def parse(tokens: list[Token]) -> tuple[dict, list[Diagnostic]]:
    """Parse a token stream into (ast_dict, syntax_diagnostics)."""
    parser = RecursiveDescentParser(tokens)
    ast = parser.parse_program()
    return ast, parser.diagnostics

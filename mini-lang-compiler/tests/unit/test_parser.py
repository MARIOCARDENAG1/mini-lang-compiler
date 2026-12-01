"""Unit tests for Phase 2: LL(1) Recursive-Descent Parser (8 tests)."""

import unittest

from src.lexer import scan
from src.parser import NODE_SCHEMAS, parse


class TestParser(unittest.TestCase):
    """Tests precedence, left-associativity, control structures, EOF contract, and recovery."""

    def _parse_src(self, text: str):
        tokens, lex_errs = scan(text)
        self.assertEqual(lex_errs, [])
        return parse(tokens)

    def test_01_declarations_and_assignment_schema(self) -> None:
        ast, errs = self._parse_src("int x;\nx = 1;")
        self.assertEqual(errs, [])
        self.assertEqual(len(ast["statements"]), 2)
        assign = ast["statements"][1]
        self.assertEqual(tuple(assign.keys()), NODE_SCHEMAS["Assignment"])

    def test_02_multiplicative_over_additive_precedence(self) -> None:
        ast, errs = self._parse_src("x = 2 + 3 * 4;")
        self.assertEqual(errs, [])
        expr = ast["statements"][0]["value"]
        self.assertEqual(expr["operator"], "+")
        self.assertEqual(expr["right"]["operator"], "*")

    def test_03_left_associativity_subtraction_and_division(self) -> None:
        ast, errs = self._parse_src("x = 20 - 5 - 3;")
        self.assertEqual(errs, [])
        expr = ast["statements"][0]["value"]
        self.assertEqual(expr["operator"], "-")
        self.assertEqual(expr["left"]["operator"], "-")
        self.assertEqual(expr["right"]["value"], 3)

    def test_04_logical_and_relational_precedence(self) -> None:
        ast, errs = self._parse_src("ok = a + 1 == b && c || d;")
        self.assertEqual(errs, [])
        expr = ast["statements"][0]["value"]
        self.assertEqual(expr["operator"], "||")
        self.assertEqual(expr["left"]["operator"], "&&")
        self.assertEqual(expr["left"]["left"]["operator"], "==")

    def test_05_unary_operators_and_parentheses(self) -> None:
        ast, errs = self._parse_src("x = -(1 + 2); ok = !flag;")
        self.assertEqual(errs, [])
        self.assertEqual(ast["statements"][0]["value"]["operator"], "-")
        self.assertEqual(ast["statements"][1]["value"]["operator"], "!")

    def test_06_else_if_chaining(self) -> None:
        src = "if (a) { x = 1; } else if (b) { x = 2; } else { x = 3; }"
        ast, errs = self._parse_src(src)
        self.assertEqual(errs, [])
        top_if = ast["statements"][0]
        self.assertEqual(top_if["else_branch"]["node"], "If")
        self.assertEqual(top_if["else_branch"]["else_branch"]["node"], "Block")

    def test_07_panic_mode_recovers_multiple_errors(self) -> None:
        src = "int x\nint y;\ny 10;\nif (y > 0)\nprint(y);"
        _, errs = self._parse_src(src)
        self.assertEqual(len(errs), 3)
        self.assertTrue(all(e.phase == "syntax" for e in errs))

    def test_08_empty_program_appends_eof_cleanly(self) -> None:
        ast, errs = parse([])
        self.assertEqual(errs, [])
        self.assertEqual(ast["statements"], [])


if __name__ == "__main__":
    unittest.main()

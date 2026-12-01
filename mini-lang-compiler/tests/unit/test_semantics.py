"""Unit tests for Phase 3: Static Semantic Analyzer (8 tests)."""

import unittest

from src.lexer import scan
from src.parser import parse
from src.semantics import analyze


class TestSemantics(unittest.TestCase):
    """Tests rules R1-R4, cascade suppression, nested shadowing, and t<N> storage reservation."""

    def _analyze_src(self, text: str) -> dict:
        tokens, lex_errs = scan(text)
        self.assertEqual(lex_errs, [])
        ast, syn_errs = parse(tokens)
        self.assertEqual(syn_errs, [])
        return analyze(ast)

    def test_01_valid_program_passes_and_populates_symbol_table(self) -> None:
        rep = self._analyze_src("int x; bool ok; x = 3; ok = x > 0; print(ok);")
        self.assertEqual(rep["status"], "PASSED")
        self.assertEqual(len(rep["symbol_table"]), 2)
        self.assertEqual(rep["errors"], [])

    def test_02_rule_r1_undeclared_and_out_of_scope(self) -> None:
        rep = self._analyze_src("int x; { int inner; inner = 1; } x = inner;")
        self.assertEqual(rep["status"], "FAILED")
        self.assertEqual(len(rep["errors"]), 1)
        self.assertIn("undeclared identifier 'inner'", rep["errors"][0].message)

    def test_03_rule_r2_duplicate_declaration_same_scope(self) -> None:
        rep = self._analyze_src("int x; bool x;")
        self.assertEqual(rep["status"], "FAILED")
        self.assertEqual(len(rep["errors"]), 1)
        self.assertIn("duplicate declaration", rep["errors"][0].message)

    def test_04_rule_r3_assignment_and_operator_type_mismatch(self) -> None:
        rep = self._analyze_src("int x; bool b; x = true; b = 1 == true;")
        self.assertEqual(rep["status"], "FAILED")
        self.assertEqual(len(rep["errors"]), 2)

    def test_05_rule_r4_non_boolean_conditions_carry_hint(self) -> None:
        rep = self._analyze_src("int n; n = 5; while (n) { n = n - 1; }")
        self.assertEqual(rep["status"], "FAILED")
        self.assertEqual(len(rep["errors"]), 1)
        self.assertIn("condition must be bool", rep["errors"][0].message)
        self.assertIn("!=", rep["errors"][0].hint or "")

    def test_06_no_cascading_type_errors_from_undeclared_operand(self) -> None:
        rep = self._analyze_src("int x; x = ghost * 2 + 1;")
        # Only 1 error for 'ghost', not extra errors for '*' or '+' or '='
        self.assertEqual(len(rep["errors"]), 1)
        self.assertIn("ghost", rep["errors"][0].message)

    def test_07_shadowed_variables_receive_distinct_storage_names(self) -> None:
        rep = self._analyze_src("int x; x = 1; { bool x; x = true; print(x); } print(x);")
        self.assertEqual(rep["status"], "PASSED")
        storages = [s["storage"] for s in rep["symbol_table"]]
        self.assertEqual(storages, ["x", "x_1"])

    def test_08_user_variable_named_t1_avoids_temp_collision(self) -> None:
        rep = self._analyze_src("int t1; t1 = 10 + 20; print(t1);")
        self.assertEqual(rep["status"], "PASSED")
        self.assertEqual(rep["symbol_table"][0]["storage"], "t1_1")


if __name__ == "__main__":
    unittest.main()

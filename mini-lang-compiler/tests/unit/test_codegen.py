"""Unit tests for Phase 4: TAC Generator and Basic-Block CFG Builder (7 tests)."""

import unittest

from src.ir import build_cfg, generate
from src.lexer import scan
from src.parser import parse
from src.semantics import analyze


class TestCodegen(unittest.TestCase):
    """Tests canonical TAC layouts, short-circuit lowering, storage names, and basic blocks."""

    def _compile_tac(self, src: str) -> list[str]:
        tokens, _ = scan(src)
        ast, _ = parse(tokens)
        sem = analyze(ast)
        self.assertEqual(sem["status"], "PASSED")
        return generate(sem["annotated_ast"])

    def test_01_assignment_expression_tac_shape(self) -> None:
        tac = self._compile_tac("int a; int x; a = 4; x = a + 3;")
        self.assertIn("t1 := a + 3", tac)
        self.assertIn("x := t1", tac)

    def test_02_if_else_folds_relational_comparison(self) -> None:
        tac = self._compile_tac("int x; int y; int z; if (x < y) { z = 1; } else { z = 0; }")
        self.assertIn("if x < y goto L1", tac)
        self.assertIn("goto L2", tac)
        self.assertIn("L1:", tac)
        self.assertIn("L2:", tac)

    def test_03_while_loop_tac_shape(self) -> None:
        tac = self._compile_tac("int i; while (i < 5) { i = i + 1; }")
        self.assertEqual(
            tac,
            [
                "i := 0",
                "L1:",
                "ifFalse i < 5 goto L2",
                "t1 := i + 1",
                "i := t1",
                "goto L1",
                "L2:",
            ],
        )

    def test_04_short_circuit_and_or_emit_jumps(self) -> None:
        tac = self._compile_tac("bool a; bool b; bool c; c = a && b; c = a || b;")
        self.assertTrue(any(line.startswith("ifFalse t1 goto ") for line in tac))
        self.assertTrue(any(line.startswith("if t2 goto ") for line in tac))

    def test_05_user_t1_and_compiler_t1_do_not_clash_in_tac(self) -> None:
        tac = self._compile_tac("int t1; t1 = 2 + 3; print(t1);")
        self.assertIn("t1_1 := 0", tac)
        self.assertIn("t1 := 2 + 3", tac)
        self.assertIn("t1_1 := t1", tac)

    def test_06_basic_blocks_partition_sample_into_seven_blocks(self) -> None:
        src = (
            "int x; int sum; bool ok;\n"
            "x = 1; sum = 0;\n"
            "while (x <= 3) { sum = sum + x; x = x + 1; }\n"
            "ok = sum == 6;\n"
            "if (ok) { print(sum); } else { print(0); }\n"
        )
        tac = self._compile_tac(src)
        blocks = build_cfg(tac)
        self.assertEqual(len(blocks), 7)
        self.assertEqual([b.name for b in blocks], ["B1", "B2", "B3", "B4", "B5", "B6", "B7"])

    def test_07_cfg_loop_back_edge_present(self) -> None:
        tac = self._compile_tac("int i; while (i < 3) { i = i + 1; }")
        blocks = build_cfg(tac)
        b2 = blocks[1]
        b3 = blocks[2]
        self.assertIn(("fall", "B3"), b2.successors)
        self.assertIn(("jump", "B2"), b3.successors)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for Phase 5: TAC Virtual Machine / Interpreter (7 tests)."""

import unittest

from src.runtime import TACMachine, TACRuntimeError, c_div, c_mod


class TestRuntime(unittest.TestCase):
    """Tests TAC execution, C-style division, jumps, load checks, unset vars, and step limit."""

    def test_01_basic_copy_arithmetic_and_print(self) -> None:
        tac = "x := 4\ny := 6\nt1 := x * y\nprint t1\n"
        self.assertEqual(TACMachine.run(tac), ["24"])

    def test_02_c_style_truncating_division_and_modulo(self) -> None:
        self.assertEqual(c_div(-7, 2), -3)
        self.assertEqual(c_mod(-7, 2), -1)
        tac = "a := -7\nb := 2\nt1 := a / b\nt2 := a % b\nprint t1\nprint t2\n"
        self.assertEqual(TACMachine.run(tac), ["-3", "-1"])

    def test_03_conditional_and_folded_relational_jumps(self) -> None:
        tac = (
            "x := 3\n"
            "if x < 5 goto L1\n"
            "print 0\n"
            "goto L2\n"
            "L1:\n"
            "print 1\n"
            "L2:\n"
        )
        self.assertEqual(TACMachine.run(tac), ["1"])

    def test_04_division_by_zero_raises_with_tac_line_and_partial_output(self) -> None:
        tac = "x := 10\nd := 0\nprint x\nt1 := x / d\nprint t1\n"
        with self.assertRaises(TACRuntimeError) as ctx:
            TACMachine.run(tac)
        self.assertEqual(ctx.exception.tac_line, 4)
        self.assertEqual(ctx.exception.output, ["10"])

    def test_05_undefined_label_rejected_at_load_time(self) -> None:
        tac = "x := 1\ngoto L_missing\n"
        with self.assertRaises(TACRuntimeError) as ctx:
            TACMachine.run(tac)
        self.assertIn("undefined label", str(ctx.exception))

    def test_06_reading_unset_variable_raises_runtime_error(self) -> None:
        tac = "print ghost_var\n"
        with self.assertRaises(TACRuntimeError) as ctx:
            TACMachine.run(tac)
        self.assertIn("unset variable", str(ctx.exception))

    def test_07_infinite_loop_stopped_by_step_limit(self) -> None:
        tac = "L1:\ngoto L1\n"
        vm = TACMachine(step_limit=250)
        with self.assertRaises(TACRuntimeError) as ctx:
            vm.run(tac)
        self.assertIn("step limit (250) exceeded", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

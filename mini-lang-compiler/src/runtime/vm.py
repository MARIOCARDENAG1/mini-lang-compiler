"""Phase 5: Three-Address Code (TAC) virtual machine / interpreter."""

import re
from typing import Any, Optional, Union

_INT_RE = re.compile(r"^-?\d+$")
_GOTO_RE = re.compile(r"^goto\s+([A-Za-z_]\w*)$")
_COND_JUMP_RE = re.compile(r"^(if|ifFalse)\s+(.+?)\s+goto\s+([A-Za-z_]\w*)$")
_PRINT_RE = re.compile(r"^print\s+(\S+)$")
_ASSIGN_RE = re.compile(r"^([A-Za-z_]\w*)\s*:=\s*(.+)$")
_UNARY_RE = re.compile(r"^([!-])\s*(\S+)$")
_BINARY_RE = re.compile(r"^(\S+)\s+(\+|-|\*|/|%|<=|>=|==|!=|<|>)\s+(\S+)$")


class TACRuntimeError(Exception):
    """Dynamic execution or load-time verification error raised by TACMachine."""

    def __init__(self, message: str, tac_line: int, output: Optional[list[str]] = None) -> None:
        self.raw_message = message
        self.tac_line = tac_line
        self.output: list[str] = list(output) if output else []
        super().__init__(f"runtime error: {message} (TAC line {tac_line})")


def c_div(a: int, b: int) -> int:
    """Truncating integer division toward zero (C semantics: -7 / 2 == -3)."""
    sign = -1 if (a < 0) ^ (b < 0) else 1
    return sign * (abs(a) // abs(b))


def c_mod(a: int, b: int) -> int:
    """Remainder paired with truncating division (C semantics: -7 % 2 == -1)."""
    return a - c_div(a, b) * b


class _HybridRunMethod:
    """Allows calling TACMachine.run(text) or TACMachine(step_limit=N).run(text)."""

    def __get__(self, instance: Optional["TACMachine"], owner: type["TACMachine"]):
        if instance is None:
            def _cls_run(tac_text: str, step_limit: int = 1_000_000) -> list[str]:
                vm = owner(step_limit=step_limit)
                return vm._execute(tac_text)
            return _cls_run

        def _inst_run(tac_text: str) -> list[str]:
            return instance._execute(tac_text)

        return _inst_run


class TACMachine:
    """Deterministic interpreter for Mini-Lang Three-Address Code."""

    def __init__(self, step_limit: int = 1_000_000) -> None:
        self.step_limit = step_limit
        self.memory: dict[str, Union[int, bool]] = {}
        self.output: list[str] = []
        self.steps: int = 0

    run = _HybridRunMethod()

    def _eval_operand(self, token: str, tac_line: int) -> Union[int, bool]:
        if token == "true":
            return True
        if token == "false":
            return False
        if _INT_RE.match(token):
            return int(token)
        if token in self.memory:
            return self.memory[token]
        raise TACRuntimeError(f"unset variable {token!r}", tac_line, self.output)

    def _eval_binary(self, op: str, left: Any, right: Any, tac_line: int) -> Union[int, bool]:
        if op == "+":
            return int(left) + int(right)
        if op == "-":
            return int(left) - int(right)
        if op == "*":
            return int(left) * int(right)
        if op == "/":
            if int(right) == 0:
                raise TACRuntimeError("division by zero", tac_line, self.output)
            return c_div(int(left), int(right))
        if op == "%":
            if int(right) == 0:
                raise TACRuntimeError("division by zero", tac_line, self.output)
            return c_mod(int(left), int(right))
        if op == "<":
            return int(left) < int(right)
        if op == "<=":
            return int(left) <= int(right)
        if op == ">":
            return int(left) > int(right)
        if op == ">=":
            return int(left) >= int(right)
        if op == "==":
            return left == right and type(left) is type(right)
        if op == "!=":
            return left != right or type(left) is not type(right)
        raise TACRuntimeError(f"unknown binary operator {op!r}", tac_line, self.output)

    def _eval_guard(self, guard_str: str, tac_line: int) -> bool:
        m_bin = _BINARY_RE.match(guard_str.strip())
        if m_bin:
            lhs_tok, op, rhs_tok = m_bin.group(1), m_bin.group(2), m_bin.group(3)
            lhs = self._eval_operand(lhs_tok, tac_line)
            rhs = self._eval_operand(rhs_tok, tac_line)
            res = self._eval_binary(op, lhs, rhs, tac_line)
            if not isinstance(res, bool):
                raise TACRuntimeError("jump condition did not produce a boolean", tac_line, self.output)
            return res

        val = self._eval_operand(guard_str.strip(), tac_line)
        if not isinstance(val, bool):
            raise TACRuntimeError("jump condition must be boolean", tac_line, self.output)
        return val

    def _load(self, tac_text: str) -> tuple[list[tuple[int, str]], dict[str, int]]:
        instructions: list[tuple[int, str]] = []
        labels: dict[str, int] = {}

        for line_no, raw in enumerate(tac_text.splitlines(), 1):
            clean = raw.split("#", 1)[0].strip()
            if not clean:
                continue

            # Support standalone "L1:" as well as inline "L1: x := 1"
            while True:
                m_lbl = re.match(r"^([A-Za-z_]\w*):(.*)$", clean)
                if not m_lbl or m_lbl.group(2).startswith("="):
                    break
                lbl_name = m_lbl.group(1)
                if lbl_name in labels:
                    raise TACRuntimeError(f"duplicate label {lbl_name!r}", line_no)
                labels[lbl_name] = len(instructions)
                clean = m_lbl.group(2).strip()
                if not clean:
                    break

            if clean:
                instructions.append((line_no, clean))

        # Load-time invariant check: every jump must target a defined label
        for line_no, inst in instructions:
            m_goto = _GOTO_RE.match(inst)
            if m_goto:
                target = m_goto.group(1)
                if target not in labels:
                    raise TACRuntimeError(f"undefined label {target!r}", line_no)
                continue
            m_cond = _COND_JUMP_RE.match(inst)
            if m_cond:
                target = m_cond.group(3)
                if target not in labels:
                    raise TACRuntimeError(f"undefined label {target!r}", line_no)

        return instructions, labels

    def _execute(self, tac_text: str) -> list[str]:
        self.memory = {}
        self.output = []
        self.steps = 0

        instructions, labels = self._load(tac_text)
        pc = 0
        n = len(instructions)

        while pc < n:
            tac_line, inst = instructions[pc]
            if self.steps >= self.step_limit:
                raise TACRuntimeError(
                    f"step limit ({self.step_limit}) exceeded: probable infinite loop",
                    tac_line,
                    self.output,
                )
            self.steps += 1

            # 1. Unconditional jump: goto L
            m_goto = _GOTO_RE.match(inst)
            if m_goto:
                pc = labels[m_goto.group(1)]
                continue

            # 2. Conditional jump: if / ifFalse <guard> goto L
            m_cond = _COND_JUMP_RE.match(inst)
            if m_cond:
                keyword, guard_str, target = m_cond.group(1), m_cond.group(2), m_cond.group(3)
                cond_val = self._eval_guard(guard_str, tac_line)
                take_jump = cond_val if keyword == "if" else (not cond_val)
                if take_jump:
                    pc = labels[target]
                else:
                    pc += 1
                continue

            # 3. Output: print y
            m_print = _PRINT_RE.match(inst)
            if m_print:
                val = self._eval_operand(m_print.group(1), tac_line)
                if isinstance(val, bool):
                    self.output.append("true" if val else "false")
                else:
                    self.output.append(str(val))
                pc += 1
                continue

            # 4. Assignment: x := rhs
            m_assign = _ASSIGN_RE.match(inst)
            if m_assign:
                dst, rhs = m_assign.group(1), m_assign.group(2).strip()
                m_bin = _BINARY_RE.match(rhs)
                if m_bin:
                    lhs_val = self._eval_operand(m_bin.group(1), tac_line)
                    rhs_val = self._eval_operand(m_bin.group(3), tac_line)
                    self.memory[dst] = self._eval_binary(m_bin.group(2), lhs_val, rhs_val, tac_line)
                    pc += 1
                    continue

                m_un = _UNARY_RE.match(rhs)
                if m_un:
                    op, tok = m_un.group(1), m_un.group(2)
                    val = self._eval_operand(tok, tac_line)
                    if op == "-":
                        self.memory[dst] = -int(val)
                    else:
                        self.memory[dst] = not bool(val)
                    pc += 1
                    continue

                self.memory[dst] = self._eval_operand(rhs, tac_line)
                pc += 1
                continue

            raise TACRuntimeError(f"malformed TAC instruction {inst!r}", tac_line, self.output)

        return list(self.output)

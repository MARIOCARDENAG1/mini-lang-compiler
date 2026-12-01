# Mini-Lang Compiler

Complete five-phase compiler and Three-Address Code (TAC) virtual machine for **Mini-Lang**, developed for *Theory of Computation* at Universidad de las Américas Puebla (UDLAP).

Implemented in **Python 3 (>= 3.9)** using only the Python standard library — zero external dependencies.

---

## Quick Start

```bash
# 1. Compile a Mini-Lang source file (.src) to Three-Address Code (.tac)
python3 scripts/compile.py examples/pdf_example.src -o build/out.tac

# 2. Execute the generated TAC on the virtual machine (prints 6)
python3 scripts/run.py build/out.tac

# 3. Run the all-in-one pipeline and dump every phase artifact to build/demo/
python3 scripts/minilangc.py examples/pdf_example.src -o build/demo

# 4. Run all automated checks (38 unit tests, 16 golden E2E tests, LL(1) verification)
make test
```

If `make` is not installed, run the three verification commands directly:

```bash
python3 -m unittest discover -s tests/unit -v   # 38/38 unit tests
python3 scripts/run_tests.py                    # 16/16 end-to-end tests (6 negative)
python3 scripts/ll1_check.py docs/grammar.txt   # 31 non-terminals, 59 productions, 0 conflicts
```

---

## Architecture & Module Overview

`src/driver/pipeline.py` runs the five compiler stages sequentially with a **fail-fast** boundary (stage `k + 1` runs only if stage `k` reported zero errors):

```text
program.src
  -> 1. Scanner (src/lexer)       -> tokens.json
  -> 2. Parser (src/parser)       -> ast.json, ast.txt
  -> 3. Semantics (src/semantics) -> semantic.json (annotated AST + symbol table)
  -> 4. Codegen (src/ir)          -> program.tac, cfg.txt (basic blocks + CFG)
  -> 5. TAC VM (src/runtime)      -> output.txt (console stdout)
```

### Repository Layout

```text
src/
  common/       Shared Diagnostic dataclass and source-caret formatter
  lexer/        Regex scanner, 1-based line/col tracking, TOKEN_KINDS export
  parser/       Hand-written LL(1) recursive-descent parser and AST schemas
  semantics/    Block scope stack, rules R1-R4, unique TAC storage renaming
  ir/           TAC emitter (tac_generator.py) and basic-block CFG builder
  runtime/      TACMachine interpreter with C-style truncating division & step limit
  driver/       Fail-fast pipeline coordinator
docs/
  language-spec.md   Full lexical, syntactic, static typing, and dynamic semantics
  grammar.txt        Frozen conflict-free LL(1) grammar
  design-diagram.*   Pipeline diagram (Graphviz DOT, SVG, PNG)
tests/
  programs/     16 end-to-end .src test programs (basic, control, semantic, integration, extra)
  expected/     Hand-reviewed .tac and .out golden files
  unit/         38 per-phase unit tests (one TestCase class per phase)
scripts/
  compile.py, run.py, minilangc.py, run_tests.py, ll1_check.py, ci.yml
```

---

## TAC Instruction Set

Operands are resolved variable storage names (`x`, `x_1`, ...), compiler temporaries (`t1`, `t2`, ...), integer literals, `true`, and `false`.

| Instruction | Operational Semantics |
|---|---|
| `x := y` | Copy operand `y` into storage `x`. |
| `x := op y` | Unary operation: arithmetic negation (`-`) or logical NOT (`!`). |
| `x := y op z` | Binary operation: `+`, `-`, `*`, `/`, `%`, `<`, `<=`, `>`, `>=`, `==`, `!=`. |
| `goto L` | Unconditional jump to label `L`. |
| `if y goto L` | Jump to `L` when boolean `y` is `true`. |
| `if y relop z goto L` | Folded relational jump to `L` when `y relop z` holds. |
| `ifFalse y [relop z] goto L` | Jump to `L` when boolean operand or comparison is `false`. |
| `print y` | Print integer or boolean (`true`/`false`) to standard output. |
| `L:` | Symbolic jump target label. |

---

## Worked Translation Examples

### Example 1: Arithmetic Assignment
Source:
```c
x = a + 3;
```
Generated TAC:
```text
t1 := a + 3
x := t1
```

### Example 2: Conditional `if / else` (Folded Comparison)
Source:
```c
if (x < y) { z = 1; } else { z = 0; }
```
Generated TAC:
```text
if x < y goto L1
z := 0
goto L2
L1:
z := 1
L2:
```

### Example 3: Short-Circuit `&&` Guarding Division by Zero
Source:
```c
ok = d != 0 && n / d > 1;
```
Generated TAC:
```text
t2 := d != 0
t1 := t2
ifFalse t1 goto L1
t3 := n / d
t4 := t3 > 1
t1 := t4
L1:
ok := t1
```

---

## Error Handling & Known Limitations

- **Diagnostics:** All phases report `Diagnostic(phase, line, column, message, hint)` with 1-based coordinates, source-line caret alignment, and contextual fix hints.
- **Recovery:** Scanner skips invalid characters; parser uses panic-mode synchronization on `;`, `}`, and statement keywords; semantic analyzer suppresses cascading errors via poison type `None`.
- **Limitations (by scope design):** No floating-point types, strings, arrays, user-defined functions, interactive input, declaration initializers (`int x = 1;`), or TAC optimization passes. Integers use Python's unbounded precision with explicit C-style truncating division/modulo (`-7 / 2 == -3`).

---

## ABET SO1 Rubric Mapping

- **Identify:** Explicit language scope, out-of-scope boundaries, zero-dependency constraints, and risk mitigations documented in `docs/language-spec.md`.
- **Formulate:** Formal regex token rules, mechanically verified LL(1) grammar (`docs/grammar.txt`), natural-deduction typing rules, and TAC/CFG design (`src/`).
- **Evaluate solutions:** 16 end-to-end golden tests (including 6 negative tests across all error stages) and 38 isolated per-phase unit tests (`tests/`).
- **Apply resources:** Reproducible CLI scripts, `Makefile`, Git feature-branch workflow, and GitHub Actions matrix CI (`.github/workflows/ci.yml`).

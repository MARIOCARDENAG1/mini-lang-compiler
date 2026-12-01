# Mini-Lang Test Suite Guide

This directory contains both the **end-to-end golden test suite** (`programs/` + `expected/`) and the **isolated per-phase unit tests** (`unit/`).

## Directory Layout

- `programs/*.src`: 16 Mini-Lang test inputs organized by prefix:
  - `b01`–`b04`: **Basic** (declarations, assignments, arithmetic, relational/logical)
  - `c01`–`c04`: **Control flow** (`if/else`, `while`, nested blocks/loops, short-circuiting)
  - `s01`–`s02`: **Semantic errors** (undeclared/out-of-scope identifiers, type mismatches)
  - `i01`–`i02`: **Integration** (trial-division prime finder, Fibonacci + GCD + 3-level shadowing)
  - `x01`–`x04`: **Extra negative tests** (lexical, syntax panic-mode recovery, duplicate declarations, runtime division by zero)
- `expected/*.tac`: Expected Three-Address Code for every program that passes static checks (`b*`, `c*`, `i*`, and `x04_runtime_error`).
- `expected/*.out`: Expected stdout lines for valid programs, or expected formatted diagnostics for negative programs. (There are no `*.in` files because Mini-Lang has no interactive input construct.)
- `unit/test_*.py`: 38 `unittest` cases split into 5 classes (`TestScanner`, `TestParser`, `TestSemantics`, `TestCodegen`, `TestRuntime`).

## Running the Tests

```bash
# Run all 38 unit tests
python3 -m unittest discover -s tests/unit -v

# Run all 16 golden end-to-end tests
python3 scripts/run_tests.py

# Print Markdown pass/fail table
python3 scripts/run_tests.py --markdown
```

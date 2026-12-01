#!/usr/bin/env python3
"""End-to-end golden test harness for the Mini-Lang compiler."""

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.driver import format_compile_errors, run_pipeline

CATEGORY_ORDER = {"b": 0, "c": 1, "s": 2, "i": 3, "x": 4}
CATEGORY_LABELS = {
    "b": "basic",
    "c": "control flow",
    "s": "semantic error",
    "i": "integration",
    "x": "extra negative",
}


def _sort_key(path: Path) -> tuple[int, str]:
    prefix = path.stem[:1]
    return (CATEGORY_ORDER.get(prefix, 99), path.stem)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Mini-Lang end-to-end golden tests.")
    ap.add_argument("--update", action="store_true", help="Regenerate tests/expected/*.{tac,out}")
    ap.add_argument("--markdown", action="store_true", help="Emit test summary as Markdown table")
    args = ap.parse_args()

    prog_dir = REPO_ROOT / "tests" / "programs"
    exp_dir = REPO_ROOT / "tests" / "expected"
    exp_dir.mkdir(parents=True, exist_ok=True)

    programs = sorted(prog_dir.glob("*.src"), key=_sort_key)
    if not programs:
        print("error: no .src test programs found in tests/programs/", file=sys.stderr)
        return 1

    passed = 0
    negative_count = 0
    rows: list[tuple[str, str, str, str, str]] = []
    failures: list[str] = []

    for src_path in programs:
        name = src_path.stem
        cat = CATEGORY_LABELS.get(name[:1], "other")
        src_text = src_path.read_text(encoding="utf-8")
        res = run_pipeline(src_text)

        exp_tac_path = exp_dir / f"{name}.tac"
        exp_out_path = exp_dir / f"{name}.out"

        is_negative = not res.ok
        if is_negative:
            negative_count += 1

        actual_tac = ("\n".join(res.tac_lines) + "\n") if res.tac_lines is not None else None
        if res.ok:
            actual_out = ("\n".join(res.output or []) + "\n") if res.output else ""
            expected_desc = "runs"
            checked_desc = "TAC + output"
        elif res.failed_phase == "runtime" and res.runtime_error is not None:
            out_lines = list(res.output or []) + [str(res.runtime_error)]
            actual_out = "\n".join(out_lines) + "\n"
            expected_desc = "fails at run time"
            checked_desc = "TAC + output"
        else:
            actual_out = format_compile_errors(res, src_text, str(src_path)) + "\n"
            expected_desc = f"fails in {res.failed_phase}"
            checked_desc = "diagnostics"

        if args.update:
            if actual_tac is not None:
                exp_tac_path.write_text(actual_tac, encoding="utf-8")
            elif exp_tac_path.exists():
                exp_tac_path.unlink()
            exp_out_path.write_text(actual_out, encoding="utf-8")

        ok_test = True
        reasons: list[str] = []

        if actual_tac is not None:
            if not exp_tac_path.is_file():
                ok_test = False
                reasons.append(f"missing expected TAC file {exp_tac_path}")
            else:
                exp_tac = exp_tac_path.read_text(encoding="utf-8")
                if actual_tac != exp_tac:
                    ok_test = False
                    reasons.append("TAC mismatch vs expected .tac")
        else:
            if exp_tac_path.exists():
                ok_test = False
                reasons.append("compilation failed, but an expected .tac file exists")

        if not exp_out_path.is_file():
            ok_test = False
            reasons.append(f"missing expected output file {exp_out_path}")
        else:
            exp_out = exp_out_path.read_text(encoding="utf-8")
            if actual_out != exp_out:
                ok_test = False
                reasons.append("output/diagnostics mismatch vs expected .out")

        status = "PASS" if ok_test else "FAIL"
        if ok_test:
            passed += 1
        else:
            failures.append(f"{name}: {'; '.join(reasons)}")

        rows.append((name, cat, expected_desc, checked_desc, status))

    if args.markdown:
        print("| Test | Category | Expected result | Checked | Status |")
        print("|------|----------|-----------------|---------|--------|")
        for r in rows:
            print(f"| `{r[0]}` | {r[1]} | {r[2]} | {r[3]} | {r[4]} |")
    else:
        for r in rows:
            print(f"[{r[4]}] {r[0]:28s} ({r[1]:14s}) -> {r[2]}")

    print(f"\n{passed}/{len(programs)} tests passed ({negative_count} negative tests)")

    if failures:
        print("\nFailures:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

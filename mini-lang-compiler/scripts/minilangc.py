#!/usr/bin/env python3
"""Run all five Mini-Lang phases and serialize every intermediate artifact to disk."""

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.driver import format_compile_errors, run_pipeline
from src.ir import format_cfg
from src.parser import format_ast


def main() -> int:
    ap = argparse.ArgumentParser(
        description="End-to-end Mini-Lang driver writing tokens, AST, symbol table, TAC, CFG, and output."
    )
    ap.add_argument("source", help="Path to input .src file")
    ap.add_argument(
        "-o",
        "--output-dir",
        help="Output directory for artifacts (default: build/<program_name>)",
    )
    args = ap.parse_args()

    src_path = Path(args.source)
    if not src_path.is_file():
        print(f"error: source file not found: {src_path}", file=sys.stderr)
        return 1

    out_dir = Path(args.output_dir) if args.output_dir else Path("build") / src_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    source_text = src_path.read_text(encoding="utf-8")
    res = run_pipeline(source_text)

    # Write available phase artifacts up to the point reached
    (out_dir / "tokens.json").write_text(
        json.dumps([t.to_dict() for t in res.tokens], indent=2) + "\n",
        encoding="utf-8",
    )

    if res.ast is not None:
        (out_dir / "ast.json").write_text(json.dumps(res.ast, indent=2) + "\n", encoding="utf-8")
        (out_dir / "ast.txt").write_text(format_ast(res.ast) + "\n", encoding="utf-8")

    if res.semantic is not None:
        serializable_sem = {
            "status": res.semantic["status"],
            "summary": res.semantic["summary"],
            "symbol_table": res.semantic["symbol_table"],
            "errors": [d.to_dict() for d in res.semantic["errors"]],
            "warnings": [d.to_dict() for d in res.semantic["warnings"]],
            "annotated_ast": res.semantic["annotated_ast"],
        }
        (out_dir / "semantic.json").write_text(
            json.dumps(serializable_sem, indent=2) + "\n", encoding="utf-8"
        )

    if res.tac_lines is not None:
        (out_dir / "program.tac").write_text("\n".join(res.tac_lines) + "\n", encoding="utf-8")

    if res.cfg_blocks is not None:
        (out_dir / "cfg.txt").write_text(format_cfg(res.cfg_blocks), encoding="utf-8")

    if not res.ok:
        if res.failed_phase == "runtime" and res.runtime_error is not None:
            lines = list(res.output or []) + [str(res.runtime_error)]
            (out_dir / "output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            for out_line in res.output or []:
                print(out_line)
            print(str(res.runtime_error), file=sys.stderr)
            return 1
        err_report = format_compile_errors(res, source_text, str(src_path))
        (out_dir / "diagnostics.txt").write_text(err_report + "\n", encoding="utf-8")
        print(err_report, file=sys.stderr)
        return 1

    out_text = ("\n".join(res.output or []) + "\n") if res.output else ""
    (out_dir / "output.txt").write_text(out_text, encoding="utf-8")

    inst_count = sum(1 for l in (res.tac_lines or []) if not l.endswith(":"))
    print(f"[1/5] Scanner   : {len(res.tokens)} tokens -> {out_dir / 'tokens.json'}")
    print(f"[2/5] Parser    : {len(res.ast['statements'])} top-level statements -> {out_dir / 'ast.json'}")
    print(f"[3/5] Semantics : {res.semantic['summary']} -> {out_dir / 'semantic.json'}")
    print(
        f"[4/5] Codegen   : {inst_count} TAC instructions, "
        f"{len(res.cfg_blocks or [])} basic blocks -> {out_dir / 'program.tac'}, {out_dir / 'cfg.txt'}"
    )
    print(f"[5/5] Runtime   : {res.steps} steps -> {out_dir / 'output.txt'}")
    if res.output:
        print("\nProgram output:")
        for line in res.output:
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

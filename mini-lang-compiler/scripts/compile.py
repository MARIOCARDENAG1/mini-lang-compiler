#!/usr/bin/env python3
"""Compile a Mini-Lang .src file into Three-Address Code (.tac)."""

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.common import format_diagnostic
from src.driver import compile_source, format_compile_errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile Mini-Lang source (.src) to TAC (.tac).")
    ap.add_argument("source", help="Path to input .src file")
    ap.add_argument("-o", "--output", help="Path to output .tac file (prints to stdout if omitted)")
    ap.add_argument("--quiet-warnings", action="store_true", help="Suppress semantic warnings")
    args = ap.parse_args()

    src_path = Path(args.source)
    if not src_path.is_file():
        print(f"error: source file not found: {src_path}", file=sys.stderr)
        return 1

    source_text = src_path.read_text(encoding="utf-8")
    result = compile_source(source_text)

    if not result.ok:
        print(format_compile_errors(result, source_text, str(src_path)), file=sys.stderr)
        return 1

    if not args.quiet_warnings:
        for warn in result.warnings:
            print(format_diagnostic(warn, source_text=source_text, filename=str(src_path)), file=sys.stderr)

    tac_text = "\n".join(result.tac_lines or []) + "\n"
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(tac_text, encoding="utf-8")
    else:
        sys.stdout.write(tac_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())

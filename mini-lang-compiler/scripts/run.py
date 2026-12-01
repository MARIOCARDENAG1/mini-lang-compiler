#!/usr/bin/env python3
"""Execute a Three-Address Code (.tac) file on the Mini-Lang TAC virtual machine."""

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.runtime import TACMachine, TACRuntimeError


def main() -> int:
    ap = argparse.ArgumentParser(description="Run a Mini-Lang .tac program on TACMachine.")
    ap.add_argument("tac_file", help="Path to input .tac file")
    ap.add_argument(
        "--step-limit",
        type=int,
        default=1_000_000,
        help="Maximum executed TAC instructions before aborting (default: 1000000)",
    )
    args = ap.parse_args()

    tac_path = Path(args.tac_file)
    if not tac_path.is_file():
        print(f"error: TAC file not found: {tac_path}", file=sys.stderr)
        return 1

    tac_text = tac_path.read_text(encoding="utf-8")
    vm = TACMachine(step_limit=args.step_limit)
    try:
        output_lines = vm.run(tac_text)
    except TACRuntimeError as exc:
        for line in exc.output:
            print(line)
        print(str(exc), file=sys.stderr)
        return 1

    for line in output_lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

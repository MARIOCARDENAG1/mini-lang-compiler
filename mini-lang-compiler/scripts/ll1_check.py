#!/usr/bin/env python3
"""Compute FIRST/FOLLOW sets and verify that docs/grammar.txt is conflict-free LL(1)."""

import argparse
from pathlib import Path
import re
import sys

EPS = "epsilon"
END_MARKER = "$"


def load_grammar(path: Path) -> tuple[str, dict[str, list[list[str]]]]:
    grammar: dict[str, list[list[str]]] = {}
    start_symbol = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "->" not in line:
            raise ValueError(f"Invalid grammar line (missing '->'): {raw}")
        lhs_part, rhs_part = line.split("->", 1)
        lhs = lhs_part.strip()
        if not start_symbol:
            start_symbol = lhs
        alts = [alt.strip().split() for alt in re.split(r"(?<!\|)\|(?!\|)", rhs_part)]
        grammar.setdefault(lhs, []).extend(alts)
    return start_symbol, grammar


def compute_first_follow(
    start: str, grammar: dict[str, list[list[str]]]
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    nonterminals = set(grammar.keys())
    first: dict[str, set[str]] = {nt: set() for nt in nonterminals}

    def first_of_seq(seq: list[str]) -> set[str]:
        if seq == [EPS]:
            return {EPS}
        out: set[str] = set()
        for sym in seq:
            if sym not in nonterminals:
                out.add(sym)
                return out
            out.update(first[sym] - {EPS})
            if EPS not in first[sym]:
                return out
        out.add(EPS)
        return out

    changed = True
    while changed:
        changed = False
        for lhs, prods in grammar.items():
            for rhs in prods:
                before = len(first[lhs])
                first[lhs].update(first_of_seq(rhs))
                if len(first[lhs]) != before:
                    changed = True

    follow: dict[str, set[str]] = {nt: set() for nt in nonterminals}
    follow[start].add(END_MARKER)

    changed = True
    while changed:
        changed = False
        for lhs, prods in grammar.items():
            for rhs in prods:
                if rhs == [EPS]:
                    continue
                for idx, sym in enumerate(rhs):
                    if sym not in nonterminals:
                        continue
                    tail = rhs[idx + 1 :]
                    tail_first = first_of_seq(tail) if tail else {EPS}
                    before = len(follow[sym])
                    follow[sym].update(tail_first - {EPS})
                    if EPS in tail_first:
                        follow[sym].update(follow[lhs])
                    if len(follow[sym]) != before:
                        changed = True

    return first, follow


def check_ll1(grammar_path: Path) -> tuple[int, int, list[str], dict[str, set[str]], dict[str, set[str]]]:
    start, grammar = load_grammar(grammar_path)
    nonterminals = set(grammar.keys())
    first, follow = compute_first_follow(start, grammar)

    def first_of_seq(seq: list[str]) -> set[str]:
        if seq == [EPS]:
            return {EPS}
        out: set[str] = set()
        for sym in seq:
            if sym not in nonterminals:
                out.add(sym)
                return out
            out.update(first[sym] - {EPS})
            if EPS not in first[sym]:
                return out
        out.add(EPS)
        return out

    table: dict[tuple[str, str], list[str]] = {}
    conflicts: list[str] = []
    prod_count = 0

    for lhs, prods in grammar.items():
        for rhs in prods:
            prod_count += 1
            rhs_first = first_of_seq(rhs)
            for term in rhs_first - {EPS}:
                key = (lhs, term)
                if key in table and table[key] != rhs:
                    conflicts.append(
                        f"FIRST/FIRST conflict on ({lhs}, {term}): {table[key]} vs {rhs}"
                    )
                table[key] = rhs
            if EPS in rhs_first:
                for term in follow[lhs]:
                    key = (lhs, term)
                    if key in table and table[key] != rhs:
                        conflicts.append(
                            f"FIRST/FOLLOW conflict on ({lhs}, {term}): {table[key]} vs {rhs}"
                        )
                    table[key] = rhs

    return len(nonterminals), prod_count, conflicts, first, follow


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify LL(1) property of Mini-Lang grammar.")
    ap.add_argument(
        "grammar",
        nargs="?",
        default=str(Path(__file__).resolve().parents[1] / "docs" / "grammar.txt"),
        help="Path to grammar file (default: docs/grammar.txt)",
    )
    ap.add_argument("--verbose", action="store_true", help="Print FIRST and FOLLOW sets")
    args = ap.parse_args()

    path = Path(args.grammar)
    nt_count, prod_count, conflicts, first, follow = check_ll1(path)

    if args.verbose:
        for nt in first:
            print(f"FIRST({nt:12s}) = {sorted(first[nt])}")
            print(f"FOLLOW({nt:11s}) = {sorted(follow[nt])}")

    if conflicts:
        print(f"Grammar is NOT LL(1): {len(conflicts)} conflict(s) found:", file=sys.stderr)
        for c in conflicts:
            print(f"  - {c}", file=sys.stderr)
        return 1

    print(
        f"The grammar IS LL(1): {nt_count} non-terminals, "
        f"{prod_count} productions, 0 conflicts."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

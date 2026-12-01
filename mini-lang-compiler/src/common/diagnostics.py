"""Shared diagnostic types and formatting utilities used across all compiler phases."""

from dataclasses import asdict, dataclass
import os
from typing import Optional


@dataclass(frozen=True)
class Diagnostic:
    """Structured compiler diagnostic reported by lexical, syntax, semantic, or runtime stages."""

    phase: str
    line: int
    column: int
    message: str
    hint: Optional[str] = None
    severity: str = "error"

    def to_dict(self) -> dict:
        return asdict(self)


def format_diagnostic(
    diag: Diagnostic,
    source_text: Optional[str] = None,
    filename: str = "<input>",
    show_snippet: Optional[bool] = None,
) -> str:
    """Format a Diagnostic with 1-based line:column, optional source caret, and hint."""
    base = os.path.basename(filename) if filename != "<input>" else filename
    label = f"{diag.phase} {diag.severity}"
    lines = [f"{base}:{diag.line}:{diag.column}: {label}: {diag.message}"]

    if show_snippet is None:
        show_snippet = diag.hint is not None or diag.phase in ("lexical", "syntax")

    if show_snippet and source_text and diag.line >= 1:
        src_lines = source_text.splitlines()
        if diag.line <= len(src_lines):
            raw_line = src_lines[diag.line - 1]
            stripped = raw_line.lstrip(" \t")
            leading = len(raw_line) - len(stripped)
            caret_offset = max(0, (diag.column - 1) - leading)
            lines.append(f"    {stripped}")
            lines.append(f"    {' ' * caret_offset}^")

    if diag.hint:
        lines.append(f"  hint: {diag.hint}")

    return "\n".join(lines)

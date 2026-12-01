"""Phase 1: Regular-expression lexical scanner for Mini-Lang."""

from dataclasses import asdict, dataclass
import re
from typing import Optional

from src.common import Diagnostic

KEYWORDS: dict[str, str] = {
    "int": "INT",
    "bool": "BOOL",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "print": "PRINT",
    "true": "TRUE",
    "false": "FALSE",
}

TOKEN_KINDS: tuple[str, ...] = (
    # Keywords
    "INT",
    "BOOL",
    "IF",
    "ELSE",
    "WHILE",
    "PRINT",
    "TRUE",
    "FALSE",
    # Identifiers and literals
    "IDENTIFIER",
    "NUMBER",
    # Arithmetic operators
    "PLUS",
    "MINUS",
    "STAR",
    "SLASH",
    "PERCENT",
    # Relational operators
    "LESS",
    "LESS_EQUAL",
    "GREATER",
    "GREATER_EQUAL",
    "EQUAL",
    "NOT_EQUAL",
    # Logical operators and assignment
    "AND",
    "OR",
    "NOT",
    "ASSIGN",
    # Delimiters and end-of-stream
    "LPAREN",
    "RPAREN",
    "LBRACE",
    "RBRACE",
    "SEMICOLON",
    "COMMA",
    "EOF",
)

# Ordered so multi-character operators match before single-character prefixes.
_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("LESS_EQUAL", re.compile(r"<=")),
    ("GREATER_EQUAL", re.compile(r">=")),
    ("EQUAL", re.compile(r"==")),
    ("NOT_EQUAL", re.compile(r"!=")),
    ("AND", re.compile(r"&&")),
    ("OR", re.compile(r"\|\|")),
    ("PLUS", re.compile(r"\+")),
    ("MINUS", re.compile(r"-")),
    ("STAR", re.compile(r"\*")),
    ("SLASH", re.compile(r"/")),
    ("PERCENT", re.compile(r"%")),
    ("LESS", re.compile(r"<")),
    ("GREATER", re.compile(r">")),
    ("ASSIGN", re.compile(r"=")),
    ("NOT", re.compile(r"!")),
    ("LPAREN", re.compile(r"\(")),
    ("RPAREN", re.compile(r"\)")),
    ("LBRACE", re.compile(r"\{")),
    ("RBRACE", re.compile(r"\}")),
    ("SEMICOLON", re.compile(r";")),
    ("COMMA", re.compile(r",")),
    ("IDENTIFIER", re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")),
    ("NUMBER", re.compile(r"[0-9]+")),
]


@dataclass(frozen=True)
class Token:
    """Single lexical token with 1-based source coordinates."""

    kind: str
    lexeme: str
    line: int
    column: int

    def to_dict(self) -> dict:
        return asdict(self)


def _advance_coords(segment: str, line: int, col: int) -> tuple[int, int]:
    for ch in segment:
        if ch == "\n":
            line += 1
            col = 1
        else:
            col += 1
    return line, col


def _error_hint(ch: str) -> Optional[str]:
    if ch == "&":
        return "single '&' is not supported; use '&&' for logical AND"
    if ch == "|":
        return "single '|' is not supported; use '||' for logical OR"
    return "remove this character or check operator spelling"


def scan(text: str) -> tuple[list[Token], list[Diagnostic]]:
    """Tokenize Mini-Lang source text into (tokens, lexical_diagnostics)."""
    tokens: list[Token] = []
    diagnostics: list[Diagnostic] = []
    pos = 0
    n = len(text)
    line = 1
    col = 1

    while pos < n:
        ch = text[pos]

        # 1. Whitespace
        if ch in " \t\r\n":
            line, col = _advance_coords(ch, line, col)
            pos += 1
            continue

        # 2. Single-line comment //
        if text.startswith("//", pos):
            end = text.find("\n", pos)
            if end == -1:
                end = n
            segment = text[pos:end]
            line, col = _advance_coords(segment, line, col)
            pos = end
            continue

        # 3. Block comment /* ... */
        if text.startswith("/*", pos):
            end = text.find("*/", pos + 2)
            if end == -1:
                diagnostics.append(
                    Diagnostic(
                        phase="lexical",
                        line=line,
                        column=col,
                        message="unterminated block comment",
                        hint="close the block comment with '*/'",
                    )
                )
                break
            segment = text[pos : end + 2]
            line, col = _advance_coords(segment, line, col)
            pos = end + 2
            continue

        # 4. Longest-match token scan
        best_kind: Optional[str] = None
        best_lexeme = ""
        for kind, pattern in _RULES:
            m = pattern.match(text, pos)
            if m:
                lex = m.group(0)
                if len(lex) > len(best_lexeme):
                    best_kind = kind
                    best_lexeme = lex

        if best_kind is not None:
            if best_kind == "IDENTIFIER" and best_lexeme in KEYWORDS:
                best_kind = KEYWORDS[best_lexeme]
            tokens.append(Token(kind=best_kind, lexeme=best_lexeme, line=line, column=col))
            line, col = _advance_coords(best_lexeme, line, col)
            pos += len(best_lexeme)
            continue

        # 5. Unrecognized character: report diagnostic and recover by skipping 1 char
        diagnostics.append(
            Diagnostic(
                phase="lexical",
                line=line,
                column=col,
                message=f"unexpected character {ch!r}",
                hint=_error_hint(ch),
            )
        )
        line, col = _advance_coords(ch, line, col)
        pos += 1

    return tokens, diagnostics

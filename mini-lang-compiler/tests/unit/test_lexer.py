"""Unit tests for Phase 1: Lexical Scanner (8 tests)."""

import unittest

from src.lexer import KEYWORDS, TOKEN_KINDS, scan


class TestScanner(unittest.TestCase):
    """Tests keyword recognition, longest match, source positions, comments, and error hints."""

    def test_01_keywords_vs_identifiers(self) -> None:
        tokens, errors = scan("int bool if else while print true false integer while_loop")
        self.assertEqual(errors, [])
        kinds = [t.kind for t in tokens]
        self.assertEqual(
            kinds,
            [
                "INT",
                "BOOL",
                "IF",
                "ELSE",
                "WHILE",
                "PRINT",
                "TRUE",
                "FALSE",
                "IDENTIFIER",
                "IDENTIFIER",
            ],
        )

    def test_02_longest_match_operators(self) -> None:
        tokens, errors = scan("< <= > >= = == ! != && ||")
        self.assertEqual(errors, [])
        self.assertEqual(
            [t.kind for t in tokens],
            [
                "LESS",
                "LESS_EQUAL",
                "GREATER",
                "GREATER_EQUAL",
                "ASSIGN",
                "EQUAL",
                "NOT",
                "NOT_EQUAL",
                "AND",
                "OR",
            ],
        )

    def test_03_arithmetic_and_delimiters(self) -> None:
        tokens, errors = scan("x = (12 + 34) * 5 - 6 / 2 % 3;")
        self.assertEqual(errors, [])
        for tok in tokens:
            self.assertIn(tok.kind, TOKEN_KINDS)
        self.assertEqual(len(KEYWORDS), 8)

    def test_04_line_and_column_positions(self) -> None:
        tokens, errors = scan("int x;\n  x = 42;")
        self.assertEqual(errors, [])
        self.assertEqual((tokens[0].line, tokens[0].column), (1, 1))
        self.assertEqual((tokens[1].line, tokens[1].column), (1, 5))
        self.assertEqual((tokens[2].line, tokens[2].column), (1, 6))
        self.assertEqual((tokens[3].line, tokens[3].column), (2, 3))
        self.assertEqual((tokens[5].line, tokens[5].column), (2, 7))

    def test_05_line_and_block_comments_ignored(self) -> None:
        src = "// header comment\nint /* inline\nmultiline */ y;\n"
        tokens, errors = scan(src)
        self.assertEqual(errors, [])
        self.assertEqual([t.lexeme for t in tokens], ["int", "y", ";"])
        self.assertEqual((tokens[1].line, tokens[1].column), (3, 14))

    def test_06_single_ampersand_and_pipe_hints(self) -> None:
        _, errors = scan("ok = a & b | c;")
        self.assertEqual(len(errors), 2)
        self.assertIn("&&", errors[0].hint or "")
        self.assertIn("||", errors[1].hint or "")

    def test_07_recovery_after_invalid_character(self) -> None:
        tokens, errors = scan("int @ x;")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].phase, "lexical")
        self.assertEqual([t.kind for t in tokens], ["INT", "IDENTIFIER", "SEMICOLON"])

    def test_08_unterminated_block_comment(self) -> None:
        _, errors = scan("int x; /* never closed")
        self.assertEqual(len(errors), 1)
        self.assertIn("unterminated", errors[0].message)


if __name__ == "__main__":
    unittest.main()

# Mini-Lang Language Specification

Version `v1.0` — Formal lexical, syntactic, static typing, and dynamic operational specification for **Mini-Lang**.

---

## 1. Scope and Non-Goals

Mini-Lang is a small, statically typed imperative language targeting educational Three-Address Code (TAC) compilation.

- **Supported:** `int` and `bool` types (no implicit casts), variable declarations with deterministic defaults (`0` and `false`), assignments, arithmetic (`+`, `-`, `*`, `/`, `%`, unary `-`), relational (`<`, `<=`, `>`, `>=`, `==`, `!=`), short-circuit logical (`&&`, `||`, `!`), nested lexical block scopes `{ ... }`, `if / else / else if`, `while` loops, `print(expr);`, and `//` or `/* ... */` comments.
- **Out of scope:** Floating-point numbers, strings, arrays, functions, OOP, exceptions, standard input, declaration-time initializers (`int x = 1;`), and IR optimizations (SSA, constant folding).

---

## 2. Lexical Specification (`src/lexer`)

Whitespace (`' '`, `'\t'`, `'\r'`, `'\n'`), single-line comments (`// ...`), and non-nested block comments (`/* ... */`) separate tokens and advance 1-based `line:column` coordinates. Scanning uses longest-match disambiguation.

- **Keywords:** `int` (`INT`), `bool` (`BOOL`), `if` (`IF`), `else` (`ELSE`), `while` (`WHILE`), `print` (`PRINT`), `true` (`TRUE`), `false` (`FALSE`).
- **Identifiers:** `[a-zA-Z_][a-zA-Z0-9_]*` (`IDENTIFIER`, when not a keyword).
- **Integer literals:** `[0-9]+` (`NUMBER`).
- **Operators:**
  - Arithmetic: `+` (`PLUS`), `-` (`MINUS`), `*` (`STAR`), `/` (`SLASH`), `%` (`PERCENT`)
  - Relational: `<` (`LESS`), `<=` (`LESS_EQUAL`), `>` (`GREATER`), `>=` (`GREATER_EQUAL`), `==` (`EQUAL`), `!=` (`NOT_EQUAL`)
  - Logical & assignment: `&&` (`AND`), `||` (`OR`), `!` (`NOT`), `=` (`ASSIGN`)
- **Delimiters:** `(` (`LPAREN`), `)` (`RPAREN`), `{` (`LBRACE`), `}` (`RBRACE`), `;` (`SEMICOLON`), `,` (`COMMA`), end-of-file (`EOF`).

---

## 3. LL(1) Context-Free Grammar & Precedence (`docs/grammar.txt`)

The grammar contains **31 non-terminals** and **59 productions**, verified conflict-free by `scripts/ll1_check.py`:

```text
program      -> stmt_list EOF
stmt_list    -> stmt stmt_list | epsilon
stmt         -> declaration | assignment | while_stmt | if_stmt | print_stmt | block
declaration  -> type IDENTIFIER ;
type         -> int | bool
assignment   -> IDENTIFIER = expression ;
while_stmt   -> while ( expression ) block
if_stmt      -> if ( expression ) block else_part
else_part    -> else else_body | epsilon
else_body    -> block | if_stmt
print_stmt   -> print ( expression ) ;
block        -> { stmt_list }

expression   -> or_expr
or_expr      -> and_expr or_tail          or_tail  -> || and_expr or_tail | epsilon
and_expr     -> eq_expr and_tail          and_tail -> && eq_expr and_tail | epsilon
eq_expr      -> rel_expr eq_tail          eq_tail  -> (== | !=) rel_expr eq_tail | epsilon
rel_expr     -> add_expr rel_tail         rel_tail -> (< | <= | > | >=) add_expr rel_tail | epsilon
add_expr     -> mul_expr add_tail         add_tail -> (+ | -) mul_expr add_tail | epsilon
mul_expr     -> unary mul_tail            mul_tail -> (* | / | %) unary mul_tail | epsilon
unary        -> ! unary | - unary | primary
primary      -> NUMBER | true | false | IDENTIFIER | ( expression )
```

### Operator Precedence (Lowest to Highest)

| Level | Operators | Associativity | Operand -> Result Types |
|---|---|---|---|
| 1 (lowest) | `\|\|` | Left | `bool, bool -> bool` (short-circuit) |
| 2 | `&&` | Left | `bool, bool -> bool` (short-circuit) |
| 3 | `==`, `!=` | Left | `T, T -> bool` (`T` in `{int, bool}`) |
| 4 | `<`, `<=`, `>`, `>=` | Left | `int, int -> bool` |
| 5 | `+`, `-` | Left | `int, int -> int` |
| 6 | `*`, `/`, `%` | Left | `int, int -> int` |
| 7 (highest) | unary `-`, unary `!` | Right | `- : int -> int`, `! : bool -> bool` |

---

## 4. Static Typing Rules (`src/semantics`)

Let typing environment `Gamma` map visible variable names to types `tau in {int, bool}`:

1. **R1 (Declaration before use):** Reading or assigning identifier `x` requires `x in dom(Gamma)` in the current or an enclosing lexical scope.
2. **R2 (Single declaration per scope):** Declaring `tau x;` in a block fails if `x` is already declared in the *same* innermost block; redeclaring `x` in a nested inner block is allowed (shadowing) and allocates a fresh physical storage name (`x_1`, `x_2`, ...).
3. **R3 (Strict type consistency):**
   - `Gamma |- n : int`, `Gamma |- true : bool`, `Gamma |- false : bool`.
   - `x = e;` requires `Gamma(x) == tau` and `Gamma |- e : tau`.
   - Arithmetic and ordering operators require `int` operands; `==` and `!=` require both operands to have the same type `tau`; `&&` and `||` require `bool` operands.
4. **R4 (Boolean guards):** `if (c) ...` and `while (c) ...` require `Gamma |- c : bool`.
5. **Reserved temporaries:** User variables matching `t<N>` (e.g., `t1`) map to storage `t1_1` so user names never collide with compiler temporaries.

---

## 5. Dynamic Semantics & Translation Scheme (`src/ir`, `src/runtime`)

- **Default initialization:** `int x;` emits `x := 0`; `bool ok;` emits `ok := false`.
- **Integer division & modulo:** Truncates toward zero following C99 semantics (`-7 / 2 == -3` and `-7 % 2 == -1`). Division or modulo by `0` raises a deterministic `TACRuntimeError` citing the offending TAC line.
- **Short-circuit evaluation:** `a && b` skips `b` when `a` is `false`; `a || b` skips `b` when `a` is `true`.
- **Execution safety:** `TACMachine` validates all jump labels at load time and enforces a configurable instruction step limit (default `1,000,000`) to halt non-terminating loops cleanly.

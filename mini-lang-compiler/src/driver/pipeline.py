"""Pipeline driver coordinating all five Mini-Lang compiler phases with fail-fast semantics."""

from dataclasses import dataclass, field
from typing import Optional

from src.common import Diagnostic, format_diagnostic
from src.ir import BasicBlock, build_cfg, generate
from src.lexer import Token, scan
from src.parser import parse
from src.runtime import TACMachine, TACRuntimeError
from src.semantics import analyze


@dataclass
class PipelineResult:
    """Complete result bundle across lexical, syntactic, semantic, IR, and runtime phases."""

    ok: bool
    failed_phase: Optional[str] = None
    tokens: list[Token] = field(default_factory=list)
    ast: Optional[dict] = None
    semantic: Optional[dict] = None
    tac_lines: Optional[list[str]] = None
    cfg_blocks: Optional[list[BasicBlock]] = None
    output: Optional[list[str]] = None
    steps: int = 0
    errors: list[Diagnostic] = field(default_factory=list)
    warnings: list[Diagnostic] = field(default_factory=list)
    runtime_error: Optional[TACRuntimeError] = None


def compile_source(source_text: str) -> PipelineResult:
    """Run Phases 1-4 (Scanner -> Parser -> Semantics -> TAC/CFG) with fail-fast boundaries."""
    # Phase 1: Lexical analysis
    tokens, lex_errors = scan(source_text)
    if lex_errors:
        return PipelineResult(
            ok=False,
            failed_phase="lexical",
            tokens=tokens,
            errors=lex_errors,
        )

    # Phase 2: Syntactic analysis (LL(1) recursive descent)
    ast, syn_errors = parse(tokens)
    if syn_errors:
        return PipelineResult(
            ok=False,
            failed_phase="syntax",
            tokens=tokens,
            ast=ast,
            errors=syn_errors,
        )

    # Phase 3: Static semantic analysis
    sem_report = analyze(ast)
    sem_errors: list[Diagnostic] = sem_report["errors"]
    sem_warnings: list[Diagnostic] = sem_report["warnings"]
    if sem_errors:
        return PipelineResult(
            ok=False,
            failed_phase="semantic",
            tokens=tokens,
            ast=ast,
            semantic=sem_report,
            errors=sem_errors,
            warnings=sem_warnings,
        )

    # Phase 4: Three-Address Code and Basic-Block CFG generation
    tac_lines = generate(sem_report["annotated_ast"])
    cfg_blocks = build_cfg(tac_lines)

    return PipelineResult(
        ok=True,
        tokens=tokens,
        ast=ast,
        semantic=sem_report,
        tac_lines=tac_lines,
        cfg_blocks=cfg_blocks,
        warnings=sem_warnings,
    )


def run_pipeline(source_text: str, step_limit: int = 1_000_000) -> PipelineResult:
    """Run all five phases (compile_source + TACMachine execution)."""
    res = compile_source(source_text)
    if not res.ok or res.tac_lines is None:
        return res

    vm = TACMachine(step_limit=step_limit)
    tac_text = "\n".join(res.tac_lines)
    try:
        output = vm.run(tac_text)
        res.output = output
        res.steps = vm.steps
    except TACRuntimeError as exc:
        res.ok = False
        res.failed_phase = "runtime"
        res.output = exc.output
        res.steps = vm.steps
        res.runtime_error = exc
    return res


def format_compile_errors(result: PipelineResult, source_text: str, filename: str) -> str:
    """Render all diagnostics from a failed front-end phase plus summary footer."""
    rendered = [
        format_diagnostic(diag, source_text=source_text, filename=filename)
        for diag in result.errors
    ]
    rendered.append(
        f"compilation failed in the {result.failed_phase} phase ({len(result.errors)} error(s))"
    )
    return "\n".join(rendered)

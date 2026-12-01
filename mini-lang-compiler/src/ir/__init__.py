"""Intermediate representation (TAC + CFG) package for Mini-Lang."""

from .basic_blocks import BasicBlock, build_cfg, format_cfg
from .tac_generator import COMPARISONS, TACGenerator, generate

__all__ = [
    "BasicBlock",
    "COMPARISONS",
    "TACGenerator",
    "build_cfg",
    "format_cfg",
    "generate",
]

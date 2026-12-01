"""Basic-block partitioning (leader algorithm) and Control-Flow Graph (CFG) builder."""

from dataclasses import dataclass, field
import re

_GOTO_RE = re.compile(r"^goto\s+(L\w+)$")
_COND_RE = re.compile(r"^(?:if|ifFalse)\s+.+\s+goto\s+(L\w+)$")


@dataclass
class BasicBlock:
    """Single basic block in the TAC Control-Flow Graph."""

    name: str
    labels: list[str] = field(default_factory=list)
    instructions: list[str] = field(default_factory=list)
    successors: list[tuple[str, str]] = field(default_factory=list)  # (edge_kind, target_block)


def build_cfg(tac_lines: list[str]) -> list[BasicBlock]:
    """Split TAC lines into BasicBlocks using the classic Dragon-Book leader algorithm."""
    # Attach labels to the next instruction index (or virtual exit slot at end).
    insts: list[str] = []
    labels_at: dict[int, list[str]] = {}

    for raw in tac_lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            lbl = line[:-1].strip()
            labels_at.setdefault(len(insts), []).append(lbl)
        else:
            insts.append(line)

    has_trailing_exit = len(insts) in labels_at
    total_slots = len(insts) + (1 if has_trailing_exit else 0)
    if total_slots == 0:
        return []

    leaders: set[int] = {0}
    for idx in labels_at:
        leaders.add(idx)

    for idx, inst in enumerate(insts):
        if _GOTO_RE.match(inst) or _COND_RE.match(inst):
            if idx + 1 < total_slots:
                leaders.add(idx + 1)

    sorted_leaders = sorted(leaders)
    blocks: list[BasicBlock] = []
    label_to_block: dict[str, str] = {}

    for b_idx, start in enumerate(sorted_leaders):
        end = sorted_leaders[b_idx + 1] if b_idx + 1 < len(sorted_leaders) else total_slots
        b_name = f"B{b_idx + 1}"
        blk_labels: list[str] = []
        for pos in range(start, end):
            for lbl in labels_at.get(pos, []):
                blk_labels.append(lbl)
                label_to_block[lbl] = b_name

        if start == len(insts):
            blk_insts = ["(exit)"]
        else:
            blk_insts = insts[start : min(end, len(insts))]

        blocks.append(BasicBlock(name=b_name, labels=blk_labels, instructions=blk_insts))

    # Wire CFG edges
    for b_idx, blk in enumerate(blocks):
        if blk.instructions == ["(exit)"] or not blk.instructions:
            continue
        last = blk.instructions[-1]
        m_goto = _GOTO_RE.match(last)
        m_cond = _COND_RE.match(last)
        if m_goto:
            target_lbl = m_goto.group(1)
            if target_lbl in label_to_block:
                blk.successors.append(("jump", label_to_block[target_lbl]))
        elif m_cond:
            target_lbl = m_cond.group(1)
            if target_lbl in label_to_block:
                blk.successors.append(("jump", label_to_block[target_lbl]))
            if b_idx + 1 < len(blocks):
                blk.successors.append(("fall", blocks[b_idx + 1].name))
        else:
            if b_idx + 1 < len(blocks):
                blk.successors.append(("fall", blocks[b_idx + 1].name))

    return blocks


def format_cfg(blocks: list[BasicBlock]) -> str:
    """Render basic blocks and CFG edges as plain text for cfg.txt."""
    out: list[str] = []
    for blk in blocks:
        lbl_tag = f" [{', '.join(blk.labels)}]" if blk.labels else ""
        out.append(f"{blk.name}{lbl_tag}:")
        for inst in blk.instructions:
            out.append(f"    {inst}")
        if blk.successors:
            edges = ", ".join(f"{kind} -> {dst}" for kind, dst in blk.successors)
            out.append(f"    edges: {edges}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"

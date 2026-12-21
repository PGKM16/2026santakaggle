"""Core data model and the exact referee for Santa 2026 (The Elf Calculator).

Rules (as replayed by every top public notebook):
  * `registers` registers (48); starting values sit in registers 0..k-1, the rest are empty.
  * instruction [op, i, j, d] writes R[i] op R[j] into R[d], op in + - * /.
  * every result must be an integer in [1, value_limit]; division must be exact.
  * every target must appear in some register at least once; at most 4096 instructions.
  * score = total number of instructions over all puzzles (lower is better).
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

csv.field_size_limit(1 << 30)

MAX_LEN = 4096
MAX_CELL_BYTES = 131072


@dataclass(frozen=True)
class Puzzle:
    id: str
    starts: tuple
    targets: tuple
    limit: int
    registers: int


def apply_op(op: str, a: int, b: int):
    """Result of a op b, or None if the operation is invalid (inexact division / unknown op)."""
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if b != 0 and a % b == 0:
            return a // b
        return None
    return None


def replay(p: Puzzle, prog) -> int:
    """Exact referee. Returns the program length, raises ValueError if invalid."""
    if not isinstance(prog, list) or len(prog) > MAX_LEN:
        raise ValueError("program is not a list of at most 4096 instructions")
    R = p.registers
    regs = list(p.starts) + [None] * (R - len(p.starts))
    need = set(p.targets) - set(p.starts)
    for k, ins in enumerate(prog):
        if not (isinstance(ins, list) and len(ins) == 4):
            raise ValueError(f"{k}: malformed instruction {ins!r}")
        op, i, j, d = ins
        for r in (i, j, d):
            if type(r) is not int or not 0 <= r < R:
                raise ValueError(f"{k}: bad register {r!r}")
        a, b = regs[i], regs[j]
        if a is None or b is None:
            raise ValueError(f"{k}: read of empty register")
        v = apply_op(op, a, b)
        if v is None:
            raise ValueError(f"{k}: invalid op {op!r} on ({a}, {b})")
        if not 1 <= v <= p.limit:
            raise ValueError(f"{k}: value {v} outside [1, {p.limit}]")
        regs[d] = v
        need.discard(v)
    if need:
        raise ValueError(f"{len(need)} targets never produced, e.g. {sorted(need)[:3]}")
    return len(prog)


def is_valid(p: Puzzle, prog) -> bool:
    try:
        replay(p, prog)
        return True
    except ValueError:
        return False


# ── I/O ───────────────────────────────────────────────────────────────────────────────────────

def load_puzzles(path) -> dict[str, Puzzle]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {
            r["id"]: Puzzle(r["id"], tuple(json.loads(r["starting_values"])), tuple(json.loads(r["targets"])),
                            int(r["value_limit"]), int(r["registers"]))
            for r in csv.DictReader(f)
        }


def read_submission(path) -> dict[str, list]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        header = next(rd)
        if header != ["id", "program"]:
            raise ValueError(f"{path}: unexpected header {header}")
        return {pid: json.loads(prog) for pid, prog in rd}


def write_submission(path, puzzles: dict[str, Puzzle], progs: dict[str, list]) -> int:
    """Write a submission after replaying every program; returns the total score."""
    total = 0
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "program"])
        for pid in sorted(puzzles):
            prog = progs[pid]
            total += replay(puzzles[pid], prog)
            cell = json.dumps(prog, separators=(",", ":"))
            if len(cell.encode()) > MAX_CELL_BYTES:
                raise ValueError(f"{pid}: cell exceeds 128 KiB")
            w.writerow([pid, cell])
    tmp.replace(path)
    return total


# ── value-DAG view of a program ───────────────────────────────────────────────────────────────

def values_of(p: Puzzle, prog) -> list[int]:
    """Value written by each instruction."""
    regs = list(p.starts) + [None] * (p.registers - len(p.starts))
    out = []
    for op, i, j, d in prog:
        v = apply_op(op, regs[i], regs[j])
        regs[d] = v
        out.append(v)
    return out


def recipes_of(p: Puzzle, prog) -> dict[int, tuple]:
    """value -> (op, a, b) for the first instruction that produced each non-start value."""
    regs = list(p.starts) + [None] * (p.registers - len(p.starts))
    rec = {}
    S = set(p.starts)
    for op, i, j, d in prog:
        a, b = regs[i], regs[j]
        v = apply_op(op, a, b)
        regs[d] = v
        if v not in S and v not in rec:
            rec[v] = (op, a, b)
    return rec


def needed_recipes(p: Puzzle, rec: dict[int, tuple]) -> dict[int, tuple]:
    """Restrict a recipe map to the cone of the targets (drops dead values)."""
    S = set(p.starts)
    need, st = {}, [t for t in set(p.targets) if t not in S]
    while st:
        v = st.pop()
        if v in need or v in S:
            continue
        need[v] = rec[v]
        _, a, b = rec[v]
        st += [a, b]
    return need


def peak_registers(prog) -> int:
    """Registers holding a value that is read later, plus the one being written, at the worst step."""
    live, worst = set(), 0
    for _, a, b, d in reversed(prog):
        live.discard(d)
        live.add(a)
        live.add(b)
        worst = max(worst, len(live | {d}))
    return worst

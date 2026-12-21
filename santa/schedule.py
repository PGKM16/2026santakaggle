"""Turn a value DAG (value -> (op, a, b)) into a program that fits into the register file.

Every value is computed exactly once (no recomputation), so the program length is the number of
derived values; the only question is whether some topological order fits into `registers`.
Greedy list scheduling on "net registers consumed", with randomised restarts.
"""
from __future__ import annotations

import random

from .core import Puzzle, replay


def schedule(p: Puzzle, recipes: dict[int, tuple], tries: int = 64, seed: int = 0):
    """Return a valid program for the recipe map or None if no attempt fit into p.registers."""
    starts = list(p.starts)
    S = set(starts)
    nodes = [v for v in recipes if v not in S]
    users: dict[int, set] = {v: set() for v in list(S) + nodes}
    for v in nodes:
        _, a, b = recipes[v]
        if a not in users or b not in users:
            raise KeyError(f"recipe of {v} uses unknown value {a if a not in users else b}")
        users[a].add(v)
        users[b].add(v)
    rng = random.Random(seed)
    for t in range(tries):
        prog = _attempt(p, recipes, nodes, users, rng, noise=0.0 if t == 0 else 0.35 + 0.65 * t / tries)
        if prog is not None:
            return prog
    return None


def _attempt(p, recipes, nodes, users, rng, noise):
    R = p.registers
    remaining = {v: len(u) for v, u in users.items()}       # consumers not yet scheduled
    reg_of = {}
    free = []
    for r, v in enumerate(p.starts):
        if v in reg_of:                                      # duplicate start value: extra copy is free
            free.append(r)
            continue
        reg_of[v] = r
        if remaining[v] == 0:
            free.append(r)
    free += list(range(len(p.starts), R))
    live = {v for v in reg_of if remaining[v] > 0}

    pending = {v: sum(1 for x in {recipes[v][1], recipes[v][2]} if x not in reg_of) for v in nodes}
    waiting: dict[int, list] = {}
    for v in nodes:
        for x in {recipes[v][1], recipes[v][2]}:
            if x not in reg_of:
                waiting.setdefault(x, []).append(v)
    ready = {v for v in nodes if pending[v] == 0}
    done = set()
    prog = []

    while ready:
        best, best_key = None, None
        for v in ready:
            _, a, b = recipes[v]
            ops = {a, b}
            dying = sum(1 for x in ops if remaining[x] == 1)
            occupied_after = len(live) - dying
            if occupied_after >= R:                          # no register to write into
                continue
            delta = (1 if remaining[v] > 0 else 0) - dying
            urgency = -sum(1.0 / remaining[x] for x in ops if remaining[x] > 0)
            key = (delta + noise * rng.random() * 2, urgency + noise * rng.random(), rng.random())
            if best_key is None or key < best_key:
                best, best_key = v, key
        if best is None:
            return None
        v = best
        op, a, b = recipes[v]
        ra, rb = reg_of[a], reg_of[b]
        for x in {a, b}:
            remaining[x] -= 1
        dying_regs = [reg_of[x] for x in {a, b} if remaining[x] == 0 and x in live]
        for x in {a, b}:
            if remaining[x] == 0:
                live.discard(x)
        # choose destination: a dying operand's register, else a free one
        if dying_regs:
            d = dying_regs[0]
            free += dying_regs[1:]
        else:
            d = free.pop()
        # whoever lived in d before is gone (either dying operand or free slot)
        for x in [x for x, r in reg_of.items() if r == d]:
            del reg_of[x]
        prog.append([op, ra, rb, d])
        reg_of[v] = d
        if remaining[v] > 0:
            live.add(v)
        else:
            free.append(d)
            del reg_of[v]
        done.add(v)
        ready.discard(v)
        for w in waiting.get(v, ()):
            pending[w] -= 1
            if pending[w] == 0:
                ready.add(w)
    if len(done) != len(nodes):
        return None
    return prog


def reschedule(p: Puzzle, prog, tries: int = 64, seed: int = 0):
    """Re-derive the value DAG of a valid program, drop dead values, and schedule it again."""
    from .core import needed_recipes, recipes_of
    rec = needed_recipes(p, recipes_of(p, prog))
    out = schedule(p, rec, tries=tries, seed=seed)
    if out is not None:
        replay(p, out)
    return out

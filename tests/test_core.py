"""Self-tests: referee edge cases and scheduler round-trips on random programs.  Run: python -m tests.test_core"""
import random

from santa.core import Puzzle, needed_recipes, recipes_of, replay, values_of
from santa.schedule import reschedule, schedule


def test_referee():
    toy = Puzzle("toy", (3,), (1, 2, 5, 8), 9, 48)
    assert replay(toy, [["/", 0, 0, 1], ["-", 0, 1, 2], ["+", 0, 2, 3], ["+", 0, 3, 4]]) == 4
    for bad in ([["-", 0, 0, 1]], [["*", 0, 0, 1], ["*", 1, 1, 1]], [["+", 2, 2, 1]], [], [["/", 0, 0, 48]]):
        try:
            replay(toy, bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def random_program(rng, nstarts=3, length=60, limit=10**9, R=48):
    starts = tuple(rng.sample(range(2, 50), nstarts))
    regs = list(starts) + [None] * (R - nstarts)
    prog, vals = [], set(starts)
    for _ in range(200 * length):
        if len(prog) >= length:
            break
        filled = [r for r in range(R) if regs[r] is not None]
        i, j = rng.choice(filled), rng.choice(filled)
        op = rng.choice("+-*/")
        a, b = regs[i], regs[j]
        v = {"+": a + b, "-": a - b, "*": a * b, "/": a // b if a % b == 0 else None}[op]
        if v is None or not 1 <= v <= limit or v in vals:
            continue
        d = rng.randrange(R)
        regs[d] = v
        vals.add(v)
        prog.append([op, i, j, d])
    p0 = Puzzle("rnd", starts, (), limit, R)
    v = values_of(p0, prog)
    targets = tuple(rng.sample(v, min(8, len(v))))
    return Puzzle("rnd", starts, targets, limit, R), prog


def test_schedule_roundtrip(n=300):
    rng = random.Random(1)
    for k in range(n):
        R = rng.choice([4, 6, 8, 48])
        p, prog = random_program(rng, length=rng.randint(5, 80), R=R)
        replay(p, prog)
        need = needed_recipes(p, recipes_of(p, prog))
        out = reschedule(p, prog, tries=16, seed=k)
        if out is not None:
            assert replay(p, out) == len(need) <= len(prog)
        else:
            assert R < 48, "48 registers should always fit these small DAGs"


if __name__ == "__main__":
    test_referee()
    test_schedule_roundtrip()
    print("all tests passed")

# Santa 2026 — The Elf Calculator

* `santa/core.py` — exact referee, CSV I/O, value-DAG view of programs
* `santa/schedule.py` — value DAG → program that fits in 48 registers
* `tools/frontier.py` — `score`, `merge` (best valid per puzzle over many banks), `gaps` (puzzles where a shorter program provably exists)
* `tests/test_core.py` — `python3 -m tests.test_core`
* `PLAN.md` — strategy

Inputs go in `data/` (see `data/README.md`; not committed).
* `docs/BOUNDS.md` — lower bounds and headroom per puzzle (`bounds/`, table in `data/bounds.csv`)

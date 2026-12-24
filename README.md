# Santa 2026 — The Elf Calculator

* **`docs/COMPETITION.md` — task, rules, formats, examples, dates (start here)**
* `santa/core.py` — exact referee, CSV I/O, value-DAG view of programs
* `santa/schedule.py` — value DAG → program that fits in 48 registers
* `tools/frontier.py` — `score`, `merge` (best valid per puzzle over many banks), `gaps` (puzzles where a shorter program provably exists)
* `tests/test_core.py` — `python3 -m tests.test_core`
* `PLAN.md` — strategy
* `docs/CONTRARIAN.md` — critic: the gap to the leaders is a method gap, not compute (leaderboard evidence, proposal)

Inputs go in `data/` (see `data/README.md`; not committed).

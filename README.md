# Santa 2026 — The Elf Calculator

* **`docs/COMPETITION.md` — task, rules, formats, examples, dates (start here)**
* `santa/core.py` — exact referee, CSV I/O, value-DAG view of programs
* `santa/schedule.py` — value DAG → program that fits in 48 registers
* `tools/frontier.py` — `score`, `merge` (best valid per puzzle over many banks), `gaps` (puzzles where a shorter program provably exists)
* `tests/test_core.py` — `python3 -m tests.test_core`
* `tools/gene_pool.py` — collect every distinct public program from all dataset versions; finds unmerged public gains
* `PLAN.md` — research log and strategy
* **`docs/ideas_280/README.md` — 280 ideas tested by another competitor, compared with ours: check here before building something new** (`python3 -m tools.idea ID` reads one)
* `PLAN.md` — strategy
* `docs/RELATED_PROBLEMS.md` — known problems with the same shape, and transformations worth trying

Inputs go in `data/` (see `data/README.md`; not committed).
* `docs/BOUNDS.md` — lower bounds and headroom per puzzle (`bounds/`, table in `data/bounds.csv`)

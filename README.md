# Santa 2026 — The Elf Calculator

Research code, tools, experiments, and findings for the Kaggle competition
[Santa 2026 — The Elf Calculator](https://www.kaggle.com/competitions/santa-2026).

The goal is to write the shortest possible arithmetic programs for 1,000
independent puzzles. A valid program must produce every target value in a
48-register calculator, and the score is the total number of instructions.
Lower is better.

This repository contains an exact referee, a value-DAG representation, a
48-register scheduler, frontier/gap tooling, a C++ search engine, and a set of
experiments. It is a research repository rather than a turnkey leaderboard
solution. See [`PLAN.md`](PLAN.md) for the research log, current status, and
what did and did not work.

---

## Free use and attribution

**You are free to use this repository and its original findings** for the Kaggle
competition and for any other purpose.

**The one condition:** if you use any of my methods, code, results, or findings
in a Kaggle notebook, write-up, paper, blog post, presentation, or other public
release, I would greatly appreciate if you would reference this repository and identify the method(s) you used.
This applies whether you copy the code directly, adapt it, or reimplement the
idea from the description.
This could include:

1. the repository URL: <https://github.com/PGKM16/2026santakaggle>;
2. the commit or snapshot you used; and
3. the specific method(s), file(s), or experiment(s) you relied on.

Suggested citation:

```bibtex
@misc{pgkm16_2026santakaggle,
  author       = {PGKM16},
  title        = {2026santakaggle: Research code and findings for Santa 2026 --- The Elf Calculator},
  year         = {2026},
  howpublished = {\url{https://github.com/PGKM16/2026santakaggle}},
  note         = {Commit: \texttt{<commit-hash>}}
}

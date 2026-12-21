# Santa 2026 — plan

Deadline 28 Jan 2027. No fixed milestones: build, measure, keep what wins.

## Where the competition stands (21 Dec)

| | total |
|---|---:|
| LB #1 (wata) | **119,366** |
| LB #2 / #3 / #4 | 119,482 / 120,300 / 120,498 |
| best published lengths (liuzewen123, no programs) | 124,053 |
| **our bank** = merge of all public programs (`data/best.csv`) | **124,156** |

The public frontier is a local optimum ~4,800 instructions (3.9%) above #1. Public teams polish it at ~1 instr/hour;
that cannot close the gap. We need a **different basin**, not more polishing.

## What the puzzles look like (`data/puzzles.csv`)

* 1,000 puzzles, all 48 registers. **850 "big" puzzles** (28–32 targets of ~1e14–1e17, 1–6 small starts ~1e2) hold
  **119,612 of 124,156** instructions. The gap to #1 ≈ 5.6 instructions per big puzzle.
* In big puzzles: **61% of instructions are shared scaffold** (feed ≥ 2 targets), 39% private chains (1–7 per target,
  mostly 1–3). Targets are made by + (43%), − (39%), × (18%). Packing: 8.3 target-bits / instruction; a counting bound
  (≈ log2(4·48²) per instruction) is ≈ 13, so there is room in principle.

## Experiments log

| # | date | question | result |
|---|---|---|---|
| 1 | 21 Dec | `experiments/private_mitm.py`: can a target's private chain be rebuilt with ≤2 new values from the rest of the program (bidirectional MITM)? | **No, never** (20 puzzles, 309 chains). Locally optimal per target → the gain is in the scaffold. |
| 2 | 21 Dec | `experiments/sched_check.py`: can our scheduler re-fit public value DAGs into 48 registers from scratch? | greedy + order annealing 890→921/1000; lazy DFS orders peak at 54–59 regs (originals build scaffold *early*). With the original order as hint: 1000/1000. **Open:** a from-scratch scheduler for ACO tours. |
| 3 | 21 Dec | `experiments/recomplete_check.py`: keep scaffold, drop private chains, re-complete with C++ MITM depth ≤3, hinted schedule | 40/40 feasible and referee-valid, all equal length (confirms exp. 1 at depth 3, in C++). Core works end to end. |

## Strategy

The user's ingredients, each placed where it can move a converged frontier:

1. **Bidirectional MITM = the completion oracle.** Given a scaffold (shared value set), the cost of each target is the
   fewest new values linking it to the scaffold: forward pair results of the scaffold meet backward inverses of the target in
   a hash set. Depth ≤ 2 is milliseconds in Python (exp. 1); depth 3–4 in C++, exhaustive depth 4 on the T4.
2. **Number theory = the candidate generator for scaffold values.** Divisors / near-divisors of targets, gcds of target
   differences, `T = A·B ± r` with small r, shared multipliers that put many targets within one step of a product,
   powers / ladders of the starts. Plus every value of every public lineage of that puzzle.
3. **ACO = global scaffold search.** Ants build a scaffold from the candidate pool (pheromone on candidate values,
   heuristic = how many targets it brings within depth 1–2), the MITM oracle completes all targets, the 48-register
   scheduler validates, length = tour cost. Pheromone learns which scaffold values pay across many tours of the same
   puzzle. This is a population search over basins — exactly what polishing engines lack.
4. **Polish** the ACO winners with local moves (our engine; public `triwalk` as reference) and merge.

## C++ core (`src/elf.cpp`, `make`)

Value set + incremental pair table, bidirectional completion (≤3 new values per target), greedy completion with
randomised tie-breaks, scheduler (greedy / lazy sink-order anneal / hint-seeded order + anneal), same I/O as triwalk.
Modes: `resched`, `recomplete`. Driver: `tools/run_engine.py`.

## Repo as collection hub

* `data/best.csv` — our best bank (always referee-valid, written only by `write_submission`).
* `data/gaps.csv` — puzzles with a published shorter length (proven headroom; 171 puzzles / 276 instr. on 21 Dec).
* `experiments/` — one script per question, result recorded in the log above.
* Not committed: competition data and third-party downloads under `data/raw/` (re-download via the Kaggle API).

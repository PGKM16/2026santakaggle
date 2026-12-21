# Santa 2026 — plan

## Where the competition stands (21 Dec)

* Public frontier: **124,157** (all top public notebooks merge each other; zero dead ops, zero recomputation).
* Published *lengths only* (no programs): liuzewen123 **124,053**, pawekonrad 124,305, yashashmathur01 124,319.
  Wherever such a length is below ours, a shorter program **provably exists** → ~100 instructions of known headroom.
* Strongest public team (goodpjw2008) saves ~1 instruction / hour on 20 cores + own GPU. Gains are single instructions.
* Large programs (200+) are register-bound: 88% need all 48 registers at some step.

## Model

A program of n instructions = a set of n values. Inside the set every `a+b=c` / `a*b=c` is a *triple*;
a set is a valid program iff the starts generate it through its triples **and** some order fits in 48 registers.
Search operates on value sets; `santa/schedule.py` turns a set back into a program.

## Phases

0. **Baseline** — get `puzzles.csv`, the 124,157 programs and the length datasets; `tools/frontier.py merge` + `gaps`.
1. **Reuse the public engine** — compile `triwalk.cpp` (goodpjw2008, 25 Nov build: swap / rebuild / anneal on value sets),
   run it on the gap puzzles first. Kaggle CPU sessions (4 cores, no quota) for this; GPU hours are reserved for phase 2.
2. **Our moves**, plugged into the value-set walk:
   * **Bidirectional rebuild (MITM)** — remove value X and its private cone; forward layer F = pair results of the remaining
     set (depth 1–2), backward layer = `X ∘⁻¹ u` for u in the set; intersect via hash. Exhaustive over pairs → T4 GPU.
   * **Number theory** — divisors of X, near-miss factorizations `X = A·B ± r`, gcd structure across targets (one multiplier
     serving several targets), Horner chains `X = ((s∘c)∘b)∘a`. These generate the candidate helper values for the MITM.
   * **ACO as the move selector** — a whole-program ACO constructor will not beat converged programs, so ants choose
     *which* value to destroy and *which* helper values to try, with pheromone on helpers that took part in improving or
     equal-length moves across restarts on the same puzzle. Kept only if it beats uniform selection at equal budget.
3. **Register-aware search** for 200+ programs — score candidate sets by schedulability, not just size.

## Compute budget

* 25 h T4: the GPU MITM / deep-rebuild move, targeted at gap puzzles (proven headroom) first.
* Kaggle CPU sessions: triwalk-style annealing, continuously.
* Every result is replayed by `santa/core.py:replay` and merged with `tools/frontier.py merge` before it counts.

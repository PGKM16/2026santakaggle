# Fresh optimizer design (claude/fresh-optimizer)

Written before reading PLAN.md, other docs, src/, experiments/ or other branches.

## What short programs look like (from data/best.csv, 850 big puzzles)

* A program is a value DAG; dead values are rare. ~8 instructions/target at 1e18, ~3/target at 1e9.
* Ops: + 35 %, - 32 %, * 32 %, / 2.5 %. Targets are mostly made by + or - (82 %): `T = X ± r`.
* Typical target: `T = A*B - r` with A ~1e6 a pool value, B ~4e11, r ~1e6 a small correction;
  B itself is Horner-like `B = a*(b + c*d)`. So targets are mixed-radix expansions whose bases and
  digits are values already in the pool (other targets' intermediates). Fan-out of intermediates
  is high (up to 15 readers); the exclusive cone of a target is usually 1-5 instructions.
* Early instructions build constants (1, 2, 4, 32, 1024, 2^20) used as bases everywhere.
* 256 of 850 best programs hit the 48-register peak: register pressure is real but usually fits.

## Designs considered

1. **Ruin & recreate over a shared pool with a search-based target builder (chosen).**
2. Node-level SA on the DAG (change an operand of one node, propagate values, repair lost targets).
   Rejected: one operand change destroys every target downstream; repair is the same builder anyway.
3. Global shared basis / lattice: choose bases B1..Bk, write all targets in mixed radix with shared
   digits, or LLL to find small integer relations among targets. Rejected as the main engine (rigid,
   ignores free reuse of arbitrary intermediates), kept as idea for seeding constants.

## Chosen design

**State**: the DAG = set of live nodes `v = a op b` (each value once), starts, targets. Cost = #nodes.
A node is live iff some target needs it. Register mapping is done only when a new best is found.

**Target builder** `build(T | pool P)`: cheapest set of new nodes that produces T, using everything in P.
* `D1` = hash of all `a op b`, a,b in P (~4N^2/2 values, rebuilt per build; ~1 ms at N=250).
* Exact levels: 0 (T in P), 1 (T = a op b, O(N) hash checks), 2 (T = d op c, d in D1, O(N)),
  3 (T = d1 ± d2, d1*d2 via factoring T with Pollard rho and divisor lookups; chains O(N^2)).
* Approximate splits, searched as a beam/DFS with an upper bound (best found so far):
  Horner `T = A*q ± r` with A in P∪D1 (cost 0/1), r = T mod A or A - (T mod A) required cheap
  (in P∪D1), q recursed; and `T = y ± r` with y in P (and D1) nearest to T, r recursed;
  and `T - r` (r in P) factored, divisors A cheap, cofactor recursed.
  Candidates ranked by cost so far + estimate(log q); top K recursed.

**Search (LNS)**: initial solution = build targets one by one (several orders, keep best).
Move = ruin k targets (random or "related" = sharing nodes, k = 1..4), drop the nodes no longer needed,
re-insert them in random order with the builder. Accept with SA on node count (late acceptance as
fallback). The builder sees the whole current pool, so other targets' intermediates are reused.
Extra move: insert a random cheap "base" value (product/power of pool values), rebuild some targets.

**48 registers**: list scheduling (as santa/schedule.py, in C++) on each new best; if it does not fit,
try random restarts, else keep the best that fits (penalty move). Most DAGs fit.

**Speed**: C++17, 64-bit values with __int128 for overflow checks, open-addressing hash, one process
per puzzle, 4 in parallel. Target: >= 20 moves/s on a 30-target 1e18 puzzle.

**Why it should work**: the data show targets are cheap only *relative to the pool*; ruin & recreate
directly optimises the marginal cost of each target given all others, and the exact levels 0-3 find
the 1-3 instruction completions that make up most exclusive cones. The weak part is the builder's
approximate splits for the first targets (empty pool); LNS is expected to fix those over time.

## Results (24 Dec, written after the measurements; honest, mostly negative)

Engine: `fresh/fo.cpp` (C++17, one thread). Tools: `fresh/mkin.py` (puzzle text files), `fresh/dumpstart.py` (start
programs -> DAG), `fresh/bench.py` (P29 bench from the fleongg starts, referee-checked), `fresh/check.py`.
What was added to the design after measuring: order-based 48-register model with SA over the order; moves that
re-route a node through an existing or new one-step value (several nodes at once), add-a-value-then-delete, and
delete/replace a helper with re-derivation of its users. Plus a "ban a shared value, rebuild all targets below it" ruin.

**P29 bench, same fleongg starts (+13.19 % over ref), 600 s, 1 thread, seed 1:** 24/24 valid 48-register programs,
**+11.49 % over ref** vs plain gcg +5.23 % (program). Paired on the 20 puzzles where gcg has a program:
**fresh is 7.04 pp worse (se 0.89)**; independent 4.4 (n=3), mixed 7.7 (n=13), structured 6.8 (n=4).
gcg has no 48-register program on 0381 0207 0129 0982; fresh keeps the start length there (202, 223, 272, 287).
Pass mark (2 pp better than gcg) missed by about 9 pp.

**Construction alone (no search), 41 big puzzles outside the bench incl. scored_0174:** +32.1 % over bank (median
+29.1 %), ~0.3-1.5 s per puzzle; 30 s of search after it: +24.7 % (5 of 41 without a 48-register program).
scored_0174: construction 165, 155 after 30 s (bank 115; E3 got 159 in 35 s).

**Builder coverage** (remove one target from a bank program, rebuild it from the rest): scored_0067, 26 targets with a
private cone: same length 19, worse 7 (cones of 4-7 rebuilt with +1..+3), better 0; 20 ms per target.

**Why it fails (measured):**
* The search is flat. From the starts, 600 s changes 0-5 instructions on most puzzles (thousands of moves accepted,
  nearly all of equal cost). Rebuilding 1-3 targets against the same pool almost always reproduces the same cost.
* Bank programs share almost no helpers with the start programs (0-29 shared non-target values of ~100-180), so
  improvement needs global restructuring, i.e. long hot walks with very many cheap moves; ruin & recreate at
  20-1000 moves/s cannot do that, and more speed would not help a move whose outcome is "same cost" 99 % of the time.
* Register pressure: my constructions need 50-60 registers; order search alone reaches 49-52 from a shuffled bank
  DAG that fits 48 in its original order.

Stopped early (before 6 h) because the gap is 7 pp with se 0.9 and no run showed descent beyond a few instructions.

## Long-run check, independent puzzles, seed 55 (2026-12-25)

Engine and bank from claude/beautiful-tesla-g27rjs (4f30d12), bin/gcpop from
tools/build_drift.py, `popscreen.py jobs` with 4 processes, 6000 s each, q8 config,
shr=0.03. 02:52-04:32 UTC, 4 x 6000 s = 6.7 core hours.

| puzzle | bank | shortest set | 48-reg program | win |
|---|---|---|---|---|
| 0112 | 200 | 200 (201 values incl. the 1) | no | 0 |
| 0856 | 202 | 216 | no | 0 |
| 0115 | 195 | 200 | yes, 200 | 0 |
| 0702 | 197 | 207 | no | 0 |

Wins: 0 instructions. By the reading fixed beforehand (0-1) this means one more try
with longer runs on Kaggle, no more local runs.

## Long-run check, mixed share F, seed 60 (2026-12-25)

Same engine and call as above, bank = data/best.csv of claude/adoring-maxwell-q6u3r8
(123,644). 04:33-06:18 UTC, 4 x 6000 s = 6.7 core hours.

| puzzle | bank | shortest set | 48-reg program | win |
|---|---|---|---|---|
| 0119 | 192 | 196 | yes, 196 | 0 |
| 0820 | 192 | 191 | no | 0 |
| 0527 | 192 | 194 | yes, 194 | 0 |
| 0235 | 183 | 185 | yes, 186 | 0 |

Wins: 0. 0820 found a value set one shorter than the bank (191) but no
48-register schedule for it.

## 0820 191-value set: 48-register repair (2026-12-25)

tools/repair_sets.py (beautiful-tesla) with bin/gcpop --finish 1, start = bank of
claude/nifty-feynman-8p5dgv (123,623; 0820 = 192). Round 1: seeds 1-4 x 1200 s;
round 2: seeds 11-14 x 3000 s. All 8 runs: "REP tried 1 -> 0", no 48-register
program for the set. 4.7 core hours. data/best.csv not changed. Stopped.

## 0411: what do short solutions have in common? (2026-12-25)

12 runs of gcg population cooling (q8, shr=0.03, popscreen.py jobs, 4 parallel), seeds
74-85, 2000 s each, 6.7 core h, start = bank of nifty-feynman (0411 = 162). popscreen
reads the bank at each job start, so seeds 82-85 may have started from 161/160.
Final programs: 74 162, 75 162, 76 164, 77 162, 78 **160**, 79 165, 80 163, 81 161,
82 163, 83 163, 84 166, 85 164. **Win: 0411 162 -> 160 (seed 78)**, in data/best.csv
(= nifty-feynman bank + this, 123,621, all 1000 programs replayed).

Compared with the bank 162, public 163 and old 164 (commit c4a0699) programs: 15 points
(the 166 of G25 was not at hand). Seven features fixed before looking (fresh/feat0411.py),
Spearman with length, permutation p, threshold 0.007:

| feature | rho | p |
|---|---|---|
| mean uses of the 5 most used helpers | +0.19 | 0.49 |
| share of helpers used once | +0.28 | 0.30 |
| mean target depth | +0.03 | 0.90 |
| share of * and / | -0.21 | 0.46 |
| median log10 helper size | +0.21 | 0.46 |
| targets made from another target | -0.33 | 0.22 |
| helpers shared with the other programs | -0.47 | 0.08 |

None goes with length. The two features that look different at all (helper size about
10^6 against 10^9, sharing 33-46 against 11) only split the bank's family from the
public/old family; all 12 runs stayed in the bank's family (33-46 shared helpers), so
within it length depends on none of these. Nothing about the early cooling could be
read: only final programs exist. No search change proposed; question closed.
Data: fresh/p0411_progs.json, fresh/r0411_popjobs.jsonl, fresh/feat0411_result.txt.

## Closing note

This session ends here (older model phased out). Outcomes: optimizer A (ruin and
recreate) 7 pp behind gcg, closed; long runs on independents and mixed share F: 0 wins;
0820 191 set: no 48-register fit in 8 repairs; 0411 study: one win (162 -> 160), no
structural feature predicts length.

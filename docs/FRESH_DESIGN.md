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

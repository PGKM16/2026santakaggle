# Fresh design: "triad" — local search on value sets

Written without reading PLAN.md, docs/, src/ or other branches. Sources: Kaggle's rules and
data pages, puzzles.csv, and the programs in data/best.csv (adoring-maxwell) as data.

## What short programs look like (measured)
- Puzzles with 20+ targets: ~140 instructions, ~3.7 helper values per target. 40% of helpers are
  used once, 28% twice. 78% of targets are never used again.
- 60-puzzle sample: length / rough counting bound for *random* targets has median 0.97 (0.59-1.05).
  Unstructured puzzles are close to what counting allows, so gains must come from testing more
  completions per second. The low ratios show real shared structure in the other puzzles.
- All one-step results of a value set: ~30,000 numbers; ~750 of them outside the set are reachable
  in two or more ways. Only ~1.35 derivations exist per value (median 1.06).
- Replayed in the stored order, live values peak at 48 in at least a quarter of the sample.

## Designs considered
A. **Value-set local search** (chosen). State = a set of numbers, derivations implicit.
B. **Beam search**, adding one number at a time, scored by targets nearly reached. Weak: a number
   is only useful once a chain closes, so partial states have almost no gradient.
C. **Column pool + exact cover/MILP** over helper numbers. Weak: needs a pool that already holds
   the right helpers, and finding those is the hard part.
D. **Fixed length, minimise missing targets** (infeasible-space annealing). Same moves as A, but
   feasibility is all-or-nothing per target; kept as a variation of A's acceptance rule.

## A in detail
**State.** A set S containing starts and targets. `a+b=c` and `a*b=c` are *triads*: any two members
give the third, which covers all four operators. S is valid if every member can be reached from
the starts through triads inside S. Cost = |S| - starts. Order and operand choice are not stored,
so one state stands for many programs.

**Tables.** (1) A counted hash of every one-step result of S (32-bit tags, 16 per cache line).
Adding or removing v touches ~4|S| entries. (2) A small hash of S. (3) The triads inside S.
Validity = closure over the triad list, a few hundred triads.

**Move.** Remove r connected helpers (r = 1-4) and compute the closure. Members no longer reachable
are "dangling". Reconnect them with at most r new numbers:
- *close*: h in G(d,S) that is also in the one-step table (d dangling, G = one-step partners);
- *merge*: h in G(d1,S) and G(d2,S) turns two danglings into one, which invents shared helpers;
- *two-step*: h in G(d,S), h' in G(h,S) that is in the table; ~250k probes, sampled if too dear.
Then drop any helper that has become redundant. r-1 numbers is an improvement, r a sideways step.

**Acceptance.** Always take equal or shorter, choosing at random among equal repairs; allow +1 or
+2 above the best at a tuned rate. Sideways drift supplies fresh coincidences.

**48 registers.** Ignored in the inner loop. On a new best, a list scheduler chooses derivations
and order, preferring instructions that free registers, with random retries. A set that does not
fit is not recorded, and after too long without a fit the search returns to the last that did.

**Speed (estimates, to be measured).** Update ~2-5 us, closure ~2 us, close/merge ~2 us, full
two-step ~0.3 ms. Expect 10^4-10^5 small moves/s per core.

**Why it should work.** The table tests one new number against ~30,000 results at once, giving
billions of three-step expressions per millisecond. Implicit derivations make rewiring free, and
merges create sharing directly.

**Risks.** Register pressure may bind on long puzzles; small swaps may stay in one basin, so large
r or restarts may matter; structured puzzles may need moves that recognise common factors.

## Results log

Benchmark: P29 (24 puzzles, 600 s per run, 1 core, start 1, seed 1). The gcg rows are the stored
ones, measured on another machine; machine speed has not been controlled. Lower is better.

| version | excess over best | vs gcg, all 24 | vs gcg, 20 pairs both placed | no 48-register program |
|---|---|---|---|---|
| gcg | +5.75 % | | | 4 |
| triad v1 | +9.87 % | +4.12 pp (se 0.81) | +5.01 pp (se 0.84) | 2 |
| triad v2 (hidden bases) | +7.02 % | +1.27 pp (se 0.45) | +1.31 pp (se 0.51) | 3 |

"All 24" counts a run without a valid program as the start length. The target (2 pp *better* than gcg)
is not met by either version. Every program produced passes the project's replay check.

Correction: an earlier version of this table compared "final set" sizes. That column is not
like-for-like (gcg reports its last state, triad its best state) and says nothing about whether the
register limit causes the gap. It has been removed.

**What moved the score.** v1 lost almost only on mixed puzzles. Their targets are often k*x +- r for a
few hidden numbers x. A scan of all x < 2^21, scored by how close targets are to multiples of x, ranks
many helpers that gcg finds repeatedly near the top of their octave. Proposing these as spares gave
most of the gain from v1 to v2. Hub scoring was also mostly circular (promised savings that needed the
rebuilt target itself); fixing that raised its hit rate from about 2 % to 13 %.

**What did not help measurably** (8 puzzles, 28-60 s, se about 0.5-1 pp, so small effects would be
missed): move-share changes, ejection chains, a covering move, union of solutions, quench schedules,
Euclid-style rebuilds, ranking bases by pairs. Pulling values into common size bands hurt by 2-2.5 pp.

**Limits on these claims.**
- The hidden-base idea was found, and its detector checked, by comparing gcg's and my programs on the
  *benchmark* puzzles. Settings were tuned on other puzzles only, but v2's benchmark result is not a
  clean held-out test. Fresh puzzles are needed for that.
- One seed per version so far.

**Independence.** No engine source was read. Two exposures: printing P29 for its command also showed
one survey line describing gcg (balanced spares, near-miss rebuilds), and I later adopted control by the
mean number of spares; and from the first comparison on I analysed gcg's *output programs* as data.

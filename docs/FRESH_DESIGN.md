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

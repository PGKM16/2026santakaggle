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

## Final result (25 Dec, 05:10 UTC): target not met

**triad is about 2 points worse than gcg at equal CPU time; the target was 2 points better.** Best estimate +2.21 pp (se 0.72; 11 unseen
mixed puzzles, 2 seeds, 600 s, same machine); on the P29 bench +1.27 pp (se 0.45; one seed, gcg rows from another machine). v1 was +4.12 pp on that bench.
It also found nothing below the best known programs in any run (12 puzzles x 1500 s started from them).

* Worth keeping: the detector for hidden bases (`fresh/bases.py`), the only change that clearly helped (v1 to v2).
* v3 (pair ranking, start program as fallback) has no measured gain over v2 and was not benchmarked against gcg.
* Extra time buys about 1 pp per doubling (dev16, 200 to 400 s), so tuning or small speed-ups cannot close a gap of 4 pp to the target.
  On the largest puzzles 200 s hardly improves on the start program at all.
* Why gcg is better is not known. Two guesses were tested and are wrong: insertions per second, and too little deep repair.
* Raw lengths: `fresh/results.csv`.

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

### Held-out comparison (25 Dec): v2 is 2.2 points behind gcg

11 mixed puzzles drawn at random (`mkheld.py`) that were used neither for development nor in the bench; 600 s, seeds 1 and 2,
both programs on the *same* machine, same start. Percent over the bank of 24 Dec (123,695):

| | gcg | v2 | difference |
|---|---|---|---|
| 22 runs | +6.06 % | +8.27 % | **+2.21 pp worse** (se 0.72 over puzzles; seed 1 +2.27, seed 2 +2.15) |

v2 shorter / equal / longer: 4 / 2 / 16. gcg found no program shorter than the start on 0917 (both seeds; counted at the start length);
on the 20 pairs where both placed the gap is 2.27. Worst: 0573 (184 and 179 against 171 and 170), 0475 and 0491.
All programs of v2 replay correctly. This is the more reliable number: the bench gap (+1.27, se 0.45) used gcg
results stored from another machine and one seed. The two estimates differ by about one combined standard error.

### Tests without a measurable gain (dev16, 200 s unless noted)

* Schedule shapes: mid 0.0 ± .52, warm end −0.28 ± .45, cheap +0.82 ± .73.
* Reheating the result of a first run, 400 s in total against one fresh 400 s run: −0.36 ± .55, +0.33 ± .58, +0.01 ± .54 (mu .5, 1.5, 4).
* Choosing pairs of hidden bases: −0.11 ± .55.
* Larger presence filters (bitmap 2^21-2^23 bits, multi filter 2^18-2^19): speed 0.93-1.00 of the default over 4 puzzles x 2 seeds of 40 s. Default kept.

### Started from the best known programs (25 Dec): nothing found

v3, 1500 s each, one seed, mild temperature (mu0 .5), on 0795 0670 0054 0587 0573 0012 0915 0764 0843 0530 0229 0621: all 12 came back at
exactly the bank length (0 shorter). (A first launch crashed at once because of swapped arguments in my command; it gave no data.)

### Many cheap moves instead of deep rebuilds (25 Dec): clearly worse

Motive: on 0573 gcg inserts ~42,000 numbers/s, triad ~10,000. Test on dev16, 200 s, seed 1, against the v3 settings (+6.36 %):
few rebuilds and hub moves, many swaps and spares +3.97 ± 1.04; the same with mu0 40 +3.54 ± 1.05; with many useful spares
+3.41 ± .94; almost only spares +4.37 ± .95. So insertions per second do not explain the gap to gcg; the deep rebuilds do the work here.

### More deep repair (25 Dec): worse or no gain

dev16, 200 s, seed 2, v3 settings +7.16 %: rebuild share .15 to .4 +3.01 ± .92; the same with three times as many searches on
chains of 3 and more +3.48 ± .97; hub share .3 to .55 +0.67 ± .57. With the cheap-move test this shows the present mix is near a local optimum;
moving the shares further, in either direction, does not help.

### gcg population runs for the coordination session (25 Dec): 1 instruction

This is gcg, not triad. Seed 93, cooler start (shi 10), 6000 s on one core each, 6.7 core hours in all.

| puzzle | best before | this run |
|---|---|---|
| 0375 | 180 | **179** |
| 0106 | 201 | 203 |
| 0725 | 190 | 190 |
| 0751 | 186 | 186 |

The 179 was replayed with an independent checker; the program is in `fresh/gcg_wins.csv`. One seed per puzzle; the verdict on the
cooler start needs the four runs with seed 92 on another machine.

Second batch, seed 136, shi 10, 2000 s, 12 mixed puzzles of 150-179 (6.7 core hours): **4 instructions**.
0621 154 -> 153, 0935 150 -> 149, 0047 155 -> 154, 0964 179 -> 178. Level: 0518, 0117. Longer (set size against the best): 0673 +3, 0662 +7,
0475 +2, 0979 +2, 0441 +2, 0706 +2. By the rule fixed beforehand (4 or more) these puzzles get a second seed.
The batch ran in two parts (4 and 8 puzzles) because I first gave the script a wrong job count; the settings were the same.
All programs in `data/best.csv` were replayed with a second checker (total 123,575). `fresh/gcg_ends.csv` has the shortest valid end
program of all 16 runs; `set` can be smaller than `length` where the smaller set did not fit in 48 registers, and 0106 (seed 93) has no valid end program.

Third batch, seed 144, the same 12 puzzles and settings, from the merged bank of 123,566 (6.7 core hours): **1 instruction**, 0935 149 -> 148.
Level: 0621, 0047. The other nine ended 1 to 6 longer. By the rule fixed beforehand (0-1) these 12 puzzles rest. Both seeds together: 5 instructions in 24 runs,
13.3 core hours. Bank 123,565, all programs replayed with the second checker; end programs added to `fresh/gcg_ends.csv`.

### gcg, very cool start (shi 5), 6000 s, mixed puzzles of 160-179 (25 Dec)

First half, seed 166, from the bank of 123,555 (6.7 core hours): **5 instructions**. 0117 170 -> 166, 0849 173 -> 172; 0518 ended at 171 (170), 0475 at 174 (172).
Bank 123,550, replayed with the second checker. Rule fixed beforehand for both halves together: 4 or more = use such runs in this range.

Second half, seed 167 (6.7 core hours): **1 instruction**, 0764 173 -> 172. Level: 0397, 0508. 0030 ended at 176 (173).
Both halves: 6 instructions in 8 runs, 13.3 core hours, so the rule (4 or more) is met; 4 of the 6 come from one puzzle (0117), 3 of 8 runs won.
For comparison, the coordination session reports 5 instructions in 16 runs of the same length at shi 20 in this range (other puzzles, so only a rough comparison).
Bank 123,549, replayed with the second checker.

Fresh puzzles, seed 180, same settings, from the bank of 123,544 (6.7 core hours): **0 instructions**. 0466 ended at 166 (165), 0244 at 172 (168),
0706 at 161 (160), 0571 at 171 (169). So shi 5 at 6000 s now stands at 6 instructions in 12 runs on this machine, 4 of them from 0117.
These four are read together with four runs on another machine (seed 174).

### gcg from longer, very different starts (25 Dec): 3 instructions, all on one puzzle

Seed 188, shi 5, 2000 s, 12 mixed puzzles, each started from a stored program 2 or 3 longer than the best one that shares under 10 % of its helper
values: 0158 0229 0860 0621 0038 0587 0920 0062 0489 0384 0157 0666 (`fresh/s188_starts.json`, chosen by `fresh/pick_starts.py`; 23 puzzles qualified, highest
ratio first). Rule fixed beforehand by the coordination session, against the bank of 123,527: 3 or more instructions = use such starts everywhere,
1-2 = undecided, 0 = only starts within 1 of the best are worth it.

**Result (6.7 core hours): 3 instructions, 1 win in 12 runs:** 0157 139 -> 136 (start 142). Level: 0158, 0062. Set sizes against the best for the others: 0621 +1,
0229 +1, 0920 +1, 0860 +2, 0038 +3, 0587 +3, 0489 +3, 0384 +4, 0666 +4. The rule (3 or more) is just met, but by a single puzzle, so the win rate (1 in 12) is
much weaker evidence than the instruction count. Bank 123,524, replayed with the second checker.

### Second stage (25 Dec): 1 instruction in 10 runs, undecided

Seed 193, shi 5, 2000 s, from the bank of 123,515. Starts are programs unrelated to the present best one: the ends of seed 188 for 0158 0062 (level) and
0229 0621 0920 (+1), and the former best program where the best has moved elsewhere: 0666 0290 0573 (+1), 0157 0673 (+3). Shared helpers 1-15 %
(`fresh/s193_starts.json`). Rule fixed beforehand: 3 or more instructions = going back and forth becomes a standard step, 1-2 = undecided, 0 = not worth it.

**Result (5.6 core hours): 1 instruction, 1 win in 10 runs:** 0062 131 -> 130, from an unrelated program of the same length. Level: 0229 (130, a new program
sharing 3 % with the best) and 0158 (set of 136 only; the shortest program that fits in 48 registers has 142). Set sizes against the best for the others: 0666 0573 0920 +1,
0621 0290 +2, 0157 0673 +5. All five starts from a former best program gave nothing. By the rule: undecided. Bank 123,514, replayed with the second checker.

### gcg with a warmer end (25 Dec): 3 instructions on one puzzle, but no better on average

Seed 202, shi 5, **slo 0.2 instead of 0.08**, 2000 s, on 0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670, from the bank of 123,511. Compared with
seed 140 (slo 0.08, mean of end minus start +0.5). Start programs unchanged since then for 0508 0663 0466 0397 0012 0030 0670. Rule fixed beforehand:
3 or more instructions, or a mean of end minus start of 0.0 or less = second batch; otherwise slo stays at 0.08.

**Result (6.7 core hours): 3 instructions, 1 win in 12 runs:** 0849 172 -> 169. End minus start (set sizes), slo 0.2 against seed 140 at 0.08:

| | 0849 | 0508 | 0764 | 0573 | 0663 | 0466 | 0397 | 0915 | 0012 | 0795 | 0030 | 0670 | mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| slo 0.2 | -3 | +1 | 0 | +1 | 0 | 0 | +3 | 0 | 0 | 0 | +4 | +3 | +0.75 |
| slo 0.08 | +1 | 0 | 0 | 0 | +3 | 0 | +1 | -1 | 0 | 0 | +1 | +1 | +0.50 |

Paired difference +0.25 (se 0.58). The seven puzzles with the same start program: +1.57 against +0.86. Shortest program that fits in 48 registers, minus
start: +2.25 against +1.42. The instruction mark is met by one puzzle; the averages do not favour the warmer end.
Not stopped too early as far as visible: mean length of the 8 copies above the start 2.17, 2.24, 2.11, 1.83, 1.85 over the last five steps (s .34 to .20),
final spread 2.1 (2.6 in seed 193 at slo 0.08, other puzzles). Bank 123,508, replayed with the second checker.

### Warmer end, paired test (26 Dec): no difference, slo stays at 0.08

Seed 211, shi 5, 2000 s, slo 0.2 and slo 0.08 side by side from the same start and seed on 0605 0140 0291 0148 0349 0172, bank 123,495. Rule fixed beforehand:
0.2 replaces 0.08 only if its mean is at least 0.5 shorter and it wins no fewer instructions; otherwise 0.08 stays and the question is closed.

**Result (6.7 core hours):** end minus start (set sizes), slo 0.2 / 0.08: 0605 +2/+2, 0140 +2/+1, 0291 **-2**/+1, 0148 +5/+3, 0349 +2/+4, 0172 +5/+4.
Means +2.33 / +2.50, paired difference -0.17 (se 0.79); shortest fitting programs +3.67 / +3.50. 0.2 won 2 instructions (0291 147 -> 145), 0.08 none, but the
required 0.5 is missed, so slo stays at 0.08 and the question is closed. With the 12 pairs of seeds 202/140 the mean difference over 18 pairs is +0.11.
Bank 123,493, replayed with the second checker.

### First long, very cool runs on four more puzzles (26 Dec): 6 instructions

Seed 216, shi 5, slo 0.08, 6000 s, one run each on 0671 0047 0621 0662, bank 123,489. No stored log on any branch shows an earlier local 6000 s run at shi 5
or below on these. Rule fixed beforehand, pooled with seeds 214 (beautiful-tesla) and 215 (elegant-euler), 12 runs: 6 or more instructions = the remaining
puzzles follow at once; 3-5 = only those of 160 and above; 0-2 = first long runs are used up.

**Result (6.7 core hours): 6 instructions, 3 wins in 4 runs:** 0671 164 -> 162, 0621 153 -> 151, 0047 154 -> 152; 0662 set +1 (shortest fitting program 154,
bank 151). This batch alone reaches the mark of 6, whatever the other two give. Bank 123,483, replayed with the second checker.

### Long, very cool runs on four puzzles of 160 and above (26 Dec): 1 instruction

Seed 218, shi 5, slo 0.08, 6000 s, one run each on 0054 0531 0504 0090, bank 123,478. Follow-up of seeds 214-216 (together 7 instructions in 12 runs, mark of 6
met). Rule fixed beforehand: 2 or more instructions = puzzles of 160 and above that changed since their last long run get a second one; 0-1 = one long run
per puzzle is all.

**Result (6.7 core hours): 1 instruction, 1 win in 4 runs:** 0531 165 -> 164. The others end at set +1 (0054), +1 (0090), +3 (0504). By the rule: no second
long runs. Bank with seed 217 merged: 123,476, replayed with the second checker.

### Long, very cool runs on four shorter puzzles (26 Dec): 1 instruction

Seed 219, shi 5, slo 0.08, 6000 s, one run each on 0291 0140 0673 0900, bank 123,476. No rule was fixed beforehand; recorded only. A first launch at 04:27 UTC
was lost to a container restart around 05:10 (at most 2.9 core hours, no results); the numbers are from the full rerun with the same seed and starts.

**Result (6.7 core hours): 1 instruction, 1 win in 4 runs:** 0673 146 -> 145. Sets of the others: 0291 +0, 0900 +0, 0140 +1; their shortest programs that fit in
48 registers are +3, +3 and +2. Bank 123,475, replayed with the second checker.

### More rebuild time (rb 0.85 against 0.5) on mixed cuts (26 Dec): stopped half way, closed

Four mixed puzzles cut to 10 targets (0861 0934 0782 0201, `experiments/bench_room.py` of gifted-mayer), 150 s, `bin/gcpop`, both arms fresh. Rule fixed
beforehand: 0.4 or more shorter AND confirmed by the repeat on independent cuts, otherwise closed. The repeat on independent cuts failed (reported by the
coordination session), so the test was stopped after 2 of 4 turns: 64 runs, seeds 300-307, 2.7 core hours.

**Result so far (32 pairs):** rb 0.85 is 0.78 shorter (se 0.32): 0201 -1.00, 0861 -0.88, 0782 -1.63, 0934 +0.38. The first half of the rule is met at this
point, the second is not, so by the rule it is closed. The mixed half is unfinished, and other arms have been off by 0.5 with 64 pairs.
All runs: `fresh/bench/rb_mixed_cuts.jsonl`.

### Value 1 removable (fr1) from a neutral start on eight structured puzzles (26 Dec): no use

`bin/gcban` of gifted-mayer, 0220 0942 0127 0435 0193 0803 0737 0761 at full size, 300 s, seeds 1-3, fr1=1 against fr1=0, 48 runs, 4.0 core hours, all valid.
Rule fixed beforehand: bank reached on 3+ more puzzles or 0.7 shorter = it pays; 0.2 or less = no; between = pooled with gifted-mayer's four.
**Result:** mean length +0.08 (se 0.22, 24 pairs); bank reached on 4 of 8 with it, 5 of 8 without. No program below the bank. All runs: `fresh/bench/fr1_structured.jsonl`.

## Changing valley with several solutions (from 26 Dec, `valley/`)

Task: reach the bank length (0732 106, 0767 99) on structured puzzles from the engine's own scratch solutions only (107 and 100); the bank program is never an
input. Marks fixed beforehand by the coordination session: the bank reached on 3+ of 6 puzzles = real; nothing after about 15 attempts or 12 hours = close.
Difference from `union_milp`, `pool_milp` and `crossover`: those selected or cooled what a few programs held. Here many scratch solutions tell which helpers to
freeze and which to forbid, and the engine must supply new helpers.

Facts first (20 scratch solutions of gifted-mayer per puzzle):
* **0767: the smallest derivable subset of all 20 together is proven to be 100** (244 values, 1,638 recipes, CP-SAT, 12 s). Selection alone cannot reach 99.
  0732 0801 0144: no better subset found in 120 s, not proven.
* Diagnosis with the bank (not an input): helpers present in 16+ of 20 solutions are nearly all in the bank (0767 33 of 35, 0732 13 of 16), those present in
  11-15 often not on 0767 (7 of 29). 16 (0767) and 21 (0732) of the bank's helpers occur in no scratch solution.
* The engine reaches 100 on 0767 in 10 s, so short runs are enough there.

| Attempt | What | Result |
|---|---|---|
| 1 | 20 s from a neutral start, 13 seeds: plain / backbone (helpers in 18+ of 20) frozen / also half of the middle ones forbidden / only forbidden | 0732 mean 115.4 / **108.7** / 113.3 / 118.2; 0767 100.5 / 100.1 / 102.2 / 102.8. Freezing makes the run much faster, but nothing reaches the bank |
| 2 | 12 s (0767) and 40 s (0732) runs, backbone frozen, 2, 4 or 8 random middle helpers forbidden | 0767, 180 runs: 80 at 100, none lower; 120 of 244 solutions kept have length 100, all different. 0732, 112 runs (stopped): 3 at 107, none lower |
| – | `poolcool.cpp`: annealing inside the finite set of all pool values, with or without one-step values in 3+ triads | worse than the engine (0767 103-108 with the pool alone, 126+ with extra values), dropped |
| 3 | 0767, 14 s, one of the 63 helpers present in 10+ of 20 forbidden, 2 seeds each | best 100 for 27, 101 for 28, more for 8; none lower. Leaving a common helper out usually costs 0 or 1 |
| 4 | tabu walk: forbid 3 helpers of the current end, 15 at a time, essential ones frozen; 2 walkers, 50 min per puzzle | walks at +1 through solutions that share only about half the helpers of the start (850-880 different values visited on 0767); 750 runs on 0767: 30 at 100, none lower; 300 on 0732: one 107, none lower |
| – | diagnosis with the bank (`oracle.py`, 12 s / 40 s): correct backbone plus N random bank-only helpers frozen | 0767: N = 0 0 of 8 at 99, 1 1 of 8, 3 4 of 8, 6 6 of 8; 0732: N = 0 0 of 6 at 106, 1 0, 3 2 of 6, 6 5 of 6. **A few correct hints open the valley.** No single one of the 16 does it on 0767 (0 of 96) |
| 5 | **random hints:** 10 random values out of the 186-195 that are not in the pool but lie in 3+ triads with starts, targets and helpers of 5+ scratch solutions, frozen together with the backbone; then a short second cooling (shi 4) with nothing frozen | **0767: 99 in 2 of 178 runs of 17 s** (first after 136 s on 2 cores); both share 65-66 of 71 helpers with the bank, at most 45 with any scratch solution. 0732: 0 of 92 runs of 33 s at 106, 12 at 107 |
| 6 | ablation of 5 on 0767, five arms in turns, 17 s per run, 708 runs. Mark fixed beforehand: hints 2+ hits, no other arm any = hints are the reason | hits at 99: **hints 1 of 142**; no hints (backbone, second cooling) 0 of 142; hints in only 1 triad 0 of 141; hints without backbone 0 of 142; plain 0 of 141. **Mark missed by one hit: undecided.** With attempt 5: 3 of 320 with hints. At 100: no hints 139, low-degree hints 133, plain 84, hints 82: hints make the usual run worse and open the valley in about 1 of 100 |

**Correction of the rule (26 Dec, 09:26 UTC):** the coordination session does not want the bank programs looked at, not even for diagnosis. I had already done that for
0732 0767 0801 0144 (facts above, and the lists of missing helpers). No bank value entered a run or a pool, except in a diagnosis run (`oracle.py`) that was stopped in its
first minute and is not used. These four puzzles are no longer blind; a success needs confirmation on puzzles whose bank programs I have not opened.
Settled the same morning: diagnosis against these four bank programs is allowed, their values never enter a search or a pool. Final check on 0193 0803 0761 0041 0077 0171,
bank programs unopened: bank reached on 2+ of 6 where the old engine with the same total time (making the pool included) reaches none = real.

### Do short runs vote for the right helpers on full mixed puzzles? (26 Dec): hardly

`valley/vote.py`, 0605 0291 0671 0621 (development, bank only for measuring), 8 runs from a neutral start of 60 s and 250 s each (0671: one 60 s run without a program).
Held = helpers in at least that many of the 8 runs, right = also in the bank program (111-133 helpers):

| | 60 s: 3+ votes | 60 s: 4+ votes | 250 s: 3+ votes | 250 s: 4+ votes | mean length 60 s / 250 s, bank |
|---|---|---|---|---|---|
| 0291 | 7 of 14 | 5 of 7 | 5 of 14 | 5 of 6 | 166.4 / 157.1, 145 |
| 0605 | 8 of 19 | 5 of 9 | 9 of 14 | 6 of 7 | 165.1 / 154.8, 142 |
| 0621 | 0 of 6 | 0 of 5 | 0 of 6 | 0 of 4 | 174.5 / 167.0, 151 |
| 0671 | 5 of 16 | 4 of 12 | 7 of 18 | 4 of 12 | 202.0 / 188.6, 162 |

Structured puzzles for comparison: 33 of 35 right on 0767 with 16+ of 20. On mixed puzzles the runs agree on 4-12 helpers of more than 110, and only about half of those are right.
Three 60 s runs on 0671 hung for an hour (end-step bug of plan=7, fix from relay-runs, `bin/gcstep`, used from here on).

### Ceiling test: what would correct held helpers be worth on mixed puzzles? (26 Dec): 20 random correct ones are almost everything

`valley/oracle_mixed.py`, diagnosis with the bank on 0605 0291 0671 0621, neutral start, 250 s, seeds 1-3, against the plain 250 s runs of the same seeds. 60 runs planned,
45 ran: **all 12 runs with 30 random bank helpers and the 3 runs of U30 on 0671 did not start** (the neutral start exceeds the engine's 512 values). Distance to the bank, plain -> arm:

| Held | 0605 | 0291 | 0671 | 0621 | share of the gap closed |
|---|---|---|---|---|---|
| V: 3+ of 8 votes (6-18 helpers, blind) | 12.3 -> 10.0 | 10.7 -> 11.7 | 29.0 -> 27.3 | 17.0 -> 15.7 | 6 % |
| R: the right ones of V (0-9) | 12.3 -> 8.3 | 10.7 -> 10.0 | 29.0 -> 26.0 | 17.0 -> 17.0 | 12 % |
| U10: 10 most used bank helpers | 12.3 -> 10.7 | 10.7 -> 11.0 | 29.0 -> 15.7 | 17.0 -> 14.3 | 18 % |
| U30: 30 most used bank helpers | 12.3 -> 0.7 | 10.7 -> 0.0 | did not start | 17.0 -> 0.0 | **98 %** (3 puzzles) |

**Voted backbone on mixed puzzles: closed** (6 %, even without its wrong helpers only 12 %). The 30 most used of 111-119 helpers fix almost the whole solution: the engine finds the other
80-90 in 250 s.

**Second part (24 runs, all started; start = the plain program of the seed plus chains for the held helpers): not the hubs.** Share of the gap closed, 0605 0291 0671 0621:
20 most used 59 -3 68 76 %, mean **50 %**; 20 RANDOM bank helpers 97 100 78 96 %, mean **93 %** (0.3, 0.0, 6.3 and 0.7 above the bank). So my first reading, "a mixed puzzle is a search
for its hubs", is **wrong**: random helpers fix the solution better than the most used ones. Likely reason, not tested: the most used are small general numbers, the others are special to
their targets. The two arms share the same kind of start, U30 had another one. None of the runs was below the bank.

### Rebuilding the bank from a random part of its helpers (26 Dec): 0 wins, closed

`valley/hubs.py`, works on the bank for the score. Hold 10, 20 or 30 random helpers of the bank program, forget the rest, neutral start (`valley/chain2.py`, shorter, stays under 512 values),
250 s, 2 seeds, on 12 mixed puzzles by random draw (bank 140-175, 38 candidates without those used elsewhere): 0154 0194 0244 0257 0349 0438 0475 0571 0673 0712 0861 0979; 72 runs, 5 core hours,
bank 123,465. Marks fixed beforehand (coordination session): 3+ instructions below the bank = go on at the best size and compare with shi=5 at equal time; 1-2 = 72 more at the best size; 0 = closed.

**Result: 0 instructions, 0 wins in 72 runs (5.0 core hours): closed by the mark.** Program minus bank (3 runs without a 48-register program, sets 45 to 65 above the bank):

| Held | runs with program | at the bank length | below | mean | helpers not held that came back |
|---|---|---|---|---|---|
| 10 | 22 | 1 | 0 | +17.3 | 27 % |
| 20 | 23 | 10 | 0 | +10.0 | 66 % |
| 30 | 24 | 14 | 0 | +4.0 | 78 % |

All 25 runs at the bank length got back 80-90 % of the helpers that were not held: they return to the same solution, equally short different ones did not appear. Otherwise the runs end far
above the bank, worst on 0438 0712 0571 0979, where even 30 held helpers do not suffice in 250 s. So the bank programs are stable, and holding a part of them leads back or nowhere.

### Backbone plus random hints on 16 structured puzzles never tuned on (seed 231, 26 Dec, plan written before the first run)

`valley/final231.py`: 45 core minutes per puzzle, one core, one recipe. Phase 1: 20 plain runs of 40 s; backbone = helpers in 18+ of 20. Phase 2 until 2,700 s: backbone + 10 random values
(3+ triads with starts, targets and helpers in 5+ of 20) held for 16 s, then 6 s at shi 4 with nothing held; no result feeds back. No bank value enters; the bank is read at the end only.
Puzzles: 0193 0803 0761 0041 0077 0171 (bank programs unopened) and the ten with the highest ratio, 0138 0752 0652 0879 0188 0723 0543 0236 0039 0199. Marks (coordination session),
instructions below the bank over all 16: 3+ = next 40 structured puzzles; 1-2 = undecided; 0 = the line is closed. Also recorded: puzzles at the bank length, hits per core hour in phase 2 against phase 1.

**Result: 0 instructions below the bank in 16 puzzles (12 core hours): the line is closed by the mark.**

| Puzzle | bank | plain best (20) | hints best (86) | backbone | candidates |
|---|---|---|---|---|---|
| 0193 | 110 | 116 | 118 | 0 | 6 |
| 0803 | 111 | 113 | 113 | 4 | 10+ (log line garbled) |
| 0761 | 87 | 87 (2x) | 87 (3x) | 4 | 12 |
| 0041 | 113 | 114 | 114 | 5 | 148 |
| 0077 | 95 | 96 | 95 (1x) | 3 | 45 |
| 0171 | 107 | 108 | 107 (2x) | 12 | 163 |
| 0138 | 86 | 87 | 88 | 0 | 9 |
| 0752 | 87 | 87 (2x) | 88 | 0 | 2 |
| 0652 | 87 | 87 (1x) | 88 | 2 | 17 |
| 0879 | 94 | 96 | 97 | 0 | 14 |
| 0188 | 87 | 89 | 90 | 0 | 15 |
| 0723 | 86 | 86 (5x) | 86 (21x) | 1 | 107 |
| 0543 | 88 | 89 | 90 | 0 | 9 |
| 0236 | 97 | 101 | 104 | 0 | 19 |
| 0039 | 101 | 104 | 106 | 0 | 21 |
| 0199 | 88 | 89 | 90 | 0 | 11 |

Bank length reached on 4 puzzles by the plain runs, on 4 by the hint runs, on 6 by either. Hits per core hour: phase 2 27 in 8.4 h = 3.2, phase 1 10 in 3.6 h = 2.8, but 21 of the 27 are 0723;
without it 0.8 against 1.5. The hint runs were better than the plain runs only on 0077 and 0171, worse on 10. Hint runs are 22 s against 40 s, so part of the loss on the others is the shorter
run. Most of the puzzles have next to no backbone (0 on nine of 16): the 20 short solutions share little, and the few candidates are noise. The method was built on 0767 and 0732, whose backbone is
large; that does not carry over. Ten of the 16 puzzles stay above the bank with either arm.

### Growth as a source of different starts (seed 233, 26 Dec, plan written before the first run)

Question from the coordination session: good different starts have run out (k24-far: 3 instructions in 20); can the growth method (`grow/` of `claude/relay-runs`) make them? `fresh/grow_far.py`.
Phase 1: growth, 1,600 s, one thread, seed 233, stock settings, on 12 mixed 12-digit puzzles: 0843 0158 0140 0415 0860 0194 0530 0407 0353 0861 0038 0587. Phase 2: from each end with a program at most 6
above the bank: q8 at shi=5, 2,000 s, seed 233. The bank enters neither phase, only that choice and the report. Marks, instructions below the bank: 2+ = many puzzles on Kaggle; 1 = undecided; 0 = closed as a source.

**Phase 1 (21:06 UTC): one growth run already lands below the bank: 0843 130, bank 132, from nothing, 4 % of its helpers shared.** Checked with a second, independent checker. All ends, program length minus bank:
0843 -2, 0194 +1, 0587 +1, 0140 +2, 0407 +2, 0530 +3, 0038 +3, 0158 +5, 0353 +5, 0861 +5, 0860 +6, 0415 +7 (mean +3.2); shared helpers 0-7 %. Eleven go into phase 2, 0415 (+7) does not.
The 130 came from the last growth stage (45 s runs: 130 132 132 132), not from the final 1,600 s-scheme cooling (140 there).

**Phase 2 (22:46 UTC): 0843 130 -> 129, 0194 141 -> 139 (bank 140). Mark met (2+).** Counted against the bank after the phase 1 win was merged, phase 2 gives 1 + 1 = 2; against the bank at the start (132, 140) the
two puzzles together give 4. Without 0843, whose start was already below the bank, phase 2 gives 1 instruction in 10 puzzles: the mark is met only just. Programs in `fresh/grow_ends.csv`.

| Puzzle | bank at start | growth end | after q8 | shared helpers |
|---|---|---|---|---|
| 0843 | 132 | 130 (-2) | **129 (-3)** | 3 % |
| 0194 | 140 | 141 (+1) | **139 (-1)** | 2 % |
| 0587 | 133 | 134 (+1) | 133 (0) | 4 % |
| 0140 | 146 | 148 (+2) | 151 (no gain, 148 stays) | 1 % |
| 0407 | 143 | 145 (+2) | 143 (0) | 0 % |
| 0530 | 142 | 145 (+3) | 143 (+1) | 4 % |
| 0038 | 131 | 134 (+3) | 137 (no gain, 134 stays) | 0 % |
| 0158 | 136 | 141 (+5) | 136 (0) | 0 % |
| 0353 | 133 | 138 (+5) | 135 (+2) | 1 % |
| 0861 | 141 | 146 (+5) | 144 (+3) | 5 % |
| 0860 | 127 | 133 (+6) | 131 (+4) | 7 % |

Mean of the shortest program so far, minus bank: +2.8 before, +1.0 after q8 on these 11; 3 programs equal to the bank share 0-4 % of its helpers (0587 0407 0158), so they are new different starts. The distance
of the start says little: 0158 came from +5 to the bank. Cost 5.3 + 6.1 = 11.4 core hours for 4 instructions.

### Polishing grown ends on independent 12-digit puzzles (seed 248, plan written before the first run)

Does it carry over from the mixed puzzles? `fresh/polish.py`: q8, shi=5, 2,000 s, seed 248, from the coordination session's 16 growth ends (seed 237, `data/grow_ends_237.csv` on its branch), every end at most 6 above
the bank, nearest first. Marks, instructions below the bank: 2+ = all 113 such puzzles get growth and polishing; 1 = undecided; 0 = growth stays a method for mixed puzzles.

**Result (00:30 UTC 27 Dec, 12 of 13 runs, 0678 still running): 6 instructions below the bank, mark met (2+).** 0689 168 -> **164**, 0313 158 -> **156** (the 158 was itself a growth end). Total 123,451 -> 123,445,
all valid by two checkers. Programs: `fresh/polish_248.csv`. End minus bank, before -> after: 0313 0 -> -2, 0689 0 -> -4, 0579 +2 -> 0, 0703 +3 -> +1, 0150 +4 -> +2, 0685 +4 -> +1, 0836 +4 -> +3, 0389 +5 -> 0,
0417 +5 -> +1, 0847 +5 -> +4, 0010 +6 -> +5, 0239 +6 -> +3. Both wins came from the two ends already at the bank; none of the ten from +2 to +6 got below. Shared helpers stay 0-2 % (0313: 52 % with the bank
program, which is its own start). Polishing cost 6.7 core hours.

### Polishing round two, then growth and polishing on 23 independent puzzles (seeds 257, 258, 1258; plan written before the first run)

`fresh/growq.py`, one queue, order set by the coordination session. (1) q8, shi=5, 2,000 s, seed 257, again from the polished ends at or below the bank: 0689 0313 0843 0194 0579 0389 0587 0158 0407.
(2) Growth, 1,600 s, stock, seed 258, on 0745 0832 0026 0411 0242 0754 0688 0968 0551 0317 0422 0410 0986 0232 0839 0318 0977 0540 0139 0634 0724 0700 0990; every end at most 1 above the bank (123,445) is
polished with seed 1258. No mark: production runs; the table of starts (distance -> win) grows with them.

00:58 UTC 27 Dec: 0579 and 0389 dropped from round two before they started (bank now 154 and 160 from unrelated public programs, total 123,398); the queue rereads the bank before it judges "at most 1 above".

The 13th run of seed 248: 0678 +6 -> +2. That test stays at 6 instructions.

**Round two finished (01:50 UTC): 1 instruction in 7 runs.** 0194 139 -> **138**. The other six ended above their start: 0689 +4, 0313 +2, 0843 +3, 0587 +1, 0158 +1, 0407 +2. So polishing the same end a second time gives
little, new growth ends give more. 12 of the 23 growth puzzles (0410 to 0990) went to relay-runs before any had started; 11 stay here.

### Longer growth or more seeds, at equal time (seeds 267, 1267, 2267, 3267; plan written before the first run)

Cause of the bad ends of seed 258 (found by the coordination session): growth ends at a fixed level, about 1.21 random_thr, so only weak bank programs lose to it. Its 16 puzzles had bank / random_thr 1.165-1.187,
these 1.115-1.163. New rule there: growth on independent puzzles only from 1.165 upwards. Question now: 0239 0678 0847 0010, each one growth of 6,400 s (seed 267) against the best of four of 1,600 s. Ends at most 1 above the
bank are polished (seed 268). Marks, long minus best of four, mean over the 4 puzzles: -1.5 or better = long growth; +1.5 or worse = short seeds; between = short seeds stay. 14 core hours.

**Seeds 258/1258 finished: 0422 154 -> 150, 4 instructions.** Growth end 154 (level with the bank), polished to **150**. The other ten ends were too far: 0968 +3, 0832 0754 +4, 0745 0317 +7, 0551 +8, 0026 +9, 0242 +11,
0688 +12, 0411 +15. About 5.4 core hours for 4 instructions. Starts at most +1, first polishing: now 5 wins in 6.
The container was restarted some time after 03:33 UTC and stood still until 08:22 UTC 27 Dec; the three long runs of seed 267 were lost and start again from the beginning (no short run had started, so both
arms run on the same machine).

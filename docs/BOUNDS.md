# How short can the programs get? Lower bounds and headroom

22 Dec 2026. Question: is there a lower bound on the number of instructions, provable or approximate, with unlimited
storage and with 48 registers, and which puzzles are far from it? Per-puzzle numbers: `data/bounds.csv`.
"Bank" = `data/best.csv` at 124,129. Leader = 119,366.

## Summary

| level | total | status |
|---|---:|---|
| trivial (one instruction per target) | 26,898 | proven |
| **counting theorem + exhaustive search** | **66,453** | **proven**, under the uniform-target law (verified, section 1) |
| estimated true optimum | **~118,000** (range 115,000 - 119,400) | estimate, section 4 |
| leader | 119,366 | achieved |
| bank | 124,129 | achieved |

1. **48 registers are not what limits us in theory.** The bounds are the same with and without the limit. A typical
   optimal-length program needs ~34-42 registers for 10^11 targets, ~45-50 for 10^14 and ~54-60 for 10^17. The limit
   only bites on the 10^17 puzzles, where it should cost about 2 instructions each (rough).
2. **The headroom is in 424 of the 1,000 puzzles**: 215 independent and 209 mixed hold ~90 % of it.
3. **Structured puzzles (473: shared, multiplicative) look nearly finished**, tiny ones are finished: all 16 are proven optimal.
4. **The public family labels are partly wrong.** 62 "shared" or
   "multiplicative" big puzzles are really mixed, 54 "mixed" ones are structured. Use the `family` column of `data/bounds.csv`.
5. The leader is close to our central estimate. So 119k is about what a very good search gives; 115k is not excluded
   by any bound but sits at the optimistic end of the estimate.

## 1. What the generator does

* **Independent** (215 big): every target is uniform on [10^k, 10^(k+1)), k = 11, 14 or 17. Kolmogorov-Smirnov test on all
  6,450 targets: p = 0.61, no exception to the one-decade rule.
* **Mixed** (209 big): at least half of the targets are uniform in one such decade, the rest are structured.
* **Structured** (426 big): targets spread over many decades, as outputs of a hidden program would. We did not recover the
  hidden program.

`bounds/families.py` applies this rule; it gets all 170 big practice puzzles right (their true labels are published).

## 2. The proven bound (`bounds/counting.py`)

**Theorem.** Let n targets be independent and uniform on D integers, with s starting values. Then

    P(some program of length <= L makes all targets)  <=  sum_{L' <= L}  H(n, L'-n) / ( (L'-n)! * D^n )

H(n, a) = number of labelled acyclic recipes with n target nodes and a helper nodes, every helper used, where a node chooses
among c(k) = 4*C(k,2) + 2k + 1 results of the k other available values.

*Proof.* Remove useless instructions; what is left is such a recipe with L' nodes (helpers are interchangeable, hence the
factorial). Two values give at most four results (a+b, |a-b|, a*b, one exact quotient), one value gives 2a, a*a, and a/a = 1.
With the starts fixed, one recipe produces exactly one n-tuple of targets, which the random targets equal with probability
D^-n. Sum over recipes. Registers never enter, so the bound holds for unlimited storage **and therefore for 48 registers**.

H is computed exactly with big integers; `bounds/check_counting.py` confirms it by brute force in 8 small cases.
We report the L that fails with probability < 2^-20 per puzzle (< 1 in 2,000 for all 424 puzzles together).

* Mixed puzzles: treat the structured targets as free inputs, bound the uniform half, add one instruction per structured target.
* Structured, tiny and small puzzles: the theorem needs random targets, so we use exhaustive search (`bounds/certify.py`,
  `src/exactmin.cpp`), which needs no assumption but only reaches about 5 instructions beyond the target count.

| family | bank | proven | proven / bank |
|---|---:|---:|---:|
| independent (215) | 42,549 | 30,355 | 71 % |
| mixed (209) | 33,870 | 18,290 | 54 % |
| structured (426) | 43,169 | 15,022 | 35 % |
| all smaller puzzles (150) | 4,541 | 2,786 | 61 % |

The bound for one particular structured puzzle stays weak: excluding all programs of length 100 by search is hopeless,
and a counting proof would need the exact generator.

## 3. The sharper numerical threshold (`src/firstmoment.cpp`)

The theorem overcounts: it lets every operation succeed (products overflow, divisions rarely come out even) and counts
(a+b)+c and a+(b+c) twice. A sequential Monte Carlo computes the expected number of programs with real integer arithmetic.
The length where it crosses 1 is the **threshold**. Below it a solution is unlikely; it is a numerical bound, not a proof.
Checks: it reproduces the exact count when the extra rules are off (up to ~4 bits low at length 145); it errs high by roughly
2-5 instructions on big puzzles because of finite sample size, and `bounds/surrogate.py` (closed form, c = 1.4) corrects part of that.

| independent, n = 30 | proven | threshold | bank |
|---|---:|---:|---:|
| 10^11 | 116-117 | ~139 | 159 |
| 10^14 | 145-146 | ~172 | 204 |
| 10^17 | 173 | ~206 | 243 |

## 4. Where the true optimum probably is

A solution does not appear exactly at the threshold. On instances where the optimum is known or nearly certain we measured
the difference: exact solver for length <= 15 (the engine agreed with it on 11 of 11 solved cases), otherwise random and small scored
puzzles on which several from-scratch engine runs agree. Fit on 26 instances (`bounds/offset.py`):

    optimum = 1.6 + 1.107 * threshold       (slope error 0.021, thresholds 11-42)

For big puzzles (threshold 140-205) this is an **extrapolation**. The slope may be too high, because the engine may miss
optima at length 35+. Two independent checks support it:

* The upper end (slope +2 se, structured puzzles unimprovable) gives 120,705, more than the leader's 119,366, so it is ruled out.
* Published lengths shorter than our bank fall where the map says: 84 independent, 81 mixed, only 6 structured puzzles
  (125 + 145 + 6 instructions). This data was not used for the estimate.

| scenario | slope | structured still improvable | total |
|---|---:|---:|---:|
| optimum equals the threshold (not realistic) | 0 | 3 % | 111,952 |
| optimistic | 0.065 | 3 % | 115,064 |
| **central** | **0.107** | **1.5 %** | **117,890** |
| pessimistic, excluded by the leader | 0.149 | 0 % | 120,705 |

Estimated headroom in the central scenario (instructions saved against the bank):

| family | under 45 bits per target | 45-55 bits | over 55 bits |
|---|---:|---:|---:|
| independent | 527 (6.5 each, 81 puzzles) | 995 (13.4 each, 74 puzzles) | 1,074 (17.9 each, 60 puzzles) |
| mixed | 1,280 (10.0 each, 128 puzzles) | 1,654 (20.7 each, 80 puzzles) | 30 (30.2 each, 1 puzzles) |
| structured | 580 (1.5 each, 386 puzzles) | 68 (1.7 each, 40 puzzles) | - |

For independent puzzles the columns are exactly 10^11, 10^14 and 10^17. For mixed puzzles bits are averaged over
both halves. The mixed figures are the least certain: they assume a structured target carries about 28 bits, which is what the bank
implies for structured puzzles of 40-50 bits, and on small mixed puzzles the same model comes out about 10 % too long.

**Why structured puzzles look finished** (evidence, not proof): the bank needs ~3.7 instructions per target whether the
targets have 39 or 45 bits, so it already uses the hidden structure; fleongg's 96-minute runs end 2 % above the bank there,
against 5 % on mixed and 8 % on independent puzzles; and almost nobody has published shorter ones.

## 5. What 48 registers cost

* The theorem and threshold do not depend on the limit.
* Sampling threshold-length programs without a limit and rescheduling them gives the natural widths in the summary. For 10^17
  the mean is 57.7, sd 2.1; a normal tail to 48 costs ~20 bits, about 2 instructions at ~10 bits each. This is rough:
  the scheduler is heuristic, so real widths are a little smaller.
* In practice (engine anneals without the limit, then places the result in 48 registers):
  the final set fits for 3 of 3 puzzles at 10^11, 1 of 2 at 10^14 and 0 of 2 at 10^17 (7 puzzles, one seed, 240 s). Same pattern
  as the theory. These runs ended 8-13 % above the bank, so they do not give a price in instructions.

## 6. What this suggests

1. **Spend compute on the 424 independent and mixed puzzles, large targets first.** The top 200 by `headroom` hold 61 % of it.
2. **Stop broad work on structured puzzles.** Exceptions worth a look, far above their peers: 0714, 0162, 0923, 0477, 0528, 0896
   (14-19 instructions above a size-matched fit; they may simply be harder).
3. **Independent puzzles have no hidden trick.** Their targets are random, and all 215 sit at the same distance from the
   threshold (ratio 1.19, sd 0.02). Only a better general search helps, and a gain on one should carry over to all.
4. **Use ratio to threshold as the engine benchmark.** Bank 1.19, leader about 1.12-1.14 if its gain is spread evenly over
   independent and mixed, estimated optimum about 1.11.
5. **For 10^17 puzzles, build the register limit into the search.** There good value sets naturally need more than 48.

## 7. Limits of this analysis

* "Proven" for independent and mixed puzzles means with probability > 1 - 2^-20 per puzzle, given uniform targets. The uniform law is
  inferred from data, not from published generator code.
* The estimated optimum rests on an extrapolation from length ~45 to ~200.
* Dropped along the way: "typical optimal programs reuse targets as operands twice as often as ours". True only without the register
  limit; with 48 registers it is 18-19 % against 16-18 % for 10^14 and 10^17.

* **Added 22 Dec (evening): the threshold is optimistic for spread-out targets.** Programs sampled at threshold length have
  11-40 pairs of nearly equal targets (gap < D/n^2); real puzzles have about 1, as uniform targets do. So the expected count
  is driven by clustered target sets. Counting only programs whose targets are spread out (`bounds/strat.py`, `bounds/spread_gap.py`)
  moves the threshold up by 2.5-5 instructions on 3 big puzzles (the fourth did not converge). This number is rough; the sampler
  undercounts under the harder condition. The small-instance calibration includes part of this effect, so the central estimate
  moves up by somewhere around 0-1,000 instructions, not more.

## Reproduce

    make bounds                                   # builds the C++ tools into bin/
    python3 -m bounds.check_counting              # theorem against brute force
    python3 -m bounds.thresholds small 8000       # Monte Carlo thresholds (big: `big 40000 1`)
    python3 -m bounds.certify 5                   # exhaustive bounds, ~12 min
    python3 -m bounds.table && python3 -m bounds.estimate

Needs `data/puzzles.csv`; engine tests need fleongg's `gcg.cpp` built as `bin/gcg` (branch `claude/kaggle-downloads`).

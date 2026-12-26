# Long independent puzzles: what is left to try?

26 Dec 2026, session `adoring-maxwell`, asked for by the coordination session. No search runs were made for this note, only a two-minute
profile of the engine. **[M]** measured, **[E]** estimate, **[G]** guess. Bank 123,492. Numbers: `python3 experiments/indep_anatomy.py DIR`.

## Short answer

* **No method survives that I would expect to save several instructions on many puzzles.** Every obvious family is closed by at least one test,
  the last one tonight (`shi=2.5` for 6000 s: 0 of 8). The present engine is closed for this family.
* **One untested combination is worth one test:** growing the target set *with selection at every size* (part 3, A). Honest expectation: 0 to 2
  instructions per puzzle better than a plain run of the same length, which would not reach the bank on most puzzles. Chance of passing its mark: about 1 in 6 [G].
* **Update 01:50 UTC: the decision test (B) was run. The engine gets trapped even with 10 targets (4 of 4 puzzles), so a fast test bench for new moves exists; a method to use it does not. Update 03:30 UTC: ten times the time solves it at this size (part 3, C), so the cooling is too fast rather than a move missing. A is not worth running as designed (end of part 3).**
* **More useful is a decision test (part 3, B):** is there room at all? On 10 of the 30 targets the engine needs a few minutes, so many seeds are cheap.
  If 16 more seeds do not get clearly shorter than the first 10 did, the "room" of the independent puzzles is mostly an error of the yardstick, and the family should be left.
* Both together: 6.5 core hours.

## 1. What was tried on independent puzzles

| idea | result | why it failed, as far as known | where |
|---|---|---|---|
| Hot runs from the bank, `shi=20`, 2000-3300 s | about 1 instruction in 24 core h | run ends 1-13 above the bank; spread too small to bridge that | G19, `k1-ind`, exp 43 |
| 6000 s | 1 of 8 reached a known shorter length (0411); 0 of 4 at 190-210 | seeds differ by up to 5; ends 0-14 above | G25, seed 55 |
| `shi=10` / `shi=4`, 2000 s, from old programs with known room | 0 of 12 / 1 of 12 | the less is melted, the closer to the start, never past it | seed 124 |
| `shi=5` from the bank, first runs | 0 of 12, sets 2.9 above | same | M15, seed 161 |
| **`shi=2.5`, 6000 s, from the bank** | **0 of 8**, sets 2.6 above the start (se 0.5); four of them kept 58-67 % of the bank's helpers | three times the time at half the temperature gives no gain over `shi=5`, 2000 s; the best set fits 48 registers in all eight, so placement is not the obstacle | G36, seeds 210 and 129 |
| Leash (price for lost helpers) | 0 of 12, +1.1 | holds 76 % of the program, comes back to the start | `meta-analysis` |
| One region melted, rest frozen | 0 of 48 (24 puzzles, 12 of them independent) | returns to the start length | T4b |
| Oracle: the region of the known better program is given | 3 of 12; 9 miss a length that was in reach | a correct region alone is not enough in 2000 s. No more than that: one seed, no matched run without the region, 95 % interval 5-57 %; 7 of the 9 misses were frozen in the last quarter | `independent-puzzles`, seed 125 |
| Far starts (unrelated programs 1-3 longer) | 1 of 16, **0 of 8 at 130+** | long ones end 0-7 above, mostly longer than their own start | exp 57, 58; making such starts: 1 of 10 usable, seed 128 |
| Equal-length drift | 0 net in 848 runs of 120 s | variants of the same solution | B4 |
| Rebuilding one or two target cones (`rb`, `conefast`, pools, joint rebuilds) | 1 hit in 2,300 cones | known wins are chains of several equal-length swaps | E22-E31 |
| Growing the target set 10 -> 20 -> 30 | -1.9 (se 0.95) at 600 s, **tie at 2300 s** (-0.7, 3 better, 3 worse) | saves the hot phase only | exp 43 |
| Dropping targets and adding them again | 0 in 192 cycles | the further away, the longer it comes back | exp 43 |
| Targets left open for a price | collapse without a cap, no gain with one | all targets leave at once | G18, exp 44 |
| Crossover, pooling, exact choice over all public values | 0; union proven optimal on 34 of 40 | programs share 1-11 % of their values and do not mix | exp 15, 28, G1-G8 |
| Tempering, halving, population copies, bent schedule, 15 settings | ties; nothing above 0.7 points | | B1, B2, T1, T2, O9 |
| Three other engines (`triad`, target ruin-and-recreate, instruction list) and a dictionary search | 2 to 9 points worse than `gcg` | | `docs/FRESH_DESIGN.md`, Q29, Q30 |
| Hidden structure in the targets | none: uniform in one decade, no relations | | exp 8, 18, `docs/BOUNDS.md` |
| 64 registers instead of 48 | no difference | 30 s runs only | exp 26 of `pensive-bohr` |

## 2. What the numbers say

`thr` = `random_thr`, a yardstick and not a proven bound. "Shared" helper = needed by 2 or more targets, "private" = by one.

| [M] | puzzles | bank | bank / thr (spread) | above thr | helpers per target | shared | private | targets one step from shared values | registers at 47-48 |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| independent 60-129 | 14 | 74 | 1.126 (0.028) | 8 | 4.3 | 3.3 | 1.0 | 48 % | |
| independent 130-179 | 81 | 159 | 1.164 (0.014) | 22 | 4.3 | 3.5 | 0.8 | 52 % | 57 % |
| independent 180-260 | 134 | 221 | **1.195 (0.011)** | 36 | 6.4 | 4.4 | **2.0** | 29 % | 86 % (to 219), 100 % (220+) |
| mixed 130-179 | 133 | 152 | 1.087 (0.032) | 12 | 4.1 | 3.0 | 1.1 | 47 % | |
| mixed 180-260 | 57 | 192 | 1.065 (0.027) | 12 | 5.3 | 3.6 | 1.7 | 38 % | 79 % |

* **The excess is even** (spread 0.011): there are no neglected puzzles, whatever holds us back holds everywhere. It grows with length.
* Mixed and independent ratios are not comparable: the yardstick treats structured targets as random.
* **Bank against run ends** (28 pairs, 14 puzzles of 130+, ends 2 or more above): 178.6 against 184.0 instructions. Shared helpers per target 3.63 / 3.60, private 1.28 / 1.50,
  targets one step from shared values 37 / 27 %. So a worse program does not have a larger shared pool; its pool *fits fewer targets*. This is a description, not a cause:
  extra instructions have to show up somewhere. It agrees with exp 22 (the early values are tuned to the targets).
* **The bank is not an equilibrium state** (0902, 199 instructions, 10 s per copy at fixed `s`): held at `s = 3` the engine drifts to 212, at 1 to 204, at 0.3 to 201. Short runs, one puzzle.
* **A better known program differs in many scattered places** (`independent-puzzles`, seed 125, 12 puzzles): 29-55 helpers in 7-20 pieces for a gain of 1-2 instructions. A move that rebuilds one connected piece does not cover that.
* **No cheap speed-up.** Profile of `gcpop` on 0902: rebuild moves 30 %, additions 24 % (most of it bookkeeping of pairs), the rest spread over ten parts; about 75,000 additions per second.
  Even twice the speed is one doubling, about 0.75 % or 1.5 instructions.
  *Tried on 26 Dec (exp 63 in `PLAN.md`):* rejections do not exist (no addition refused, every removal valid), memory-leaner tables, other compilers and large pages give 1.08x together. Closed.

**The trap is there with 10 targets already [M, exp 43 data read again].** Four independent puzzles cut down to 10 / 15 / 20 / 30 targets, 4 to 10 runs each:

| targets | shortest set / thr | median run above the shortest |
|---:|---|---:|
| 10 | 1.20 1.15 1.20 1.19 | 4.1 % |
| 15 | 1.17 1.14 1.19 1.22 | 1.5 % (4 runs only) |
| 20 | 1.18 1.18 1.22 1.20 | 3.5 % |
| 30 | 1.22 1.20 1.20 1.21 | 2.0 % |

The runs mix lengths of 60 to 600 s, so the last column is not a pure seed effect. With 10 targets, four times the time (150 to 600 s) moved the average by about 1 %; two seeds differ by up to 4 of 68 at 150 s and by up to 2 at 600 s.
No run is reliably at a floor, even at a third of the size.
(The yardstick here is the closed formula, about 1 % off `random_thr`; 10 cut-down 12-digit targets are not the same as the real small puzzles at 1.126.)

**A better small stage carries over, at least one step [M, 24 growing runs, differences inside a puzzle].**

| from -> to | instructions at the end per instruction at the start | same, also inside one reheat level |
|---|---|---|
| 10 -> 20 targets | 1.04 (95 % 0.63 to 1.40) | 0.83 (0.60 to 1.19) |
| 20 -> 30 targets | 0.45 (0.20 to 0.76) | 0.24 (0.03 to 0.41) |

For comparison, only about 0.15 of a better *full* start survives a hot run (`docs/META_ANALYSIS.md`). But exp 43 always grew from a **single** 10-target run, never from the best of many.

## 3. Two proposals

### A. Growing with selection at every size

* **Mechanism.** 12 seeds on 10 targets (60 s each), keep the best 4; add 5 targets to each (4 x 60 s), keep 2; 20 targets (2 x 180 s), 25 (2 x 180 s), then all from the better one (620 s): 2300 s together. Each stage only starts from the best programs of the stage before.
  Selection works where runs are cheap and spread widely (sd 1.2-2.1 per stage), and the gain carries over to the next size.
* **Not ruled out because** exp 43 grew without selection, population copying selects only copies of one run at full size, and halving (B1) also only selects at full size.
* **Expected [E].** Best of 12 at 10 targets about 2-2.5 instructions (sd 1.2-1.6), with the later selections about 3-4 at 20 targets, of which 0.24-0.45 arrives at 30: **1 to 2 instructions** against growing without selection, which ties with a plain run.
  Smaller steps (5 targets instead of 10) could raise the last factor; that is the only way this becomes "several".
* **Against it.** The carry-over falls with size, just where the money is; plain runs also profit from the same time. Growing fails on mixed puzzles (exp 43, step 5: +8.3).
  **It cannot run on the long ones yet:** the neutral chains for new targets need more than the 512 values of the engine when targets have 15 or 18 digits, and that is all 134 puzzles of 180+. A pass here would first need another way to add targets.
* **Test, 3.8 core h.** The six puzzles of exp 43, step 3 (0417 0724 0483 0322 0010 0700), 2300 s each, new seed, against the stored plain runs of the same length (162 154 160 170 171 162).
  **Mark:** 3.0 or more shorter on average = pass, then 134 puzzles of 180+ are the goal; 1.0 to 3.0 = a second seed; less = dropped. Shorter than the bank anywhere is a bonus, not the mark.
  Weak point: one stored seed per puzzle as control, standard error about 1.6.

### B. Decision test: is there room?

* **Question.** The bank is 22-36 above the yardstick. Is that the engine or the yardstick? With 30 targets we cannot tell, because no run is ever near its limit. With 10 targets we can.
* **Test, 2.7 core h.** The four cut-down puzzles of exp 43 with 10 targets, 16 new seeds of 150 s each (`experiments/bridge_size.py` with K = 10). Best so far 67 64 68 70.
* **Yardstick checked before the runs (26 Dec, 01:10 UTC): not fair at this size, first marks withdrawn.** `docs/BOUNDS.md` (`beautiful-tesla`) fits, on 26 small instances with known or nearly certain optimum (thresholds 11-42),
  optimum = 1.6 + 1.107 * threshold. For our four cuts (0281 0318 0481 0765: 55.9 55.9 56.5 58.7) that is 63.5 63.5 64.1 66.6, a ratio of 1.135. The first mark for "room" (1.13 or less) therefore asked for more than the expected optimum. It is a slight extrapolation, so the fit is only reported, not used as a mark.
* **New marks, written before the runs: judged by the spread of the seeds.** Best so far 67 64 68 70 (10 runs each of 60-600 s). For each puzzle, *best* = shortest set of old and new runs together.
  * *floor-like:* 3 or more of the 16 new seeds end at the best, and none is shorter than the old best;
  * *room-like:* a new seed is shorter than the old best, or at most 1 of the 16 reaches the best;
  * anything else: undecided.
  * **Decision: 3 or 4 puzzles room-like = the engine gets trapped even at a third of the size,** and new moves can be tested here in minutes (mark for a move: more seeds at the best in the same time). **3 or 4 floor-like = no sign of missing room, the family rests, A is not run.** Otherwise undecided.
  * Also noted for each run: when its best was reached (steps of about 6 s).
  * What "room-like" does *not* show: that much room is left in the full puzzles. 150 s is short, so it can also mean that single runs are too short.
* **RESULT (26 Dec, 01:47 UTC, 64 runs, 2.7 core h, `data/roomtest_adoring.jsonl` with programs): 4 of 4 room-like. The engine gets trapped even with 10 targets.**

  | puzzle, 10 targets | best before | 16 new seeds, 150 s: shortest / mean / longest | seeds at the best known | expected optimum (fit) |
  |---|---:|---|---:|---:|
  | 0281 | 67 | **65** / 68.2 / 71 | 1 | 63.5 |
  | 0318 | 64 | 66 / 68.3 / 70 | 0 | 63.5 |
  | 0481 | 68 | **67** / 68.9 / 72 | 2 | 64.1 |
  | 0765 | 70 | 70 / 72.9 / 76 | 1 | 66.6 |

  A single run ends 1.9 to 4.3 above the best known length (3 to 7 %), the seeds spread with sd 1.2-1.9. The best appears at about two thirds of the cooling (median step 16-17 of 24, `s` about 0.5), after that nothing improves.
  * *What it shows:* the final length is decided by which basin the hot phase falls into, at a third of the size already. New moves can be judged here in minutes per run.
  * *What it does not show:* that the full puzzles have this much room (150 s is short, the bank there is the best of very many runs), or how to use it.
* Limit: agreement between seeds of *one* engine does not prove an optimum.

**Ready test bed for any new move:** the 12 oracle puzzles have an old and a shorter known program plus the list of changed helpers (`oracle/puzzles.json` on `claude/independent-puzzles`). Mark to beat: 3 of 12 in 2000 s.

**Limit of all of this:** mostly one seed per puzzle and one instruction of known room, so nothing here proves that a floor is reached.

### C. Time or trap? (asked for by the coordination session, reading written before the runs, 26 Dec 01:52 UTC)

Same four cuts and settings as B, 1500 s instead of 150 s, seeds 19-22, 16 runs, 6.7 core h.

* **Time:** mean end at least 2.0 shorter than the 150 s means (68.2 68.3 68.9 72.9, average 69.6) *and* a new shortest length (below 65 64 67 70) on 2 or more puzzles. Then the cooling is just too fast.
* **Trap:** mean less than 1.0 shorter. Then only new moves help. Between: undecided.
* For a fair comparison also reported: best of ten 150 s runs, which cost the same time as one 1500 s run.

**RESULT (26 Dec, 03:29 UTC, `data/roomtest_long_adoring.jsonl`): time, clearly by both marks.**

| puzzle, 10 targets | 150 s, mean set (16 seeds) | 1500 s, the four sets | mean | best of ten 150 s runs | shortest valid program now (before) | expected optimum (fit) |
|---|---:|---|---:|---:|---:|---:|
| 0281 | 68.2 | 63 65 66 67 | 65.2 | 65.4 | **63** (65) | 63.5 |
| 0318 | 68.3 | 63 64 65 66 | 64.5 | 66.4 | **63** (64) | 63.5 |
| 0481 | 68.9 | 64 67 68 68 | 66.8 | 67.1 | **64** (67) | 64.1 |
| 0765 | 72.9 | 68 69 69 71 | 69.2 | 70.4 | **67** (70) | 66.6 |

* Ten times the time: **3.2 shorter (se 0.4)**, new shortest length on 4 of 4. That is about 1 instruction, or 1.4 %, per doubling.
* For the same computing time one long run is on average 0.9 shorter than the best of ten short ones (four long seeds per puzzle, so roughly).
* The shortest programs now agree with the optimum expected from the `BOUNDS.md` fit within 0.5 on all four. That supports both: the fit holds at this size, and the engine can get there with 10 targets.
* **So B has to be read again:** the seeds are not caught by a missing kind of move, they are cooled too fast. A new move is useful if it does the same in less time.
* **For the full puzzles this is no way out yet [E]:** there we measured about 0.75 % per doubling, plain runs of 2300 s end 4.3 above the bank, so about 8 core hours only to reach the bank and roughly 100 or more for 5 below it, per puzzle. It does say *where* to look: fewer steps wasted per unit of cooling, not cleverer end repairs.

**After B: A meets its condition but I advise against running it as designed.** With the spread measured in B, the best of 12 small runs is about 2-3 shorter than an average one; with the carry-over factors above (about 1, then 0.24-0.45) roughly **1 instruction** reaches the full puzzle.
The plain runs it is compared with end 4.3 above the bank, so it would not produce wins, and with six puzzles (standard error about 1.6) the test could not see an effect of 1 anyway. Better use of the result: B as the test bench for a new move.

### Considered and left out

* *Reward for shared helpers in the annealing weight.* Never tested as such, but choosing candidates by their number of recipes (`wsel`, T1) gave no gain, and end programs show no link between recipes per value and length (correlation -0.03).
* *Tuning on cut-down puzzles.* T1 says less than 0.7 points per setting. Comes back into play only if B passes.
* *More compute.* About 280 core hours per puzzle for 5 instructions (`docs/META_ANALYSIS.md`).

## 4. Using the test bench, and what the engine already does

`python3 experiments/bench_cuts.py run --exe bin/NEW --name NEW --opt "newoption=1"` (seeds 31-46 of 150 s on four cuts, 42 min on 4 cores), then `show`. It rebuilds the cut puzzles from `data/puzzles.csv` and checks them by md5
(puzzle data itself stays out of the repository). Baseline: 64 runs in `data/roomtest_adoring.jsonl`; standard error of a full arm against it about 0.27 instructions. On another machine run a few seeds of the unchanged engine first: runs are timed by the clock.

Moves already in `gcpop` (read from the source, do not build again):

* **Add one value** that has at least 2 recipes with the present set (uniform choice; choosing by number of recipes = `wsel`, no gain). **Remove one value** that is not needed any more. Additions come at rate `s`, `s` falls from `shi` to `slo`.
* **Rebuild move** (half of the time): take a random value X, remove X's private cone (up to 9 values), make X again with fewer new values:
  * 0-2 new values, close to complete: X = k o w, X = k o (k' o w1), X = w1 o w2, four-term sums, product or quotient plus a remainder;
  * up to 3-4 new values, only the nearest candidates: X = P +- v with P next to X, X = y * d +- k, X = y / d (kinds 3, 4, 5, 7; kind 6 with factor k2 is off, `t3=0`).
  * A plan of equal cost is accepted, one that is 1 longer with a small probability that follows `s`.
* Population steps: after each of 24 steps the 2 longest of 8 copies are replaced by the 2 shortest.

**Which part matters (exp 64):** without the near-miss search (kinds 3-7) above `s` = 1 the cuts end 3.8 longer (se 0.3), more than a run of a tenth of the time costs. It is the most valuable part of the hot phase.

**Not in the engine:** any move that removes the cones of *two or more* targets together, any move that knows which targets a value serves, any move that replaces a *shared* value by another one and repairs all its users at once.
The first was tried from finished programs (E22-E31, no gain), not inside the hot phase; I found no trial of the third.

**Added 26 Dec evening, 12-hour runs.** Independent puzzles keep the slope (seed 221, `beautiful-tesla`: 3.75 shorter than at 6000 s, 0.8 % per doubling, 3 instructions for 48 core h). Four long mixed puzzles do not (seed 224: 12 h ends as long as 6000 s, 1 instruction for 48 core h; on a machine of about half the speed, so worth roughly 6 h). So "time is what helps" is proven for independent puzzles only, and even there a long run ends about level with the bank.

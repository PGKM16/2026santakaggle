# Santa 2026 — plan

Task, rules, formats and dates: `docs/COMPETITION.md`. Deadline 28 Jan 2027. No fixed milestones: build, measure, keep what wins. Before building something new, check `docs/ideas_280/README.md` (280 ideas another competitor tested, compared with ours).

## New moves for the engine (seeds 130-135, cuts from 100 up), started 26 Dec

**Question** (coordination session): the engine gets trapped even on independent puzzles cut to 10 targets (0281 0318 0481 0765, bench of `adoring-maxwell`). What is the barrier, and is there a move that crosses it?
**Mark for a move, fixed by the coordination session:** four cuts, 16 seeds, 150 s, same seeds and wall time as the control: mean end 0.8 shorter over the 64 pairs, or twice as many seeds at the best known length (65 64 67 70) = goes on to full puzzles; less = dropped. At most three moves. No temperatures or population sizes here (coordination session sweeps those).

### Step 1, diagnosis (2.3 core h, 0281 and 0318, some on all four; `moves/diag.cpp`, `moves/diagnosis/`)

* **Good and typical programs are unrelated.** Of 54-60 helpers the other ends share 0-6 with the best. The cheapest insertion order found from one to the other passes 21-32 instructions above the start (400 random orders per pair, an upper bound). So there is no chain of small steps from a typical end to the known best.
* **No slack.** About as many relations as values (64-72): nearly every value has exactly one recipe. 12-27 helpers serve one target, 8-25 serve nine or ten.
* **Caged, not frozen; the shared part more so.** Held at `s` = 0.15 for 10 s (4 ends) the pruned set keeps changing and visits the start's length again and again, but it circles around the start: 38 of 69 one-target values are still there, 74 of 92 of those serving 5+ targets, and most of the loss happens in the first 0.2-0.6 s. Of the 92 are left: at `s` = 1.2 after 2.5 s 62, at 2.5 after 10 s 25, at 5 after 10 s 12. So the shared part is settled roughly between `s` = 5 and 1. (Part of the fast change is only the random choice among equal recipes when pruning.)
* **Nearest improvements.** 240 short coolings (4 s, from `s` = 0.3-3) of ten ends: 8 of 192 from typical ends were 1 shorter, 0 of 48 from the two best. All 8 come from 3 ends of 0281, none from 0318. 18-29 values were new; the fewest found that still give the gain inside the union of both sets: 14-28. In the three traced runs that got shorter within the first 2 s the live set peaked 3-6 above the start. Values serving 5-8 targets were replaced least in two of the three ends (0-2 of 8-10), most in the third (7 of 10).
* **The shared part alone does not decide the length, and an early part of it says little.** Values serving 9+ targets frozen, everything else from neutral chains, 24 s, 2 seeds: cores of the best programs end at 68.5 65 68.5 74.5 on average, without a core 72.5 72 71.8 75.3 (0281 0318 0481 0765). Cores of 24 other programs: on average no better than none, also those 1-2 above the best. The first 9 values of the best core: 0.9 better on average, all of it on 0281. So choosing cores early has little to select on (agrees with Q29).
  An earlier version of this test started from the program itself and returned to its length nearly always; that was memory of the start, not evidence, and is not used.
* **Forcing out one shared value does not help.** 364 trials: ban one value serving 3+ targets, bridge the loss with neutral chains, 2 s from `s` = 0.5 or 2: 1 shorter, about 6 % back at the start's length, the median about 4 longer. That is worse per second than the plain short coolings.
* Limits: two cuts for most of it, few seeds, upper bounds for the peaks.
* **Added 03:30 UTC, after `adoring-maxwell`'s 1500 s runs on the same cuts:** ten times the time gives 3.2 shorter programs on average (se 0.4) and new shortest ones 63 63 64 67. So the typical ends are a matter of time, not of a trap that cannot be left, and the "best" programs used in this diagnosis were 1-3 above the new ones. What stands: how far ends are apart, that the shared part settles early, and the failed kicks. About 1 instruction per doubling of time is the price any new move has to beat. The marks stay on 65 64 67 70.

### Step 2, the moves (written before any run of them)

What the barrier is: a better program needs 14 or more helpers changed together, the shared ones settle early, and the engine's rebuild frees only what a **single** value needs. Values serving 2-4 targets (13-19 per program) can only change through spare values, each of which costs a factor `s`.

* **M1, joint rebuild.** Free two or three values together with everything only they need, and make them again one after the other, the later ones from the new values too. Why it should cross: helpers shared by those values are freed at no intermediate cost, which no single rebuild can do. Difference to E22-E31: inside the hot phase, not from finished programs.
* M2 (replace a shared value and re-solve all its direct users at once) and kick and repair (364 trials above): dropped, not run.

**Changed by the coordination session at 02:36 UTC, before any arm ran:** instead of M1 and M2 two other arms, in this order, marks unchanged:
* **W, warped time.** Same engine and wall time; 10 % of the time from `s` = 20 to 5, 75 % from 5 to 1, 15 % below 1 (now 25 / 29 / 46 %). Done as the same 24 temperature steps with other times per step, so the number of selections at each temperature stays the same. `bin/gcmoves`, `wa=0.10 wb=0.75`.
* **M1, joint rebuild**, only while 1 <= `s` <= 5, with the better schedule of W against geometric. `jp=0.3`.
Known against W: a bent schedule brought nothing on full puzzles (O9) and 15 settings were ties (T1); neither put this much time into this range on the cuts.
**Expectation of this session:** below the mark for both (W about 1 in 5, M1 about 1 in 6).
**Control:** this machine (2.1 GHz) differs from the one of the stored baseline (2.6 GHz), so the control is run here with the same seeds 100-115.

**Control, done 26 Dec 03:18 UTC (64 runs, 2.7 core h):** shortest / mean 0281 64 / 67.94, 0318 63 / 68.19, 0481 67 / 68.69, 0765 69 / 71.69, all together 69.13 (stored baseline of the other machine 69.6). All programs replayed. Three are shorter than the best known so far (65 64 67 70): 0281 64, 0318 63, 0765 69 (twice).
**Fixed before W runs:** "at the best known length" stays 65 / 64 / 67 / 70 or shorter, the lengths the mark was set with. The control has 10 of 64, so the second mark is 20 or more. First mark: mean of the 64 pairs -0.8 or lower.
**Order after W, set by the coordination session at 03:30 UTC (20 of 64 W runs done, none evaluated):** if W passes, W at 20 targets (same puzzles, 300 s, 8 seeds, with control) before M1; else M1 directly.
**Check of `bin/gcmoves`** (30 s each, one cut): time shares per step as planned, joint rebuilds complete and are accepted (5,626 of 30,341 freed groups), incremental structures compared with their definition 3,451 times, 0 differences.

**Result W (26 Dec, about 03:57 UTC, 64 runs, 2.7 core h, all programs replayed): mark not met.** Mean 68.58 against 69.13, paired -0.55 (se 0.31); 16 of 64 at the best known length against 10 (20 needed).

| cut | control mean / shortest | W mean / shortest | W - control (se) | at best known: control, W |
|---|---|---|---|---|
| 0281 | 67.94 / 64 | 67.00 / 64 | -0.94 (0.72) | 1, 5 |
| 0318 | 68.19 / 63 | 67.75 / 64 | -0.44 (0.53) | 1, 1 |
| 0481 | 68.69 / 67 | 68.69 / 66 | 0.00 (0.56) | 4, 3 |
| 0765 | 71.69 / 69 | 70.88 / 67 | -0.81 (0.65) | 4, 7 |

* By the rule W does not go on to full puzzles by itself. The 95 % interval, -1.2 to +0.1, holds both the mark and no effect, so a gain of about half an instruction (half a doubling of time) is possible but not shown.
* W has the lower mean, so M1 runs with it. **Fixed before M1 runs:** M1 = `jp=0.3 wa=0.10 wb=0.75`, same seeds. The mark counts against the control, as set. Whether the joint rebuild itself does anything is read only from M1 minus W, since a pass against the control could come from W.
* `adoring-maxwell` repeats W with its 64 stored baseline runs (coordination session, 03:58 UTC): 128 pairs then. Nothing more on W here.

**Result M1 on top of W (26 Dec 04:37 UTC, 64 runs, 2.7 core h, all programs replayed): dropped.** Mean 69.22; minus control +0.09 (se 0.29); minus W, the effect of the move itself, **+0.64 (se 0.28), i.e. worse**. 6 of 64 at the best known length (control 10, W 16, mark 20).

| cut | M1 mean / shortest | minus W (se) | minus control (se) |
|---|---|---|---|
| 0281 | 68.00 / 65 | +1.00 (0.44) | +0.06 (0.51) |
| 0318 | 67.31 / 65 | -0.44 (0.52) | -0.88 (0.62) |
| 0481 | 68.81 / 66 | +0.12 (0.55) | +0.12 (0.55) |
| 0765 | 72.75 / 69 | +1.88 (0.62) | +1.06 (0.57) |

* The move works as built: per run about 173,000 freed groups, 48,000 made again completely, 32,000 accepted. It just does not lead lower.
* It costs time: with the same wall time and the same number of additions a run makes a third fewer rebuild calls (1.65 against 2.49 million). In the range where it is active the runs fall behind W (at step 10 74.7 against 72.3) and catch up only partly. Whether the lost single rebuilds or the joint ones themselves do the harm was not separated; one setting (`jp=0.3`) was tried.
* **Step 2 closed:** no move goes on to full puzzles. Total 10.3 core h (diagnosis 2.3, three sets of 64 runs 8.0). `bin/gcmoves` keeps both options, off by default.

## Growth with two lines (seed 235, plan written 26 Dec before the runs)

Asked for by the coordination session, 19:48 UTC. **Known:** growth (`grow` of `new-methods`; structured targets first, then groups of 4 random targets, four short runs at s = 5 per stage, the shortest goes on) is 4.50 shorter (se 1.57, 16 pairs, `relay-runs`) than one cooling at 1600 s on big mixed puzzles, but 5-13 % above the bank and with little scatter: all tries of a stage come from one program. **Question:** does keeping a second line alive help?

**Rule of the variant** (`grow/lines.py lines=2`):
1. First stage as in stock: four runs from scratch on the structured targets. The two shortest start the two lines.
2. Each stage: one random group of 4 targets joins, the same for all; two tries from each line, s = 5.
3. The line with the shorter best try leads (tie: the former leader). The other line survives with its own best try if that is at most 3 longer; otherwise the leader's second try takes its place.
4. The last cooling, all targets, s = 5, starts from the leader.

**Stock** (`lines=1`): the method of `relay-runs` (`grow/grow.py` of its branch), same draws and seeds; the first four runs have the same seeds in both arms. **Same in both:** 21 or so runs, time split 20 % first stage / 45 % stages / 35 % last cooling, engine `bin/gcstep`, 1600 s, one thread.
**Two changes, not one:** besides the two lines, all tries of a stage share one group; stock draws a group per try and so also selects lucky groups. Needed so that both lines have the same targets. If the result falls between the marks, stock with one group is the control that separates them.

**Runs:** seed 235, 0482 0173 0518 0386 0172 0998 0375 0915 (bank 167 163 170 169 145 174 179 162), both arms of a puzzle at the same time, 16 runs, 7.1 core h (`python3 grow/lines_run.py run`, `report`; log `grow/lines_log.jsonl`).
**Measure:** shortest final set, paired; programs separately. **Marks (coordination session):** 1.5 or more shorter = second seed; under 0.5 shorter = closed; between = second seed only if the ends are clearly more varied. "Clearly more varied" is fixed here as both of: the second line still alive after the last stage on its own in at least 4 of 8 puzzles, and the median share of helpers common to the two lines there at least 20 points below that of stock's best and second-best try.
**Power:** scatter 2.3 between seeds gives an error of about 1.1 for 8 pairs, so a true gain of 1.5 can be missed or faked.
**Expectation of this session:** between -1 and +1: each line gets only half of the tries, and the last cooling at s = 5 starts from one program either way.
**Checks before the start:** rows by md5; speed of this machine 44,700 50,000 50,700 39,800 additions per second (0849, 60 s, four at once); two 125 s trials per arm on 0849 (not a test puzzle) ran through with 21 runs each.
**Log:** started 19:54 UTC; container restart at about 20:32 UTC, four runs were finished (0482, 0173), four unfinished ones (0518, 0386) lost after 11 minutes and started again from the beginning at 20:33 with the same seed.

**Result (26 Dec 21:53 UTC, 16 of 16 runs, 7.1 core h plus 0.7 lost in the restart, all programs replayed): closed.** Two lines minus stock **+0.75** (se 1.10, 8 pairs), 3 shorter, 1 equal, 4 longer; sets and programs give the same numbers, every run found a 48-register program.

| puzzle | bank | stock | two lines | difference |
|---|---|---|---|---|
| 0482 | 167 | 175 | 176 | +1 |
| 0173 | 163 | 171 | 171 | 0 |
| 0518 | 170 | 181 | 180 | -1 |
| 0386 | 169 | 176 | 177 | +1 |
| 0172 | 145 | 153 | 149 | -4 |
| 0998 | 174 | 180 | 179 | -1 |
| 0375 | 179 | 189 | 193 | +4 |
| 0915 | 162 | 163 | 169 | +6 |

* Above the bank: stock 4.4 %, two lines 4.8 %. No new best.
* **The variant did what it should, it just did not help.** The second line survived the last stage on its own in 6 of 8 puzzles (in 4 it was never replaced), and the lines shared 17 % of the helpers there (median) against 42 % for stock's best and second-best try. So more variety between the lines, at the price of half the tries per line, gave no shorter programs.
* The last cooling (35 % of the time) shortened the program by 2.4 (stock) and 2.3 (two lines) on average, and by nothing in 3 and 4 of 8 puzzles.
* **What this does not say:** with an error of 1.1 a true gain of 1.5 is unlikely but not excluded (about 2 errors away), and the one group per stage is mixed in. Stock with one group was only to be run for a result between the marks, so it is not run.

## Second seed of growth on 12-digit mixed puzzles (seed 243, plan written 26 Dec before the runs)

Asked for by the coordination session, 21:54 UTC. **Known:** `dreamy-heisenberg` ran stock growth once (seed 233, 1600 s) on 12 mixed puzzles with 12-digit targets and got a new best from nothing, 0843 132 -> 130; the others ended 1 to 7 above the bank. **Question:** how much do further seeds bring, and should they go to the puzzles that ended close or to all?
**Runs:** the same 12, seed 243, stock (`grow/lines.py lines=1`, same method as `grow/grow.py`), `bin/gcstep`, 1600 s, one core each, 5.3 core h: `BANK=<bank of nifty-feynman> python3 grow/lines_run.py run 243 1605 "<ids>" 1`, evaluation `python3 grow/seeds.py`.
**Result per puzzle:** shortest valid 48-register program on all targets, the four tries of the last growth stage included. New bests go to `data/best.csv`, counted against today's bank (0843 130).
**Measure:** sd between the two seeds within a puzzle against sd between puzzles (program minus the bank before seed 233), and the mean of the new seed on the six puzzles that ended closest against the other six.
**Reading, before the runs:** if the six closest end at least 2 closer again, further seeds go to the close ones; if the difference is under 1, to all alike; between = undecided with 12 puzzles.
**Cautions known now:** two machines, which may differ in speed (that shifts all puzzles alike, not the scatter); the six closest were chosen by their luck too, so some falling back is certain; only 11 degrees of freedom.
**Expectation of this session:** mean about 3 above the bank, seed sd about 2-2.5, puzzle sd about 1.5; 0 or 1 new best.

**Result of the growth runs (26 Dec 23:15 UTC, 12 of 12, 5.3 core h, all programs replayed):**

| puzzle | bank before | seed 233 | seed 243 |
|---|---|---|---|
| 0843 | 132 | -2 | -2 |
| 0194 | 140 | +1 | **-1** |
| 0587 | 133 | +1 | +5 |
| 0140 | 146 | +2 | 0 |
| 0407 | 143 | +2 | +6 |
| 0530 | 142 | +3 | +2 |
| 0038 | 131 | +3 | +5 |
| 0158 | 136 | +5 | +6 |
| 0353 | 133 | +5 | +4 |
| 0861 | 141 | +5 | +1 |
| 0860 | 127 | +6 | +6 |
| 0415 | 138 | +7 | +6 |

* Both seeds average +3.17. **Sd between seeds within a puzzle 1.7, between puzzles 2.2**, correlation +0.63; about 63 % of the scatter belongs to the puzzle (90 % range 12-87 %, so loosely known).
* The six that ended closest with seed 233 end +1.67 with seed 243, the other six +4.67: **3.0 closer, over the mark of 2, so further seeds go to the close ones.**
* New against the bank before both seeds: 0843 130 (as seed 233) and 0194 139, which equals today's bank (reached at `dreamy-heisenberg` by polishing). Nothing below today's bank from growth alone.

**Polishing the ends (seed 250, asked for by the coordination session at 22:47 UTC, plan written before these runs):** `dreamy-heisenberg` polished its ends of seed 233 and got 0843 129 and 0194 139 (bank now 123,452). Same here: q8, `shi=5`, 2000 s, from the best program of each seed-243 run at most 6 above the bank, nearest first (`grow/polish.py`; engine `bin/gcstep` with an empty bank file; up to 6.7 core h).
**Question:** is a second growth seed worth as much as a new puzzle? Two numbers: (1) instructions below the bank *before* seed 233, where seed 233 made 4 on these twelve: tells whether the seeds are alike; (2) instructions below *today's* bank: what the second seed really adds.
**Reading, before the runs:** a new puzzle gave 4 / 12 = 0.33 instructions each. Second number 3 or more = a second seed is worth as much; 0 or 1 = new puzzles first; 2 = undecided. These are small counts: 4 against 1 can still be chance.
**Expectation:** first number 2-4, second 0-2. (Known when this was written: growth ends of 0843 130, 0140 146, 0158 142, 0415 144.)

**Result of the polishing (27 Dec 00:55 UTC, 12 of 12, 6.7 core h, all programs replayed): nothing below today's bank.**

| puzzle | bank before / now | growth 243 | polished | minus bank before: 243 / 233 | shared with the bank program |
|---|---|---|---|---|---|
| 0140 | 146 / 146 | 146 | 146 | 0 / +2 | 0 % |
| 0194 | 140 / 139 | 139 | 139 | -1 / -1 | 3 % |
| 0843 | 132 / 129 | 130 | 129 | -3 / -3 | 4 % |
| 0861 | 141 / 141 | 142 | 142 | +1 / +3 | 2 % |
| 0530 | 142 / 142 | 144 | 143 | +1 / +1 | 0 % |
| 0353 | 133 / 133 | 137 | 134 | +1 / +2 | 0 % |
| 0038 | 131 / 131 | 136 | 135 | +4 / +3 | 0 % |
| 0587 | 133 / 133 | 138 | 138 | +5 / 0 | 0 % |
| 0158 | 136 / 136 | 142 | 137 | +1 / 0 | 0 % |
| 0407 | 143 / 143 | 149 | 146 | +3 / 0 | 1 % |
| 0415 | 138 / 138 | 144 | 144 | +6 / not polished | 0 % |
| 0860 | 127 / 127 | 133 | 131 | +4 / +4 | 8 % |

* **(1) The seeds are alike:** 4 instructions below the bank before seed 233, exactly as seed 233, on the same two puzzles at the same lengths. Mean of the 11 pairs +1.45 against +1.00.
* **(2) What the second seed adds: 0 instructions in 12 core h (5.3 growth + 6.7 polishing). By the reading: new puzzles first.** The first pass over a puzzle takes what this method can reach there; the second mostly finds the same length again.
* Polishing shortened 7 of 12 ends, 1.3 on average; the ends 0140 0194 0861 0587 0415 did not move.
* **The equal ends are different programs:** 0140, 0194 and 0843 reach the bank length with 0-4 % of its helpers. Two independent routes to the same length are a hint, not a proof, that little is left on these puzzles for this engine.
* Growth ends stayed ordered: the six closest of seed 233 end closest here as well (above). Both findings together: if a second seed at all, then on close puzzles, but a new puzzle comes before it.
* Limits: 12 puzzles, and 0 against 4 is a small count.

## Does repeated reheating go on? (seeds 262 and 1262, plan written 27 Dec before the runs)

Asked for by the coordination session, 00:56 UTC. **Known:** all wins from growth came from one polishing of a fresh grown end. **Question:** does a second polishing of the polished end bring more?
**Runs:** the polished ends above that are within +1 of the bank: 0140 146, 0194 139, 0843 129, 0861 142, 0530 143, 0353 134, 0158 137. q8, `shi=5`, 2000 s, `bin/gcstep`, empty bank file, start = our own polished program (not the bank's); seed 262 on all seven, then seed 1262 on the first five from the same starts. 12 runs, 6.7 core h, `grow/repolish.py`. `dreamy-heisenberg` does the same with nine other ends (seed 257).
**Marks (coordination session), instructions below the bank of 123,441 over the 12 runs:** 2 or more = every polished end within +1 gets a second round everywhere; 1 = undecided; 0 = one polishing per end is enough. Counted per puzzle, best of its runs, so that the same win in both seeds counts once.
**Known weakness:** 0194, 0140 and 0861 did not move in the first polishing, so for them this is the same kind of run with another seed, not a further step.
**Expectation:** 0 or 1.

**Result (27 Dec 02:37 UTC, 12 of 12, 6.7 core h, all programs replayed): 0140 146 -> 142, a new best by 4; the mark of 2 is met, by one run.**

| puzzle | bank at the start | start | seed 262 | seed 1262 |
|---|---|---|---|---|
| 0140 | 146 | 146 | **142** | 146 (set 147) |
| 0194 | 139 | 139 | 139 | 139 (set 140) |
| 0843 | 129 | 129 | 129 | 129 (set 130) |
| 0861 | 141 | 142 | 142 (set 143) | 141 |
| 0530 | 142 | 143 | 142 | 143 |
| 0353 | 133 | 134 | 134 | - |
| 0158 | 136 | 137 | 137 (set 138) | - |

* 3 of 12 runs ended shorter than their start (0140 -4, 0861 -1, 0530 -1); the other two reach the bank with other programs (1-3 % shared). Mean set minus start -0.08.
* **The mark is met, but not broadly:** all 4 instructions come from one run; the same puzzle with seed 1262 gave 147. One puzzle of seven.
* **What the winning run did:** it kept 8 % of its start, so it is close to a new solution rather than a further step from the old one; the two others that got shorter kept 45-47 %, the runs that return their start have nothing shorter. So the gain seems to come from another draw at s = 5, not from reheating "going on". Then other seeds from the first grown end might do as well; that is not tested.
* **Correction:** above, equal ends by unrelated programs were called a hint that little is left on 0140, 0194 and 0843. For 0140 that was wrong by at least 4, and the bank has 0194 at 138 meanwhile. Equal lengths from different programs are no sign of a floor.

## Repeated draws at s = 5 (seeds 271, 1271, 2271, plan written 27 Dec before the runs)

Asked for by the coordination session, 02:38 UTC, after 19 second polishings (12 here, 7 by `dreamy-heisenberg`) gave 5 instructions in 10.6 core h, from two runs. **Question:** do several seeds from the same good program near the bank bring more, and do the wins come from runs that leave their start?
**Runs:** 0140 (142), 0843 (129), 0861 (141), 0530 (142), 0353 (134), 0158 (137) from our own shortest programs, 0194 from the 138 of the bank (a polished grown program of `dreamy-heisenberg`). q8, `shi=5`, 2000 s, `bin/gcstep`, empty bank file; one seed over all seven, then the next; 21 runs, 11.7 core h, about 3 h 20 min in two pieces (`grow/draws.py`).
**Rule for the start:** each run starts from the shortest program of its puzzle so far, so any run that ends shorter than its start replaces it for the later seeds.
**Marks (coordination session), instructions below the bank of 123,384:** 4 or more from at least 2 different puzzles = repeated draws become standard for all grown ends near the bank; 1-3, or one puzzle only = for idle cores; 0 = closed.
**Share kept of the start** = helpers of the start still in the engine's own best final set, so it is known for runs without a shorter program too. (The "100 %" in the tables above only meant that the start itself was returned.)
**The 24 runs done so far here, read this way (afterwards, so only a hint):**

| kept | runs | shorter than the start | instructions | mean set minus start |
|---|---|---|---|---|
| under 25 % | 6 | 3 | 11 | -1.67 |
| 25-60 % | 15 | 7 | 11 | -0.53 |
| 60 % and more | 3 | 0 | 0 | +0.67 |

It points the way expected, but half of these runs began 4-6 above the bank, where getting shorter is easier.
**Expectation:** 1-3 instructions.
**Log:** started 02:38 UTC; container restart soon after 03:45 UTC, eight runs were finished (0194 138 -> 137, new best), four just begun were lost. The session came back only at 08:22 UTC; the 13 open runs go on from there with the same seeds.

## One cooling of 12 hours per puzzle: long mixed puzzles, high value limit (seed 225)

Asked for by the coordination session, 26 Dec 07:24 UTC. Settings and small moves are closed; what is left is time.
**Runs:** 0788 0944 0403 0208, `shi=5`, 43,200 s each, one core per puzzle, 48 core h, start from `data/best.csv` on `claude/nifty-feynman-8p5dgv` (123,475); the start programs are stored in `data/long225_jobs.json`. Tools from `beautiful-tesla` (`tools/build_long.py`, `experiments/long_run.py`), own `tools/save_long.sh`; states in `data/long/`, pushed about every 50 minutes; pieces of under 2 h.
**Baseline, seed 164, same setting, 6000 s:**

| puzzle | bank = start | set length at 6000 s |
|---|---|---|
| 0788 | 200 | 200 |
| 0944 | 189 | 191 |
| 0403 | 202 | 202 |
| 0208 | 201 | 202 |

**Reading, before the runs, together with seed 224 of `adoring-maxwell` (0037 0345 0692 0917), instructions won over the bank for the eight:** 7 or more = all free machines and Kaggle slots; 4-6 = by price, under 10 core h per instruction; 0-3 = closed.
**Expectation:** 0.75 % per doubling and 2.85 doublings give about 4 shorter than the baseline, mean about 194.5 against a bank mean of 198, so 3 or more per puzzle if the slope holds. It was measured on shorter runs and has flattened before; I expect 1-2 per puzzle.
**Check of the tool here:** four 90 s runs, stopped at 50 s and continued, went on from the saved step and finished; the test files are removed.
**Log:** started 07:28 UTC; container restart at about 09:43 UTC, continued at 09:44 from the states of 09:41 (7,875 s), a few minutes lost. Second restart about 10:26 UTC, continued at 10:27 from the states of 10:25 (10,350 s).

**Result (26 Dec 19:47 UTC, 48 core h, all four finished their 43,200 s): 0 wins, 0 instructions.**

| puzzle | bank = start | set, 6000 s (seed 164) | set, 43,200 s | helpers of the start still used at the end |
|---|---|---|---|---|
| 0788 | 200 | 200 | 200 | 86-91 % |
| 0944 | 189 | 191 | 192 | 43-45 % |
| 0403 | 202 | 202 | 202 | 85-90 % |
| 0208 | 201 | 202 | 203 | 43-45 % |

* Mean set 199.25 against 198.75 at 6000 s: **0.5 longer with 7.2 times the time**; the slope of 0.75 % per doubling predicted about 4 shorter. My expectation (1-2 won per puzzle) was wrong as well.
* The best length of each run was reached early: 0788 (200) by 17,100 s, 0944 (192; 191 was seen at 17,100 s) by 23,850 s, 0208 (203) by 23,850 s, 0403 (202) by 37,350 s. The last hours changed almost nothing, and all copies end within 0-2 of each other.
* 0788 and 0403 stayed in the neighbourhood of the start: `shi=5` does not leave a 200-instruction bank program there. 0944 and 0208 left it and ended 2-3 above. So more time at this setting is spent in one area; a hotter start or a different start is a separate question that these runs do not answer.
* Caution: one run per puzzle, a different seed and possibly a different machine speed from seed 164.
* Replayed programs: 0944 192, 0208 204 (its 203 set has no 48-register program); 0788 and 0403 returned nothing shorter than the start. `data/best.csv` unchanged.
* **Together with seed 224 (0345 176 -> 175, exp 67 of `adoring-maxwell`): 1 instruction in eight runs, 96 core h. The reading 0-3 = closed applies.**

## More of the deep near-miss search? (cuts, seeds 100-115), written 26 Dec 04:45 UTC before both arms

**Question** (coordination session): with the deep search off above `s` = 1 the runs of `adoring-maxwell` got 3.83 worse (se 0.28, 64 pairs). Does more of it help? Two arms on the bench above, engine `bin/gcrelay`, same seeds as the control, 150 s, 2.7 core h each: **M=600** (candidates kept, now 200) and **t3 on** (kind 6). Running elsewhere: `rb=0.7`, `dmin=2`.
**Marks, fixed by the coordination session, each arm:** 0.8 shorter than the control = 20 targets; 0.4-0.8 = repeated on another machine; less = closed.

**Log per kind** (`tools/build_stat.py`, `moves/diagnosis/kinds.py`, 3 control runs of 150 s: 0281 0318 0765, seed 100). Kind 1 = up to 2 new values, 3 / 4 / 5 = near X with 1 / 2 / 3 values, 7 = y*d +- k and y/d. Per run, thousands; time in % of the band:

| `s` | | kind 1 | 3 | 4 | 5 | 7 | all else |
|---|---|---|---|---|---|---|---|
| 20-5 | calls / accepted | 67 / 35.9 | 26 / 1.9 | 26 / 6.0 | 20 / 2.8 | 26 / 5.3 | |
| | time % | 8.1 | 0.8 | 10.1 | 5.7 | 2.9 | 72.3 |
| 5-1 | calls / accepted | 137 / 53.2 | 66 / 5.8 | 66 / 14.0 | 51 / 4.2 | 66 / 5.9 | |
| | time % | 9.2 | 1.5 | 14.3 | 9.3 | 3.1 | 62.6 |
| 1-0.08 | calls / accepted | 231 / 58.7 | 133 / 12.1 | 133 / 24.4 | 104 / 3.3 | 133 / 8.8 | |
| | time % | 8.5 | 1.8 | 15.3 | 11.0 | 2.6 | 60.8 |

Of the plans that became the best of their call, the share by position in the kept list (nearest to X first): kind 4 90 % in the first tenth, 98 % in the first two; kind 5 73 %, 83 %, and about 1 % in each of the last four tenths. Lists are cut at the limit in 13 % (kind 4) and 67 % (kind 5) of the calls.

**Reading:** time, not the candidates kept. The far end of the list yields almost nothing, so M=600 mostly buys candidates that are rarely used. Kinds 4 and 5 take 16-26 % of the time and give 17-26 % of the accepted rebuilds; kind 7 gives the most per time among 4, 5 and 7 (about 2,000 accepted per 10^9 cycles against 750-1,100 and 200-600). If anything is built, a cheaper kind 4 and 5 is the candidate. The clock reads and the sorting of the lists cost these runs a little time.
**Strength of t3:** the source has no default other than off; the only value ever used is 2 (T1, a tie). At 2 it takes 0.3-0.4 % of the time and gives 80 accepted rebuilds per run (one run), too few to show in 64 pairs. Set to **t3=32**, about 5 % of the time. Its yield, 50-110 accepted per 10^9 cycles, is the lowest of all kinds.
**Expectation of this session:** both arms closed (less than 0.4 shorter), t3 rather slightly worse.
**Changed by the coordination session, 04:42 UTC (M=600 just started):** t3 is dropped on its yield, not run. In its place **rb=0.85** (share of the time in rebuilds, now 0.5), same seeds, same marks; `adoring-maxwell` runs rb=0.7. rb changes the ratio of additions to rebuilds, not the cost per rebuild, so accepted rebuilds per run are reported too.
Correction to "all else" above: with rb=0.5 half of the time goes to rebuild calls by design, so "all else" is about 50 % additions and removals and the rest, 11-22 %, the preparation of rebuilds (choice of the value, what it frees, the values left).
**Expectation for rb=0.85, before the run:** worse or no difference; T1 found nothing for rb 0.7 against 0.5 (-0.17 points, se 0.32-0.42), and with few additions the live set is renewed more slowly.

**Result M=600 (26 Dec 05:22 UTC, 64 runs, 2.7 core h, all programs replayed): closed.** Mean 69.11 against 69.13, paired -0.02 (se 0.32); 10 of 64 at the best known length, as the control. Per cut, minus control (se): 0281 +0.38 (0.44), 0318 +0.06 (0.92), 0481 -0.12 (0.51), 0765 -0.38 (0.60). Shortest 65 63 65 68.
Per run 395,000 searched and 229,000 accepted rebuilds against 455,000 and 266,000: the longer lists cost 13-14 % of the rebuilds and give nothing measurable for it. Fits the reading above. The interval, -0.7 to +0.6, still holds a gain in the 0.4-0.8 band. Summary script: `moves/arms.py`.

**Result rb=0.85 (26 Dec 06:02 UTC, 64 runs, 2.7 core h, all programs replayed): 0.4-0.8 band, to be repeated on another machine.** Mean 68.34 against 69.13, paired **-0.78** (se 0.30), just short of the 0.8 for 20 targets; 15 of 64 at the best known length against 10.

| cut | mean / shortest | minus control (se) |
|---|---|---|
| 0281 | 67.06 / 65 | -0.88 (0.44) |
| 0318 | 67.25 / 62 | -0.94 (0.81) |
| 0481 | 67.81 / 65 | -0.88 (0.52) |
| 0765 | 71.25 / 67 | -0.44 (0.63) |

* Per run 805,000 searched and 448,000 accepted rebuilds (control 455,000 and 266,000), 6.2 million additions against 23.0 million.
* **Read it with care.** `adoring-maxwell` got **+0.50** (se 0.29) for rb=0.7, the milder step in the same direction (its exp 66). Its repeat of W turned the -0.55 from here into +0.39 (pooled -0.08, se about 0.21): a result of this size from this bench has already failed once. This is also the best of four arms read against the same 64 control runs. A dose curve 0.5 / 0.7 / 0.85 of 0 / +0.5 / -0.8 would be odd.
* 0318 at 62 is a new shortest program for this cut (63 before), in `moves/runs.jsonl`.
* The expectation written before the run (worse or no difference) was not met here. Not repeated on this machine; the next step is the coordination session's.

**Repeat of rb=0.85, fixed 26 Dec 06:05 UTC before it runs** (coordination session; the other machine is taken until 18:40 UTC). Fresh runs on both sides, rb=0.85 and rb=0.5, both with `bin/gcpop`, the engine of the long runs; seeds 200-215, four cuts, 150 s, in turns of 4 seeds, the arm that goes first alternates (`moves/rb_repeat.sh`); 128 runs, 5.3 core h.
**Reading on the pooled 128 pairs** (seeds 100-115 and these): 0.5 or more shorter AND the new 64 pairs alone 0.3 or more shorter = 20 targets; otherwise closed. After that no further arms on this bench: more than ten have been read, and the best of ten looks good by chance.
Notes: the search code of `gcpop` and `gcrelay` is identical (only the printing at the end differs), so a difference in speed would be the machine's. `gcpop` prints no final sets: the length read is the shortest of its 8 final copies and its best shrink, the same measure as before, but the program it writes, which is replayed, can be longer; such runs are counted.
**Expectation of this session:** closed; about -0.2 in the new pairs.

**Result of the repeat (26 Dec 07:23 UTC, 128 runs, 5.3 core h, all programs replayed at the length read): rb=0.85 closed, both conditions missed.** New 64 pairs: 68.64 against 68.41, **+0.23** (se 0.31). Pooled 128 pairs: **-0.27** (se 0.22). At the best known length 11 of 64 against 21 for rb=0.5.

| cut | new pairs, minus rb=0.5 (se) | pooled 32 pairs (se) | shortest rb=0.5 / 0.85 |
|---|---|---|---|
| 0281 | +1.62 (0.61) | +0.38 (0.43) | 64 / 64 |
| 0318 | -1.19 (0.60) | -1.06 (0.50) | 66 / 62 |
| 0481 | +0.69 (0.51) | -0.09 (0.38) | 66 / 65 |
| 0765 | -0.19 (0.55) | -0.31 (0.41) | 69 / 69 |

Per run 479,000 accepted rebuilds against 291,000, additions 6.6 against 25.1 million: 65 % more accepted rebuilds do not make shorter programs. 0318 was shorter in both sets, but it is one of four cuts picked out afterwards, so it is not followed up. The equal split stays; no further arms on this bench. All arms since the diagnosis (W, M1, M=600, rb=0.85) are closed.

## Cooler and longer on independent puzzles (seed 129), written 25 Dec before any run

**Question** (coordination session): `shi=5`, 2000 s ended 2.9 above the start on average on 12 independent puzzles (seed 161, `gifted-mayer`; +1 +5 +6 +3 on these four). Does `shi=2.5` with 6000 s reach or beat the start?
**Runs.** 0004 0952 0585 0042, start = bank of `851c4ee` (123,496): 199 200 166 154. `shi=2.5` -> 0.08, n=8 k=2 seg=24 shr=0.03, 6000 s, seed 129, `bin/gcrelay`, one run each, 6.7 core h. `elegant-euler` runs 0902 0906 0664 0398 the same way.
**Reading, fixed by the coordination session, over all eight:** 3+ instructions = a notebook with 20 independent puzzles; 1-2 = undecided; 0 with final sets less than 1.0 above the start on average = one test with 20,000 s; 0 with more = independent puzzles rest for this engine for good.
Reported apart: best set, best program within 48 registers, share of the start's helpers kept. Temperature and time change together, so a difference to seed 161 cannot be put down to one of them.
Run it: `python3 cool25/cool25.py check`, `run`, `report`. Status: **finished 26 Dec: 0 wins in all eight, final sets 2.6 above the start = independent puzzles rest for this engine for good.**

**Result (4 of 4 runs valid, end programs replayed, 6.7 core h; 0 wins, `data/best.csv` unchanged).** The last four rows are seed 210 (`elegant-euler`, its commit `e9f9394`, 6.7 core h).

| puzzle | start | shortest set | shortest program in 48 registers | start's helpers kept | seed 161 (`shi=5`, 2000 s) |
|---|---|---|---|---|---|
| 0004 | 199 | 203 (+4) | 203 | .48 | +1 |
| 0952 | 200 | 203 (+3) | 203 | .79 | +5 |
| 0585 | 166 | 170 (+4) | 170 | .27 | +6 |
| 0042 | 154 | 154 (0) | 154 | .35 | +3 |
| 0902 | 199 | 203 (+4) | 203 | .58 | +2 |
| 0906 | 193 | 196 (+3) | 196 | .62-.66 | +4 |
| 0664 | 197 | 198 (+1) | 198 | .67 | +2 |
| 0398 | 194 | 196 (+2) | 196 | .60 | +3 |

* Shortest set minus start: these four +2.75 (standard error 0.95), all eight +2.6 (0.5); the limit for a longer test was under 1.0.
* Against seed 161 on the same eight: 0.6 lower (paired standard error 0.9), so no measurable gain from half the temperature and three times the time together.
* Registers are not the obstacle: the shortest set fits 48 registers in all eight.
* 0042 ended at the start's length with a different program (35 % of helpers shared, 3 of 9 copies at 154). Kept in `cool25/results.jsonl`.
* Limits: one seed per puzzle; 0 wins in 8 still allows a win rate of up to about 31 % (one-sided 95 %). The 20,000 s test was not run, as the rule says.

## Far starts for independent puzzles: can they be made? (seed 128, step A), written 25 Dec before any run

**Question** (coordination session): `shi=5` runs from programs almost unrelated to the bank win now and then on independent puzzles (seed 189, `adoring-maxwell`: 1 win in 4, 0989 74 -> 72). The stored supply is nearly used up; can a hot run turn a longer unrelated program into a new start?
**Runs.** Of 0033 0447 0552 0576 0660 0677 0687 0799 0813 0834 0837 those with a stored valid program sharing under 10 % with the bank of `5ef8f8c` (123,512), the shortest such one. One run each, `shi=10` (20 if the start is more than 15 above the bank), 2000 s, seed 128, else n=8 k=2 seg=24 slo=0.08 shr=0.03, `bin/gcrelay`, all copies kept; at most 6.1 core h.
**Usable** = a final copy within 3 of the bank that shares under 10 % with it.
**Reading, fixed by the coordination session:** 3+ usable = step B (`shi=5` from them) if `adoring-maxwell`'s 12 (seed 193) give a win; 2 = step B decides on that result; 0-1 = the supply cannot be made at this price. A win against the bank counts in any case.
**Supply found so far:** full git history of all branches and all final copies of this session's runs hold such a program only for 0576 (156, bank 150, share .025); none under 20 % for the other ten. The public program files are not in git and this session makes no Kaggle calls; asked the coordination session at 20:47 UTC. Fewer than 6 puzzles with a start in the end = "no supply", not "0 usable" (agreed 20:47 UTC). `elegant-euler` extracts the ten from its local public files (`data/far_starts_indep.json` on its branch).
Run it: `python3 far/far.py check`, `run`, `report`. Status: **finished 25 Dec 22:31 UTC: 1 of 10 usable = the supply cannot be made at this price.**
**Starts received (20:48 UTC) for all ten**, extracted by `elegant-euler` from public files of b05204047elias (8) and goodpjw2008 (0033, 0552), `far/starts.json`; bank -> start (share): 0033 197 -> 209 (.02), 0447 206 -> 214 (.05), 0552 204 -> 215 (.01), 0660 158 -> 165 (.00), 0677 209 -> 217 (.03), 0687 211 -> 219 (.03), 0799 215 -> 222 (.01), 0813 203 -> 209 (.04), 0834 200 -> 202 (.03), 0837 209 -> 218 (.02). So 11 of 11 have a start and all run at `shi=10`.
**Step B does not follow, whatever step A gives** (coordination session, 21:42 UTC): seed 193 (`adoring-maxwell`, 12 independent far starts) brought 0 wins. Step A runs to its end for the price per start and a possible win.
**Fixed before their runs:** the start of 0834 is itself within 3 of the bank and under 10 %, i.e. usable without any run. It is therefore counted separately: the reading (3+ / 2 / 0-1) uses the other ten.

**Result (11 of 11 runs valid, 6.2 core h; no win against the bank, `data/best.csv` unchanged).** Lengths relative to the bank:

| puzzle | bank | start | shortest end (set) | placed program | end's share with bank | usable |
|---|---|---|---|---|---|---|
| 0576 | 150 | +6 | +5 | +5 | .04 | no |
| 0660 | 158 | +7 | +2 | +2 | .01 | **yes** (7 of 9 copies) |
| 0033 | 197 | +12 | +14 | +14 | .01 | no |
| 0813 | 203 | +6 | +9 | +9 | .03 | no |
| 0552 | 204 | +11 | +9 | +11 | .01 | no |
| 0447 | 206 | +8 | +10 | +11 | .02 | no |
| 0677 | 209 | +8 | +12 | +13 | .03 | no |
| 0837 | 209 | +9 | +12 | +12 | .02 | no |
| 0687 | 211 | +8 | +11 | +12 | .02 | no |
| 0799 | 215 | +7 | +9 | +9 | .01 | no |
| 0834 (apart) | 200 | +2 | +6 | +6 | .04 | given usable, made worse |

* Price: 5.7 core h for one usable start (95 % interval of the rate 0.3-45 %, one seed).
* Staying far from the bank is easy (every end shares under 5 %); getting shorter is what fails. Of the nine puzzles near 200 long, eight ended longer than their start; only the two of 150-158 and 0552 got shorter sets. `shi=10` for 2000 s is too hot or too short for this length; which of the two was not tested.
* The one start made (0660, 160 against 158) is kept with all copies in `far/results.jsonl`.

## Chain: start from a different program of the same length (seed 127), written 25 Dec before any run

**Question** (coordination session): does `shi=5` win from a program that is as long as the bank's but shares few helpers with it? For: seed 178 (`beautiful-tesla`), 3 wins in 12, all three from starts sharing under 10 %, one of them structured (0615 100 -> 98).
**Runs.** Starts are end programs of seed 126 (`shi=20` from the bank), as long as the bank of `0e4c0da` (123,523) and, where several copies are, the one that shares least. Share of the bank program's helpers: 0752 .03, 0652 .05, 0761 .11, 0039 .03, 0199 .10, 0131 .09, 0467 .04; control 0723 .24. Fixed in `chain/starts.json`. `shi=5` -> 0.08, 2000 s, n=8 k=2 seg=24 shr=0.03, seed 127, `bin/gcrelay`, one run each, 4.5 core h.
**Reading, fixed by the coordination session:** 2+ instructions = the chain (`shi=20` or 10 to get away, `shi=5` from there) becomes the standard for structured puzzles; 1 = undecided, read with seeds 186/187 of `elegant-euler`; 0 = nothing left there for this engine.
**Predictions before the runs:** this session 0 instructions, coordination session 1-2.
Limits: one seed; no matched `shi=5` run from the bank program itself, so a win would not show whether the different start or the cooler second search did it.
Run it: `python3 chain/chain.py check`, `run`, `report`. Status: **finished 25 Dec 20:44 UTC: 1 instruction = undecided.**

**Result (8 of 8 runs valid, 4.5 core h): 1 win, 0131 87 -> 86 (in `data/best.csv` here).** To be read with seeds 186/187. This session's prediction (0) was wrong, the other one (1-2) right.

| puzzle | share of start with bank | start | shortest end | copies at the shortest (of 9) | end's share with bank |
|---|---|---|---|---|---|
| 0039 | .03 | 101 | 102 (+1) | 1 | .01 |
| 0752 | .03 | 87 | 88 (+1) | 4 | .10 |
| 0467 | .04 | 85 | 85 | 1 | .07 |
| 0652 | .05 | 87 | 87 | 5 | .02 |
| 0131 | .09 | 87 | **86** | 7 | .07 |
| 0199 | .10 | 88 | 88 | 7 | .03 |
| 0761 | .11 | 87 | 87 | 1 | .34 |
| 0723 (control) | .24 | 86 | 86 | 3 | .31 |

* 1 of 7 far starts, 95 % interval 0.4-58 %; the control 0 of 1 says nothing by itself. The three starts that share least did not win.
* Cost: 4.5 core h for the instruction, 11.1 with the runs of seed 126 that made the starts.
* `shi=5` does not stay near its start here: 2-24 % of the far starts' helpers are kept (control 55 %). So "a different start" may simply be one more independent try; without `shi=5` runs from the bank program itself this stays open.

## Uncovered structured puzzles (seed 126), written 25 Dec before any run

**Question** (coordination session): do structured puzzles that never had a valid run of 1500 s or more pay at ratio 1.11-1.15? For: 5 wins, 9 instructions in 20 long runs at 1.075 or more, but on puzzles already chosen. Against: seed 143, 12 other uncovered ones, 0.
**Runs.** 0138 0752 0652 0188 0723 0761 0543 0039 0199 0131 0467 0187, 85-101 long, start = bank of `28cb1c4` (123,530). `shi=20` -> 0.08, n=8 k=2 seg=24 shr=0.03, 2000 s, seed 126, one run each, 6.7 core h, engine `bin/gcrelay`.
**Reading, fixed by the coordination session:** 4+ instructions = the next 24 by ratio; 2-3 = the next 12; 0-1 = uncovered structured puzzles stay closed for good.
Run it: `python3 structured/structured.py check`, `run`, `report`. Status: **finished 25 Dec 19:36 UTC: 0 instructions, so uncovered structured puzzles stay closed.**

**Result (12 of 12 runs valid, 6.7 core h): 0 wins, 0 instructions; `data/best.csv` unchanged.** Shortest end minus start: 0 on eight (0752 0652 0723 0761 0039 0199 0131 0467), +1 on four (0138 0188 0543 0187); mean +0.33 (se 0.14). Every shortest set was placed at full length.

* 95 % interval of the win rate 0-26 %; with the 12 of seed 143 (also 0, counted by the coordination session) 0-14 %.
* The eight ties are mostly other programs, not the start again: they share 3-15 % of the start's helpers (0723: 27 %). Reaching the same length from almost nothing in common suggests that little is left here for this search; it does not prove that nothing shorter exists.
* So the high ratio (1.115-1.148) did not mean room on these short structured puzzles.

## Low limit: do mixed puzzles with a low `value_limit` pay at ratio 1.04-1.07? (seed 177), written 25 Dec before any run

**Question** (coordination session): low-limit mixed puzzles brought nearly all hot wins at 180-219 instructions (15 wins in 32 runs against 5 in 123). Does that hold at a lower ratio of bank to `random_thr`?
**Runs.** Mixed 0622 0582 0148 0257, limit about 1e15-3e15, start = bank of `9c3151b` (123,546): 151 152 154 162, ratio now 1.061 1.061 1.059 1.044. `shi=5` -> 0.08, n=8 k=2 seg=24 shr=0.03, 6000 s, seed 177, one run each, 6.7-6.9 core h. `bin/gcrelay`: same search as `gcpop`, also prints every final copy.
0257 had three long hot runs before (3 instructions saved), the other three none.
**Reading, fixed by the coordination session, over these 4 and the 4 of seed 173 (`gifted-mayer`: 0965 0287 0293 0349):** 4+ instructions = the other low-limit mixed puzzles get one `shi=5` run each; 2-3 = undecided; 0-1 = the limit alone is not enough, the ratio still decides.
Run it: `python3 lowlimit/lowlimit.py check`, `run`, `report`. Status: **finished 25 Dec 17:53 UTC: 2 instructions here, 8 with seed 173, so the mark of 4+ is met.** (Rows md5 and replays checked.)

**Result (4 of 4 runs valid, 6.7 core h): 1 win, 0257 162 -> 160 (in `data/best.csv` here).** With seed 173: 4 wins, 8 instructions in 8 runs, 13.4 core h, 1.7 core h per instruction. By start length:

| puzzle | seed | start | shortest end | ratio | start values |
|---|---|---|---|---|---|
| 0622 | 177 | 151 | 155 (+4) | 1.061 | 5 |
| 0582 | 177 | 152 | 156 (+4) | 1.061 | 5 |
| 0148 | 177 | 154 | 158 (+4) | 1.059 | 4 |
| 0349 | 173 | 157 | 162 (+5) | 1.051 | 5 |
| 0257 | 177 | 162 | **160 (-2)** | 1.044 | 2 |
| 0287 | 173 | 171 | **169 (-2)** | 1.055 | 2 |
| 0293 | 173 | 171 | **170 (-1)** | 1.050 | 2 |
| 0965 | 173 | 174 | **171 (-3)** | 1.068 | 2 |

* **The eight split cleanly, but not by limit or ratio:** all wins have 2 start values and 162 or more instructions, all misses 4-5 start values and 157 or fewer. Found after the fact (Fisher p 0.03, two-sided), and the two explanations cannot be told apart here.
* Check on older data (valid mixed runs of 1500 s or more in `data/hot_runs_valid.csv`, these eight puzzles left out): win runs 23 % with 2 start values (101 runs), 15 % with 3 (149), 12 % with 4-5 (185); puzzles won at least once 13 of 33, 11 of 51, 11 of 68. Same direction, much weaker: instructions per run differ little at 160-179 long (0.36 / 0.31 / 0.31), and first long runs at 140-179 show no advantage (2 of 11, 2 of 18, 4 of 20). A hint for the order of the puzzles, no rule. **It did not hold on fresh runs** (seed 183, `gifted-mayer`): 0 of 2 won with 2 start values, 2 of 2 with 3 or 4.
* The three misses here end exactly 4 above the bank, with most copies within 0-2 of each other: not near misses.
**Independent puzzles: a low limit shows no sign of paying** (counted by the coordination session, all 247 limits): limit and length cannot be separated, about 1e12 = 69-172 long (87 puzzles), 1e15 = 189-218 (73), 1e17-1e18 = 224-264 (60), the rest short; valid hot runs of 1500 s or more: 2 wins in 54 runs (40 puzzles), 0 in 4, 0 in 8.

## Oracle test: is it the choice of the region or the search inside it? (seed 125), written 25 Dec before any run that counts

**Question** (from the coordination session): `shi=20/10/4` and the leash (`meta-analysis`, 0 of 12) do not reach the shorter known programs of independent puzzles. If we tell the engine which helpers may stay, does it find a shorter program?
**Not done before:** T4b (`beautiful-tesla`, 0 of 48) froze a region chosen as a group of targets plus the helpers only they use, not taken from a known solution. E19 (`brave-euler`) smoke-tested such an oracle on 2 puzzles for 12 s only, with a freeze that leaked.
**The premise needs a correction:** old and known program share about 80 % only on some puzzles. Share of the old helpers also in today's program: 0799 .84, 0837 .79, 0033 .78, 0447 .78, 0677 .74, 0098 .72, 0576 .71 | 0215 .46, 0628 .43, 0083 .38, 0875 .28, 0411 .03.
The changed part is not one region: on the first seven 29-47 helpers in 7-19 separate pieces (largest 7-22; still several if pieces are also joined through targets), below 15-32 of the 28-32 targets, used directly by 9-14.
**Puzzles.** One rule for all: share 50-95 %. So 0083 0215 0411 0628 0875 are replaced by the first five that meet it in the order drawn with seed 125 from the other 30 of the pool (`oracle/oracle.py order`): 0552 0660 0687 0834 0813 0104 0839 0526 0647 0036 ... Fixed in `oracle/puzzles.json` before any run.
**Runs.** Start = old program (`047866e`), known = today's bank (`b1a61f7`). K = helpers in both. K and the targets are frozen while cooling (cannot be removed; free again in the measuring and the final clean-up), everything else is free, also to add. 2000 s, `shi=20` -> 0.08, seed 125, else as before; 12 runs, 6.7 core h.
The engine gets the old program and the list of old helpers outside K, nothing from the shorter program; its `--best` file holds the old programs.
**Engine** `bin/gcoracle` (`tools/build_oracle.py`). In the existing freeze a frozen value was never the root of a rebuild move, all targets included, so no target could be re-derived by a rebuild (only by single additions and removals). T4b ran that way too. Now it may be the root; removal stays blocked.
Check, 0875 and 0215 (not in the test), 35 s, 2 seeds: no frozen value lost in either version; final sets 152 152 151 154 before, 153 152 153 154 after, so the change shows no effect at this length and gives no reason to doubt T4b's result.
**Every run asserts:** start length, region set as listed, no frozen value lost.
**Reading, fixed now** (runs whose replayed 48-register program is shorter than the old one): 6 or more of 12 = the search is able, choosing the region is the problem; 0-2 = even with the right region the engine does not find it, moves or energy are the problem; 3-5 = in between, reported by size of the changed part.
Shorter sets that do not fit are listed separately. Also reported: how much of the old part comes back, how many of the known new helpers are found.
**Limits, known beforehand:** only puzzles whose shorter program is near the old one; one seed; 0-2 does not separate weak moves from too little time (2000 s); a list of 30-50 single helpers is more than a rule for choosing regions could give, so 6+ would be an upper bound.
Wins only rediscover known lengths unless below today's bank. Status: **finished 25 Dec, 3 of 12 = in between.** Replacements taken: 0552 0660 0687 0834 0813 (share .66-.81; the first five drawn all qualified). All 12: 29-55 helpers change, in 7-20 pieces.
Added before the start, as asked: the shortest pruned copy after each of the 24 equal time steps. Caution: temperature falls along with time, so a curve that is still falling at the end does not prove that a longer run would get shorter; a curve that is flat over the last, cold steps only shows that the cold end is frozen.

**Result (12 of 12 runs valid, 6.7 core h): 3 of 12 beat the old program, the middle case of the reading above.** The three wins (0447, 0576, 0660) equal today's bank; nothing is below it, `data/best.csv` unchanged. By size of the changed part:

| puzzle | old / known | end | helpers to change (pieces) | old ones that came back | known new ones found | new ones in neither program |
|---|---|---|---|---|---|---|
| 0799 | 216 / 215 | 216 | 29 (16) | 12 | 3 of 28 | 14 |
| 0813 | 205 / 203 | 206 | 33 (14) | 6 | 2 of 31 | 26 |
| 0576 | 151 / 150 | **150** | 36 (19) | 5 | 24 of 35 | 6 |
| 0834 | 201 / 200 | 203 | 36 (20) | 5 | 7 of 35 | 26 |
| 0837 | 210 / 209 | 212 | 37 (17) | 5 | 2 of 36 | 32 |
| 0033 | 199 / 197 | 201 | 38 (7) | 3 | 4 of 36 | 33 |
| 0447 | 207 / 206 | **206** | 38 (14) | 2 | 17 of 37 | 18 |
| 0098 | 173 / 172 | 173 | 39 (9) | 29 | 4 of 38 | 6 |
| 0660 | 159 / 158 | **158** | 44 (19) | 12 | 9 of 43 | 22 |
| 0677 | 210 / 209 | 214 | 47 (18) | 10 | 15 of 46 | 26 |
| 0687 | 212 / 211 | 212 | 54 (18) | 5 | 20 of 53 | 30 |
| 0552 | 206 / 204 | 206 | 55 (19) | 5 | 20 of 53 | 30 |

* 95 % interval of the win rate 5-57 %: one seed on 12 puzzles does not exclude either of the outer readings.
* End minus old +0.67 (se 0.45), end minus known +1.92 (se 0.48). The known length was reachable in every run with the frozen helpers in place, and 9 of 12 missed it, 5 of them ending above their own start. So a correct region alone is not enough within 2000 s.
* No visible trend with size: the wins have 36, 38 and 44 helpers to change, the four smallest and four largest cases contain 1 and 1 win. All wins are on puzzles with 1 known instruction of room (3 of 9); 0 of 3 with 2.
* Registers played no part: every shortest set was placed at full length, no shorter set was left over.
* Shortest copy over time: of the 9 misses, 7 did not change in the last quarter of the run; 0098 and 0834 only moved by 1 back and forth. No miss was still falling. As cooling and time go together, this shows runs frozen at the end, not that a slower cooling would fail.
* On the 7 puzzles shared with the test below, the ends are 1.14 shorter than with `shi=4` without a region (se 0.88): not a clear difference, and start temperature, seed and freeze all differ.
* An upper bound, and only for puzzles whose shorter program is near (66-84 % of the helpers shared): the region was read off the solution. No case for building a rule that chooses regions on this evidence. Seeds 126-135 unused.

## Independent puzzles: does a cooler start work? (branch `claude/independent-puzzles`, seeds 124-135), written 25 Dec before any run

**Question.** Hot runs (`shi=20`) replace about 85 % of the helpers and end well above the best program on independent puzzles. Does `shi=10` or `shi=4` do better? E17 (`brave-euler`, 0 of 36) used plain cooling, `shi` 0.3 / 1 / 4, only 600 s, no population.
**Puzzles.** Independent, old program (commit `047866e`, 124,127) 150-220 long, a shorter *public* program found since (`data/improvements.csv` of the meta-analysis): 42 puzzles, order drawn with fixed seed 124, first 12 taken
(old / best public / today's bank 123,580): 0033 199/197/197, 0083 163/160/160, 0098 173/172/172, 0215 150/149/149, 0411 164/163/160, 0447 207/206/206, 0576 151/150/150, 0628 196/194/194, 0677 210/209/209, 0799 216/215/215, 0837 210/209/209, 0875 151/150/150.
Known room is only 1 instruction on 8 of the 12, so a miss does not show that nothing shorter exists nearby.
**Runs.** Start = OLD program. Arms `shi=10` and `shi=4`, one run each per puzzle, seed 124 in both, 24 runs. n=8 k=2 seg=24 slo=0.08 shr=0.03, 2000 s cooling, one thread, at most 4 at a time; plus at most 16 s placing and 75 s repair: at most 13.9 core h.
Engine `bin/gcrelay` (`tools/build_relay.py`) = `gcpop` with the same search that also prints every final copy; `gcpop` would write the last copy, not the shortest.
**Recorded** in `indep/results.jsonl`, committed and pushed after every run: shortest final set, all final set sizes, shortest program that replays within 48 registers, share of the start's helpers kept (no starts, no targets), core hours, start and end program.
**Checks.** Replay of old and today's program before every batch; start length also read from the engine's own output of every run.
**Pass marks, per arm.** 3 or more of 12 runs with a replayed 48-register program shorter than the old one = pass; 2 = undecided, one repeat of that arm on the same puzzles with seed 125; 0-1 = dropped. A shorter set that does not fit is reported but is no win.
Also reported: paired difference of the arms (set size, standard error) and distance to today's bank. If an arm passes: proposal of list and hours to the coordination session, no production without its answer.
**Run it:** `python3 indep/indep.py check`, `run 124 4` (batches of 4 runs, about 35 min), `report`. Status: **finished 25 Dec 13:19 UTC, both arms dropped by the rule above.** (12 rows from the coordination session, md5 and replays checked; local only.)

**Result (24 runs, 13.4 core h, no failed run; nothing below today's bank, `data/best.csv` unchanged).** Final set minus old program per puzzle, share of the start's helpers kept in brackets:

| puzzle | old / today | `shi=10` | `shi=4` |
|---|---|---|---|
| 0033 | 199 / 197 | +3 (0.55) | +2 (0.65) |
| 0083 | 163 / 160 | +6 (0.07) | +4 (0.34) |
| 0098 | 173 / 172 | +1 (0.52) | 0 (0.92) |
| 0215 | 150 / 149 | +2 (0.05) | +1 (0.48) |
| 0411 | 164 / 160 | +3 (0.38) | 0 (0.56) |
| 0447 | 207 / 206 | +4 (0.49), program +5 | +2 (0.73) |
| 0576 | 151 / 150 | +2 (0.15) | +1 (0.41) |
| 0628 | 196 / 194 | +3 (0.38) | +4 (0.55) |
| 0677 | 210 / 209 | +9 (0.37), program +10 | +1 (0.72) |
| 0799 | 216 / 215 | +6 (0.58) | +2 (0.73) |
| 0837 | 210 / 209 | +5 (0.65) | +6 (0.61) |
| 0875 | 151 / 150 | +1 (0.02) | **-1** (0.37) |
| mean (se) | | +3.75 (0.69) | +1.83 (0.58) |
| to today's bank | | +5.33 | +3.42 |
| mean kept | | 0.35 | 0.59 |
| **beat old** | | **0 of 12** | **1 of 12** (0875 -> 150, equal to today) |

* 95 % interval of the win rate: 0-26 % for `shi=10`, 0.2-38 % for `shi=4`. One seed per puzzle, and only 1 instruction of known room on 8 of 12.
* `shi=4` ends 1.92 shorter than `shi=10` (se 0.69, median 1.5, shorter on 10 of 12). It also stays closer to its start, so this may be less damage rather than better search: no run found more than the known length.
* Registers are not the obstacle: every set of `shi=4` was placed at full length; on `shi=10` two shortest sets (0447, 0677) did not fit, both still 4 and 9 above the old program.
* `shi=20` was not run on these puzzles, so the gain over the usual start is not measured.
* Baseline without a leash for the leashed search: `shi=4` keeps 59 % (0.34-0.92) and wins 1 of 12 in 6.7 core h. Seeds 125-135 unused.

## State on 23 Dec: read this first (supersedes the recommendations below)

* Re-downloading the public files took the bank from 124,132 to 123,877. Refresh `ozertuu/santa-2026-sota-portfolio-programs` regularly.
* **Exp 26: the public slow-cooling engine was under-tested.** With AVX-512 and 120 s (exp 24a used 25 s), 9 of 12 puzzles below
  3.9 instr/target ended 0-2 above the record from rough starts (the others +5, +11, +16; four harder puzzles +10 to +36). One seed each. From our bank, shi = 0.3-1 leaves the basin
  (about 33-90 % of the helper values survive) and returns within 0-2 after 55 s. PGO / -march=native builds are not faster.
* **Production:** `tools/campaign.py` (needs `bin/gcg`, built from the engine dataset with `-O3 -march=x86-64-v4 -std=c++20 -pthread`).
  Every result is replayed by the referee; yields per arm are logged in `runs/campaign.csv`.
* **Exp 26b: easy puzzles look saturated.** 12 campaign runs below 3.9 instr/target (shi 0.3 / 1, 240-720 s, from the bank): 0 gains,
  final states 0-2 longer than the bank. Next: gentler reheats (shi 0.03-0.3) on puzzles with >= 3.9 instr/target.
* **Exp 26c: random hard puzzles, also 0 gains.** 24 runs on puzzles >= 3.9 instr/target (shi 0.03 / 0.1 / 0.3, 60-280 s): final states 0-5
  longer than the bank, 3 end states did not fit 48 registers. Next: 500 s runs on the 53 puzzles with a published shorter length (75 instr).
* **Exp 26d: long pass on the puzzles with a published shorter length.** 64 runs on 53 puzzles (mostly 450 s, shi 0.1 / 0.3 / 1):
  **1 gain (scored_0273 166 -> 165, the first from our own search)**, 4 ties, the other scheduled ends 1-10 longer, 20 end states without a
  48-register order (their size was not logged; the driver now logs it). About 1 instruction per 7 core-hours.
* **Exp 28: joint repair does not help annealer end states either; dropped.** `experiments/end_repair.py`: tails of 15 / 30 / 45 instructions of 24
  end states (from 120 s reheats, mostly 0-6 above the bank) decoded jointly (depth 5, 500 trees per target): **0 of 72 shorter**, 33 equal, 39 longer. The search
  moves of the engine already leave tails that this decoder cannot improve, so "joint repair inside slow cooling" (step 1 below) is not worth
  building in this form. Not tested: tails > 45, depth 6, choosing related targets instead of the last ones.
* **Exp 28b: the 48-register limit hides no gains so far.** In 38 reheats (shi 0.3, 120 s, 0 gains), 9 end states had no 48-register order; their
  value sets were 0-7 larger than the bank, none smaller.
* **All session branches merged on 23 Dec 14:20 UTC (bank 123,859).** Best lead in them: hot population cooling (exp 39/40), 5 wins / 7 instructions
  in 20 core hours on puzzles up to 140. It is compute-bound, so it goes to Kaggle.
* **Kaggle wave 1** (`tools/kaggle_run.py` push / status / fetch, job lists `tools/kaggle_plan.py`; private CPU notebooks, everything embedded):
  * **Result of `k3-time` / `k4-pop` (8 hard puzzles, 18,000 s = ~8300 s here; excess over today's bank): longer runs do get shorter, at the known slow rate, and pay badly.** p8 2400 s here: 2.96 / 3.19 % (two seeds); q8 18,000 s: **1.73 %**; q32: 2.29 % (tie with q8: 0054 is +10, the rest -2 in sum). About 0.75 points per doubling of time, as before. Yield: 1 instruction (0275 132 -> **131**, q32) and 2 ties in 80 Kaggle core-h, against ~4.6 core-h per instruction for 40 min runs over many mixed puzzles (these 8 had been worked on much more, so the comparison is unfair to the long runs). **Decision: many 40 min runs with new seeds on mixed puzzles below 160, no more 5 h runs.** No T4 program: 4x more copies brought nothing, and this walk (branches, hash lookups, per-copy state) suits a GPU badly.
  * **Started 02:18 UTC, 24 Dec, done by about 12:45 UTC:** `santa26-k7-mixrest` (seed 21, the 56 mixed puzzles left of T3) and `santa26-k8-mix3` (seed 22, first 60 of the T3 list). Local cores continue with seed 23 (`runs/kjobs/mixed4.json`) after batch 2.
  * **Kaggle slots, agreed with `adoring-maxwell` (24 Dec, 08:15 UTC):** its user-approved sweep (`santa-pop-b-1`, `santa-pop-bs-1..4` structured 90-139, `santa-pop-bm-1..2` mixed 90-159, all seed 7) takes the slots our k-runs free. **We push no new notebooks until it is through**; mixed passes with other seeds continue on our local cores.
  * **Split of puzzles (coordination session, 24 Dec 08:21 UTC):** independent below 180 belong to `elegant-euler` (G19); structured to `adoring-maxwell`; mixed 90-159 to us. Seeds taken there: 5, 7 (`adoring-maxwell`), 21-23 (us), 24 (`quirky-shannon`); **our next seed is 25**.
  * **Started 22:56 UTC, 23 Dec (all q8; about 8.5-11.5 h, done by about 10:30 UTC, 24 Dec):** `santa26-k5-long` (6 mixed + 6 independent of 180+, 11,400 s each), `santa26-k6-longmix` (32 mixed of 180+, 4800 s), `santa26-k1-ind` (24 independent below 180, 4800 s; the first 8 of the list run locally). All 5 CPU slots are now in use. Fetch: `python3 tools/kaggle_run.py fetch NAME`.
  * **Finished 24 Dec (started 14:35 UTC, 23 Dec):** `santa26-k3-time` (q8, 8 hard puzzles of exp 39, 18,000 s each: does the excess keep falling with time?) and
    `santa26-k4-pop` (same puzzles and time, 32 replicas instead of 8).
  * **Waiting for a free slot:** `k5-long` (6 mixed + 6 independent of 180+, 11,400 s), `k6-longmix` (32 mixed of 180+, 4800 s), `k1-ind` (32 independent below 180, 4800 s).
    The mixed puzzles of 90-179 belong to exp 42 of the sister session (`santa-pop-a-1..3`), do not repeat them.
  * **Limits:** 5 CPU batch sessions at once for the whole account (all our sessions share them), 4 threads each. The CPU seen (AMD EPYC 7B12, no AVX-512) makes 0.39-0.56 x
    (mean 0.46) as many moves per second as our cloud cores in 4 paired jobs, so 18,000 s there is about 8,000 s here, and exp 42's 2400 s about 1,100 s.
* **Exp T1 (running since 15:00 UTC, 23 Dec): factorial screen of 15 engine settings at once** (`experiments/factorial.py`, `tools/build_tune.py` -> `bin/gct`). Each 160 s run
  * *Stage 1 (167 runs, residual sd 2.5 pp, se 0.5-0.65 per effect, in points of the bank length, + = worse):* clearly bad: `h=0` +2.4 (4.9 se), `wsel=-1` +2.1 (3.6 se). `shi=20` +1.6 (2.6 se; 1 in 23 effects at 2 se is expected by chance, and this is for single 160 s runs, not for population cooling). Everything else is inside the noise, best guesses `g=0.3` -0.7, `pw=1.5` -0.5, `rb=0.7` -0.45, `dneu=0.3` -0.3. The two new knobs `upm`, `f2p` do not help. No large win is hidden in these settings.
  * *Stage 2 (175 more runs on shi, M, rb, dneu, g, pw; pooled fit of 342 runs, se 0.32-0.42):* **every hint of stage 1 vanished**: g=0.3 -0.16, pw=1.5 +0.19, dneu=0.3 +0.39, shi 10 -0.29, M 200 -0.06, rb 0.7 against 0.5 -0.17. Still bad: `h=0` +2.35, `wsel=-1` +1.67. **The current defaults (h=1, wsel=0, rb=0.5, M=200) stand; tuning this engine is worth less than about 0.7 pp per setting in 160 s runs.** No paired confirmation needed. Log: `experiments/factorial_log.jsonl`. Not covered: whether settings matter differently in runs of an hour.
* **Exp T2 (23 Dec, 40 runs of 1200 s, 12 puzzles with a bank of 126-163, 13.3 core-h): population cooling ties with plain cooling** (`experiments/popscreen.py`). Copying (n 3/8/16) against plain: **+0.20 pp (se 0.55)**, the same answer as B6 (+0.41, se 0.45). No parameter (n, copied share, seg, shi, slo) stands out; largest is seg=48 +1.4 (se 0.84). Mean excess over the bank 3.5 %, no win, no tie, best run 1 above (0012). So the six wins of exp 39/40 came from long hot cooling on many puzzles, not from the copying. q8 stays, since nothing is better. Together with T1 and exp 43 (growing the target set: a tie at full size): **no search variant tried beats plain hot cooling; only fresh puzzles and more hours are left as levers for this engine.**
  * First 8 independent puzzles of `k1-ind`, run here (3300 s each, about 2 h of Kaggle time per run): **no win**, 2-7 above the bank (bank 154-172), 7.3 core-h.
* **Bank 123,811 (23 Dec, 23:57 UTC):** merged `adoring-maxwell`'s 43 instructions: 15 from its Kaggle sweep (exp 42: 144 mixed puzzles, 96 core-h) and 28 from the public file of 22:47 UTC. Its yield table: mixed 90-159 costs ~4.6 Kaggle core-h per instruction, 160-179 ~32. That predicts little from `k6-longmix` (180+).
* **Exp T3 (running since 23:58 UTC): second pass, seed 21, over the 96 mixed puzzles with a bank of 90-159, on the local cores** (`popscreen.py jobs runs/kjobs/mixed2.json 20`, 1300 s here = about 2400-2800 s on Kaggle; 20 puzzles per 2 h, about 9 h in total). Question: does a second seed pay as much as the first (14 instructions in 96 runs)?
  * **How to run this list with another seed** (list: `data/mixed_t3.json`, 96 puzzles in the order seed 25 uses; seeds 21 and 23 used nearly the same order). Engine: download `https://www.kaggle.com/api/v1/datasets/download/fleongg/santa-2026-slow-cooling-engine-and-programs` (Apache 2.0), unpack to `data/raw/santa-2026-slow-cooling-engine-and-programs`, symlink `data/raw/slow-cooling` to it, then `python3 tools/build_drift.py data/raw/slow-cooling/engine gcpop` -> `bin/gcpop` (needs `data/puzzles.csv` too; on a CPU without AVX-512 set `MARCH=x86-64-v3`).
    Make the queue once: `mkdir -p runs/kjobs; python3 -c "import json; json.dump([dict(j, seed=SEED) for j in json.load(open('data/mixed_t3.json'))], open('runs/kjobs/mine.json','w'))"`. Then repeat `python3 experiments/popscreen.py jobs runs/kjobs/mine.json 20`: takes the next 20 puzzles off the queue, 4 processes of one thread, 1300 s each (about 1 h 50 min per 20), q8 = `shi=20 slo=0.08 plan=7 seg=24 n=8 k=2`, hot start from the bank program, wins replayed and written to `data/best.csv`, log `runs/popjobs.jsonl`.
  * Batch 1 (20 puzzles, 7.2 core-h here): 3 wins / 4 instructions: 0861 143 -> 141, 0935 153 -> 152, 0903 137 -> 136. Batch 2 running since 02:00 UTC. `kaggle_run.py` now waits as long as Kaggle's Retry-After asks and stops on an error instead of reporting an empty file list.
  * Batch 2 (20 puzzles): 2 wins / 4 instructions: 0608 133 -> 131, 0609 135 -> 133. **Seed 21 so far: 5 wins, 8 instructions in 40 runs, 14.5 core-h here = 1.8 core-h per instruction** (~4 on Kaggle; seed 5: 4.6). No sign yet that the yield falls. The other 56 are on Kaggle (`k7-mixrest`); seed 23 runs here since 03:37 UTC. Bank with exp 41b of `adoring-maxwell` (3 on structured puzzles): **123,799**.
  * **Seed 23, first 20 puzzles (highest headroom, already run with seeds 5 and 21): 5 wins, 6 instructions in 7.2 core-h = 1.2 core-h each**: 0935 151, 0854 147, 0442 157, 0530 144, 0415 139. Seeds 21 + 23 here: 10 wins, 14 instructions in 60 runs, 21.7 core-h (1.55 each). **The yield does not fall over three seeds.** Batch 2 running since 05:26 UTC. Bank with exp 41c of `adoring-maxwell` (structured 0528, 0879): **123,790**.
  * Seed 23 batch 2 (next 20 puzzles): 2 wins, 2 instructions: 0934 129, 0105 135. **Seed 23 so far 7 wins / 8 instructions in 40 runs, seed 21 on the same 40 puzzles 5 / 8; together 16 instructions in 29 core-h here = 1.8 each.** Batch 3 running since 07:14 UTC. Bank with `adoring-maxwell`'s merges (15 instructions on 11 puzzles): **123,773**.
  * Seed 23 batch 3 (puzzles 41-60 of the list): 2 wins, 3 instructions: 0546 134 -> 132, 0739 133 -> 132. **Seed 23 so far: 9 wins, 11 instructions in 60 runs, 21.7 core-h (2.0 each).** Batch 4 (puzzles 61-80) running since 09:05 UTC.
  * Seed 23 batch 4 (puzzles 61-80): 2 wins, 4 instructions: 0080 134 -> 131, 0588 123 -> 122. **Seed 23 so far: 11 wins, 15 instructions in 80 runs, 29 core-h (1.9 each).** Next: its last 16 puzzles, then seed 25 from the top of the list, running since 10:52 UTC.
  * **Seed 23 finished: 12 wins, 16 instructions in 96 runs, 34.7 core-h (2.2 each)**; by position in the list (headroom order) instructions per 20 runs: 6, 2, 3, 4, and 1 in the last 16 (0516 137 -> 136). Seed 25 running since 12:15 UTC; first win 0935 151 -> 150 (third step in three seeds: 153, 152, 151, 150 with seeds 21, 23, 25).
  * **Seed 25, puzzles 1-24: only 1 win, 1 instruction (0935 150) in 8.7 core-h**, 4 ties. Seeds 21 and 23 gave 3 and 5 wins on the first 20 of the same list, so about 5 were expected (P of 1 or fewer about 5 %): **first sign that the top of the list runs dry after four seeds**, not yet proof. The k8 results (seed 22, top 60, still on Kaggle) and the next batches decide. **Puzzles 61-80 running since 14:32 UTC** (24 Dec; `gifted-mayer` runs seed 24 on 21-40, `pensive-bohr` seed 26 on 41-60, `elegant-euler` gets 81-96). Common stop rule of the coordination session: after these batches seeds 24-27 are pooled; above 6 core-h per instruction no more seed passes on this list. Log per batch: core-h and distinct instructions.
  * **Seed 25, puzzles 61-80: no win, 1 tie (0920) in 20 runs, 7.2 core-h.** Seed 25 in all: 1 instruction in 44 runs, 15.9 core-h. **Pooled seeds 24-27 (batches started by 15:00 UTC, positions 81-96 not counted): seed 24 2 / 7.2 core-h, seed 25 1 / 15.9, seed 26 1 / 7.2, seed 27 1 / 7.2 = 5 instructions in 37.5 core-h, 7.5 each: above the limit of 6, so no more seed passes on this list from us.** For comparison only, not part of the rule: seed 7 of `adoring-maxwell` (its own 41 puzzles) had 4 in 7.2. Bank merged over all branches: **123,752**.
* **Running on Kaggle since 24 Dec 17:29 UTC, until about 04:15 UTC:** `santa26-k9-mix160`, private, CPU: 32 mixed puzzles with a bank of 160-179, seed 31, q8 with shr, 4800 s each (~1300 s here), asked for by the coordination session (exp 42 gave 1 in 48 there, but with half-length runs; 32 instead of 36 puzzles because of the 12 h limit). Compare wins with the bank of the start, 123,736. **Long mixed 180-219, seeds 28 and 29:** split by the coordination session over five other sessions, not run here.
  * **k9 result (fetched 05:05 UTC): 3 wins, 3 instructions in 25 valid runs** against the bank of the start: 0508 174 -> 173 (new best), 0466 168 -> 167, 0706 162 -> 161 (both passed by others since). By ratio: all three at 1.10-1.12 (13 runs from 1.10 up), none in 12 runs below 1.10.
  * **Flaw in `tools/kaggle_run.py`, fixed 25 Dec 05:10 UTC:** puzzles contained in `starts.csv` (68 rough public starting programs, needed for k3/k4) started from these instead of the bank in every notebook. Affected: k9 0573 0764 0054 0671 0475 0012 0965 (7 of 32, ended at the bank or up to 22 above it); still running: k10 0860 0756 0045 0105 0275, k11 0573 0764 0012 0475, k12 0860 0229 0756 0045, k13 0054 0491 0965 0671 0335; earlier: k7 17 of 56, k8 11 of 60, k6 and k1 one each. So the yields of k7 and k8 (0 wins) were underestimated and these runs do not count as attempts. Side result over k5-k9: final sets are 5.4 % above today's bank from rough starts (36 runs) and 2.3 % from the bank (156 runs), so even at s = 20 the start is not forgotten (puzzles differ, no paired comparison). Local runs (`popscreen.py jobs`) always used the bank.
  * **Seed 65, here, from 25 Dec ~05:12 UTC, about 70 min:** eight affected puzzles from the real bank: 0573 0764 0012 0475 0054 0491 0671 0229, 2000 s local.
  * **Seed 65 result (06:10 UTC): 2 wins, 3 instructions in 8 runs, 4.4 core-h = 1.5 each:** 0573 162 -> 160 (ratio 1.110), 0671 165 -> 164 (1.071); 0054 and 0229 equal, the others +1 to +3.
* **Seed 69, here, from 25 Dec ~06:16 UTC, about 1.7 h: cooler start for long runs.** 0037 0345 0692 0917, 6000 s, q8 with `shi=10` instead of 20, from the bank 177, 181, 181, 192. Reason: the group pays in proportion to time, and the hottest halving of the temperature takes 1/8 of the run. Comparison: seeds 47, 57, 66 at shi=20 on the same puzzles (final set, and program against the start). Four runs can only show a large effect: 5+ instructions in all, or final sets 2+ shorter on average than at shi=20, = repeat on the other four puzzles; otherwise shi=20 stays.
  * **Result (08:00 UTC): 3 wins, 8 instructions in 4 runs, 6.7 core-h = 0.8 each -> repeat, by the rule.** 0345 181 -> 177, 0692 181 -> 178, 0037 177 -> 176; 0917 +4. Paired with seed 66 (shi=20, coordination session, almost the same starts): set 177 against 180, 178 against 185, 176 against 177, 196 against 204, so cooler is 1 to 8 shorter, 4.8 on average (4 pairs, one seed each). The third seed at shi=20 on the whole group of 8 brought 1 instruction. **Against chance and wear: repeated on the other four, seed 87, shi=10 (0876 0964 0179 0088, from 175 180 184 189), from ~08:03 to 09:45 UTC;** comparison there: seed 68, shi=20, final sets 184, 180, 186, 191. Same rule: 5+ instructions or 2+ shorter sets on average = shi=10 for long runs.
  * **Seed 87 (09:41 UTC): not confirmed. 0 wins in 4 runs, 6.7 core-h.** Final sets at shi=10 against seed 68 at shi=20: 0876 178 / 184, 0964 181 / 180, 0179 190 / 186, 0088 189 / 191: 0.75 shorter on average, two better, two worse. Below the rule (5+ instructions or 2+ shorter). Both halves together: 3 wins, 8 instructions in 8 runs (1.7 core-h each), sets 2.75 shorter on average, shorter in 6 of 8 pairs; most of that comes from three pairs with 6-8 difference, and one seed per setting varies by several instructions. So shi=10 is not worse and perhaps better, not shown. `k15` keeps running at shi=20.
* **Seed 120, here, from 25 Dec ~09:43 UTC, about 1.7 h:** shi=10, 6000 s on 0698 0594 0819 0342, the mixed 180-219 from ratio 1.08 up that no other cooler run covers (seeds 90, 92, 93 have the rest); paired with seed 52 at shi=20. Read together with 90, 92 and 93 (16 pairs): mean difference of the final sets with its standard error; 2 or more standard errors shorter = shi=10 for long runs.
* **Kaggle `santa26-k10-ratio`, started 24 Dec ~19:18 UTC, until about 06:10 UTC 25 Dec:** private, CPU, 32 mixed puzzles 127-159 with the highest bank / random_thr after k9 and seed 32 (1.11-1.15), seed 33, q8 with shr, 4800 s each, start bank 123,731. Asked for by the coordination session, which found that the ratio, not the headroom, sorts the yield of hot runs: mixed quarters by ratio 5, 10, 31, 48 instructions; seed 28 on the long never-run list (median ratio 1.05) 0 wins in 24 runs, 13.4 core-h. To be checked on this run and on k9 (ratios 1.03-1.17).
* **Kaggle `santa26-k11-ratio160`, started 24 Dec ~20:52 UTC, until about 07:30 UTC 25 Dec:** private, CPU, 20 mixed puzzles 132-179 with ratio 1.10-1.18, seed 37, q8 with shr, 7600 s each (8000 s asked for by the coordination session; the script does not start a job that may not finish within 11.3 h, so the last four would have been skipped), start bank 123,721. 17 of the 20 are also in k9 (seed 31). Reason: seed 32 at `brave-euler` had 3 wins, 5 instructions so far in 12, all at 160-179.
* **Kaggle `santa26-k12-ratio127`, started 24 Dec ~22:47 UTC, until about 09:30 UTC 25 Dec:** private, CPU, 20 mixed puzzles 127-150 with ratio 1.12-1.16, seed 44, q8 with shr, 7600 s each, start bank 123,695. 16 of the 20 are also in k10 (seed 33). Asked for by the coordination session to use an idle slot; about 4 local core-h per instruction expected.
* **Kaggle `santa26-k13-fresh160`, started 24 Dec ~22:57 UTC, until about 09:40 UTC 25 Dec:** private, CPU, 20 mixed puzzles 160-179 with ratio 1.06-1.10, seed 45, q8 with shr, 7600 s each, start bank 123,693. Follows from the result of seed 39 (mark of 3+ instructions reached). Left out: 0287 0120, the lowest ratios.
* **Seed 34 by ratio, here, from 24 Dec ~19:32 UTC, about 1.7 h:** 12 mixed puzzles 128-155 just below the lists of seeds 32 and 33 (bank / random_thr 1.095-1.108): 0076 0413 0644 0605 0290 0161 0238 0936 0206 0047 0609 0662, q8 with shr, 2000 s local, 6.7 core-h. Limit fixed beforehand: 2+ instructions (3.3 core-h each or less) = this ratio range goes on; 1 = pool with k9/k10 before deciding; 0 = no more local runs here below 1.11.
  * **Result (21:08 UTC): 0 wins in 12 runs, 6.7 core-h -> no more local runs here below ratio 1.10.** Best program or set per run 0-4 above the bank (once equal, 0609).
* **Seed 39, here, from 24 Dec ~21:12 UTC, about 1.7 h:** 12 mixed puzzles 160-179, ratio 1.07-1.10, with only one or two short Kaggle runs so far: 0173 0571 0244 0632 0386 0671 0090 0712 0482 0965 0335 0504, q8 with shr, 2000 s local, 6.7 core-h. Question: does the mark of 1.10 hold where few runs were done, or does being fresh pay? Limit from the coordination session: 2+ instructions = the rest of 160-179 down to 1.05 follows; 0-1 = nothing below 1.10 any more. (Replaces my list of 12 long mixed puzzles 180-219 with ratio 1.10-1.17, stopped after about a minute: all 12 had a local 2000 s run this evening, seeds 28 and 29, 0 wins.)
  * **Result (22:55 UTC): 3 wins, 4 instructions in 12 runs, 6.7 core-h = 1.7 each:** 0671 167 -> 165 (ratio 1.084), 0335 171 -> 170 (1.078), 0965 176 -> 175 (1.080). The other nine: 0482 equal, eight 2-10 above. A restart of the container stopped the last four once; they were run again with the same seed. The mark of 3+ over seeds 39 and 41 is already reached; seed 41 runs on.
* **Seed 41, here, after the last four of seed 39, about 23:00 UTC to 00:10 UTC:** the rest of mixed 160-179 down to ratio 1.05: 0680 0293 0257 0645 0440 0998 0287 0120, q8 with shr, 2000 s local. Limit from the coordination session: seeds 39 and 41 together (20 runs) 3+ instructions = the mark for 160-179 moves to 1.05, otherwise nothing below 1.10 any more.
  * **Result (25 Dec, 00:02 UTC): 1 win, 1 instruction in 8 runs, 4.4 core-h:** 0257 165 -> 164 (ratio 1.063). 0680 equal, the others 1-6 above. Seeds 39 + 41: 4 wins, 5 instructions in 20 runs, 11.1 core-h = 2.2 each -> the mark for 160-179 moves to 1.05.
* **Seed 47, here, from 25 Dec ~00:04 UTC: do long puzzles need longer runs?** The 8 mixed puzzles 180-219 with the highest ratio (0345 0876 0037 0692 0917 0964 0179 0088), 6000 s local instead of 2000 s, else the same, in two rounds of four (1.7 h each, 13.3 core-h). At 2000 s they gave 0 wins in 8 runs (seeds 28 and 29). Reason: about 0.75 points per doubling, so about 2 instructions shorter on average, the usual miss at 2000 s. Limit fixed beforehand: 3+ instructions in all (4.4 core-h each or less) = long runs for the rest of 180-219 from 1.08; 1-2 = undecided, no more unless machines are idle; 0 = 180-219 rests.
  * **Round 1 (01:43 UTC): 3 wins, 10 instructions in 4 runs, 6.7 core-h = 0.7 each, the best rate of any run group so far:** 0876 182 -> 175, 0345 184 -> 182, 0692 185 -> 184; 0037 equal. The limit of 3+ is reached. Seven of the ten come from one puzzle, so the rate is uncertain; that 3 of 4 won where 2000 s won nothing in 8 is the firmer part. Round 2 (0917 0964 0179 0088) runs until about 03:25 UTC.
  * **Round 2 (03:23 UTC): 2 wins, 3 instructions in 4 runs:** 0179 188 -> 186, 0964 183 -> 182; 0088 +2, 0917 +4. **Seed 47 in all: 5 wins, 13 instructions in 8 runs, 13.3 core-h = 1.0 each** (without 0876: 6 in 7 runs, 1.9 each), against 0 in 8 runs, 4.4 core-h, at 2000 s. Limit reached: long runs for 180-219 go on. Share B (seed 52) runs here since 03:24 UTC, until about 05:05 UTC.
  * **Share B result (25 Dec, 05:04 UTC): 0 wins in 4 runs, 6.7 core-h.** Best results above the bank: 0640 +3, 0826 +4, 0580 +8, 0493 +8 (ratios 1.09-1.10). Agrees with shares A, C, D: 6000 s pays from about 1.12 only.
  * **Next, split by the coordination session, all 6000 s, seed 52:** A 0788 0944 0403 0208 (coordination session), **B 0580 0640 0493 0826 here after round 2 (`runs/share52B.json`)**, C 0698 0106 0375 0594 (`adoring-maxwell`), D 0819 0725 0342 0751 (`pensive-bohr`). 6000 s against 2000 s at 160-179: `brave-euler`, seed 48.
  * **Kaggle `santa26-k14-long`, started 25 Dec ~04:35 UTC, until about 15:00 UTC:** private, CPU, 0932 0334 0939 0263 (mixed 199-205, highest ratio outside the shares), 36,500 s each (about 8,000-11,000 s here), seed 53, `data/k14_long_jobs.json`.
  * **Kaggle `santa26-k15-top8`, started 25 Dec ~06:15 UTC, until about 17:00 UTC:** private, CPU, the group from ratio 1.12: 0037 0345 0692 0917 0876 0964 0179 0088, seed 67, 19,000 s each (roughly 4,000-6,000 s here), two rounds; all 8 starts checked equal to the bank (177 181 181 192 175 180 184 189). Second local seeds on this group brought 13 instructions in 8 runs (seeds 57, 58).
  * **k10-k12 results (fetched 25 Dec 09:46 UTC; the 429 block had cleared). Valid runs = started from the bank:**
    * **k11 (mixed 132-179, ratio 1.10-1.18, 7600 s): 7 wins, 11 instructions in 16 valid runs** against the starts of 24 Dec 20:52. New bests: 0849 174 -> 173, 0621 156 -> 154, 0530 143 -> 142; 0117 172, 0670 156, 0915 168, 0531 171 have been equalled or passed since.
    * **k10 (mixed 127-159, ratio 1.11-1.15, 4800 s): 2 wins, 2 instructions in 27 valid runs.** New best 0854 147 -> 146; 0670 158 passed since. Also a new best from a rough start: 0756 151 -> 134 (bank 135).
    * **k12 (mixed 127-150, ratio 1.12-1.16, 7600 s): 1 win, 2 instructions in 16 valid runs:** new best 0062 133 -> 131.
    * Together 8 instructions below the bank of 09:45 UTC. By length, valid runs from ratio 1.10 up: 150-179 pays (k11), 127-149 hardly (k10, k12: 2 wins, 3 instructions in about 40 runs). Starts from the rough programs ended 0-10 above the bank after 4800-7600 s, once below it (0756), so they are not hopeless, only slower.
    * k13 is complete; its download was refused right after these three, next try 10:35 UTC.
* **Cooler start on Kaggle, two private CPU notebooks since 25 Dec ~09:47 UTC, until about 20:30 UTC, shi=10, 7600 s, all 40 starts checked equal to the bank (123,580).** Reason: `elegant-euler`'s seed 89 (shi=10, 2000 s, mixed 160-179): 5 wins, 9 instructions in 12 runs, sets 1.67 shorter than seed 64 (se 0.83).
  * `santa26-k16-cool160`: k11's list, seed 123. Paired with k11 on its 16 valid puzzles; 5+ instructions or sets 1.0+ shorter = shi=10 for notebooks. Weak point of the pair: many starts are shorter now than k11's (others' wins since), which by itself can shorten the sets.
  * `santa26-k17-cool105`: mixed 158-175 at ratio 1.06-1.10, seed 122: 0054 0491 0173 0571 0244 0632 0386 0712 0090 0482 0504 0671 (paired with `elegant-euler`'s seed 46 at shi=20, 0 wins) and 0497 0680 0293 0965 0335 0645 0440 0998. 2+ instructions = the group reopens.
* **Kaggle k1, k5-k8 downloaded (24 Dec 17:22 UTC): 12 new instructions, and two corrections.**
  * **Correction 1, speed:** counted in search events per second, a Kaggle core (Xeon 2.2 GHz, no AVX-512) does 0.22-0.32 of the adds and 0.28-0.39 of the rebuilds of a core here, not 0.46. 2400 s there = about 650 s here. All `x 0.46` figures below are too high by about 1.7; so first passes were cheaper than stated, and seeds 21/22 on Kaggle were only half-length runs.
  * **Correction 2, long mixed puzzles do pay.** Mixed 180-219, 38 runs of 4800 / 11400 s (61.7 Kaggle h, ~17 h here): **5 wins, 9 new instructions (0375 188 -> 183, 0876 182, 0217 204, 0964 183, 0820 192), about 1.8 core-h each here**; 0117 181 -> 180 was a win at its start but the bank had 174 by the download. Five of the nine come from one puzzle, so the rate is uncertain (the other four wins are 1 each). `Nothing sizeable is left` below is wrong for this group: **24 mixed puzzles of 180+ never ran hot.**
  * `k1-ind` (independent 150-179, 24 runs of 4800 s, ~8.6 h here): 1 win, 3 instructions (0410 168 -> 165), mean shortest set +4.8. `k5-long` independent 230-264 (6 runs of 11400 s): no win; nearly no end state fits 48 registers (up to 1,584 unplaceable sets per run) but none was shorter than the bank either.
  * `k7-mixrest` (seed 21, T3 positions 41-96): 0 wins in 56 runs. `k8-mix3` (seed 22, first 60): 3 wins at their start (0935, 0468, 0739, 1 each), all found by other seeds meanwhile.
  * **The `shr` option matters:** four of the six winning programs (0410, 0375, 0217, 0820) were shorter than every final set; they came from the greedy shrinks of copies during the cooling (`shr=0.03`). The first 24 runs of T4 ran without it; switched on for any later batch. `bank_then` in `kaggle_runs/results.csv` is the bank at download, not at the start.
* **Which puzzles never had a long hot run?** (24 Dec 16:25 UTC, asked by the coordination session; `tools/hot_coverage.py` -> `data/hot_coverage.csv`; >= 1300 s here or >= 2300 s on Kaggle, all sessions, running and undownloaded runs included; adoring-maxwell's runs from its `data/hot_runs_adoring.csv`, growing target sets not counted; headroom is the estimate of `data/bounds.csv` less what has been saved since)

  | family | bank | puzzles | est. headroom | never run hot | their headroom |
  |---|---|---|---|---|---|
  | independent | 60-89 | 14 | 10 | **14** | 10 |
  | independent | 140-159 | 40 | 229 | **2** | 6 |
  | independent | 160-179 | 41 | 285 | **3** | 8 |
  | independent | 180-219 | 74 | 958 | **74** | 958 |
  | independent | 220-999 | 60 | 1006 | **51** | 836 |
  | mixed | 60-89 | 1 | 0 | **1** | 0 |
  | mixed | 90-139 | 61 | 388 | **0** | 0 |
  | mixed | 140-159 | 35 | 346 | **0** | 0 |
  | mixed | 160-179 | 49 | 724 | **0** | 0 |
  | mixed | 180-219 | 63 | 1360 | **24** | 404 |
  | structured | 60-89 | 83 | 99 | **83** | 99 |
  | structured | 90-139 | 343 | 520 | **0** | 0 |

  * **First passes** (local core-h, Kaggle hours x 0.46): mixed 90-139 9 instructions / 59 runs / 18 h = **2.0 each**; mixed 140-159 5 / 37 / 11 h = **2.3**; mixed 160-179 1 / 48 / 15 h = **15**; structured 90-139 9 / 55 / 35 h = **3.9** (242 more wait on Kaggle); structured 60-89 1 / 48 / 12 h (900 s); independent 140-179 1 / 54 / 36 h.
  * **Repeats** on mixed 90-159: seeds 21 and 23 24 / 136 / 49 h = 2.0, the same as the first pass; seeds 24-27 5 / 104 / 37.5 h = 7.5; seed 7 4 / 20 / 7.2 h. **Seed 7 was no first pass:** 0442 and 0468 had 4 finished runs each before it (seeds 5, 21, 23, 25). So the yield fell with the number of passes, and seed 7 is within the scatter; seeds 7 and 24-27 together 9 / 124 / 44.7 h = 5.0.
  * **Nothing sizeable is left for first passes of whole programs.** What never ran is almost only 180+ (most of the headroom, but whole runs stop paying from 160 on) and structured 60-89 (dropped in 41f). The undownloaded `k5-long` and `k6-longmix` are the test for 180+; T4 below is the attempt to reach these puzzles in parts.
* **Exp T4: region cooling of long puzzles** (`experiments/regpop.py`, engine `bin/gcreg` from `tools/build_drift.py`, 24 Dec). Reason: about 3,300 of the estimated 5,800 instructions of headroom are in mixed and independent puzzles of 180+, where a whole hot run ends 4-7 above the bank; the loss of a cooling grows with the part that is melted, its scatter only with the square root. So melt one group of targets plus the helpers only they use (35 / 70 / 110 helpers), keep all other values as frozen free givens, and give that part the full 900 s of population cooling (q8). E19 did this with 0.2-4 s per block; it also re-drew up to 8 times on a frozen value, which made its runs colder than stated (not so here). **Pilot:** 0012(m163) 0670(m160) 0263(m203) 0573(m168) 0248(i160) 0002(i227) 0953(i165) 0209(i209), each size once, seed 1, 24 runs = 6 core-h. **Rule fixed before the run:** 2 or more wins = continue with the best size; 1 = one more batch of 24 at the best size; 0 = dropped, unless the mean end is within +0.5 of the start with most of the region changed.
  * **Pilot (24 runs, 6 core-h, done 17:54 UTC): 1 win (0670 160 -> 159, region 70), mean shortest set +3.1 / +3.8 / +5.0 for regions of 35 / 70 / 110; 6 of 24 without a 48-register program, none of them hid a shorter set. NOT A VALID TEST: the freeze leaked.** Up to 104 values changed with 37 melted: rebuild moves and the clean-up after them could still remove frozen values, so over 900 s the whole program melted. **E19 used the same incomplete freeze, so its verdict on regional melting is open too.** Fixed in `tryRemove`, the one way out for every value; the engine now prints how many frozen values were lost (0 in 4 runs). 60 s runs with the fix end +0, +0, +1, +4 above the start, against +4 to +7 after 900 s with the leak on the same puzzles (other regions).
  * **T4b, the valid pilot (running since 24 Dec 18:00 UTC, about 1.6 h):** fixed freeze, shr = 0.03, seed 3, 12 mixed and 12 independent puzzles of 180-260 (0729 0106 0793 0580 0448 0916 0217 0107 0166 0075 0003 0334 0536 0857 0837 0944 0751 0834 0369 0790 0133 0104 0687 0036), region 35 for 300 s and region 70 for 600 s: 48 runs, 6 core-h. **Rule fixed before the run:** 2 or more wins = continue at the better size (3 core-h per instruction or less); 1 = 24 more runs at the better size on a second machine; 0 = dropped.
  * **T4b result (24 Dec, 19:25 UTC): 0 wins in 48 runs, 6 core-h -> dropped by the rule.** No frozen value lost. Shortest set against the start, mean: region 35 +0.9, region 70 +1.9 (independent worse, up to +7). Back at exactly the start length: mixed 17 of 24, independent 9 of 24; never below it. Two smaller caveats: one region per puzzle and size (seed 3), and mostly mixed puzzles of low ratio bank / random_thr (1.04-1.11), where whole-program runs find little either. The mechanism behaves as intended; it does not find shorter programs at this cost.
  * `k1-ind`, `k5-long`, `k6-longmix` are complete on Kaggle, but every notebook-output download is refused since 08:22 UTC (429, RESOURCE_EXHAUSTED; one try per 10 min until 12:20, and the single-file download too). Status calls work. Looks like a quota on downloads, reset time unknown; the last success was 02:15 UTC. Next tries: 13:10 UTC (us), 17:20 UTC (`adoring-maxwell`). By hand: Output tab of each notebook, `results.jsonl` into `runs/kaggle/NAME/out/`.
  draws every setting at random, so all runs inform every effect (expected se 0.2-0.4 pp instead of 0.6-0.9 in one-at-a-time tests). Two new knobs: `upm` (rebuilds may end one
  longer more often) and `f2p` (less effort on rebuilds with 2 freed values). With defaults `bin/gct` gives the same run as `bin/gcpop` (checked at fixed work).
* **Dropped without building:** targets "on loan" (removed or free for a while). By exp 12 a target cut loose needs >= 7 new instructions to come back, so it would not return cheaply.
* **Exp 27: counting floor for independent puzzles (estimate, not a proof).** Distinct programs of n instructions
  ~ n! * 4^n (hash-consed binary DAGs) * 1.5^n (unordered operands, three useful ops). Setting this equal to the number of
  possible target sets gives 76-81 % of our current length. A total of **100k needs 80.7 % over the whole set**, i.e. programs at the
  counting floor, while #1 is at 96.4 %. The older "13 bits per instruction, there is room" bound ignored that
  reordering instructions gives the same program.

## Where the competition stands (21 Dec)

| | total |
|---|---:|
| LB #1 (Isaiah @ Tufa Labs), 23 Dec, reported by the user | **118,811** |
| LB #2 (wata), 23 Dec, reported by the user | 119,117 |
| LB #1 (wata), 21 Dec | 119,366 |
| LB #2 / #3 / #4, 21 Dec | 119,482 / 120,300 / 120,498 |
| best published lengths (liuzewen123, no programs) | 124,053 |
| **our bank** = best program per puzzle over all session branches (`data/best.csv`, 23 Dec 14:20 UTC) | **123,859** |

The public frontier is a local optimum ~4,800 instructions (3.9%) above #1. Public teams polish it at ~1 instr/hour;
that cannot close the gap. We need a **different basin**, not more polishing.

## What the puzzles look like (`data/puzzles.csv`)

* 1,000 puzzles, all 48 registers. **850 "big" puzzles** (28–32 targets of ~1e14–1e17, 1–6 small starts ~1e2) hold
  **119,612 of 124,156** instructions. The gap to #1 ≈ 5.6 instructions per big puzzle.
* In big puzzles: **61% of instructions are shared scaffold** (feed ≥ 2 targets), 39% private chains (1–7 per target,
  mostly 1–3). Targets are made by + (43%), − (39%), × (18%). Packing: 8.3 target-bits / instruction; a counting bound
  (≈ log2(4·48²) per instruction) is ≈ 13, so there is room in principle.

## Where the research stands (22 Dec) — read this first

Three sessions worked in parallel on 21–22 Dec (main: exp 1–21, 22c; research: exp 22, 22b, 23–28 and the survey
below; engine: E1–E19); their branches were merged here. The Strategy section further down is the original plan and is out of date.
Bank: `data/best.csv` = **123,889** (all public programs up to 22 Dec evening, plus our own). Six wins on 23 Dec (0594, 0349, 0552, 0725, 0058, 0067) come from equal-length drift and cone rebuilds (E22-E23, E26, exp 38); six more, scored_0608 135 -> 133, scored_0080 135 -> 134, scored_0161 139 -> 137, scored_0012 166 -> 163, scored_0756 138 -> 137 and scored_0382 129 -> 128, from hot population cooling (exp 39, 40). Earlier own wins, all from rough starts with hot (shi=40)
slow cooling: scored_0275 135 -> 132 (27c), scored_0757 118 -> 117 and scored_0574 92 -> 91 (E10).

**What we know**

1. **Repairing existing programs is exhausted.** Every local or exact repair gives 0: private-chain MITM (exp 1),
   re-completion (3), anchored ACO (4), cut-and-regrow (7), lineage recombination with a proven-optimal CP-SAT (15),
   public GPU LNS (Ross Wade: 4.4M exact depth-5 repairs, 0). Joint decoding (exp 16: `bin/mitm enum` lists many
   cheapest trees per target, CP-SAT picks the set with the fewest distinct new values) re-finds the best programs'
   tails *exactly* (scored_0008: 102 = 102) but never beats them.
2. **Number-theory shortcuts are measured and dead as savings.** Value limit carries no information (exp 13). Hidden
   shared divisors t_i = q_i·d + r_i are statistically real on many puzzles (exp 18) but cost 4–6 instructions per
   target to use vs 1–2 today (exp 20). No short generator programs (exp 19).
3. **There is room in principle.** Independent programs use ~66 % of the per-instruction choice capacity (exp 10);
   from a fixed generic pool a target needs ≥ 7 ops (exp 12) — the pool must be designed for the targets.
4. **Programs are designed backwards (exp 21).** A small-number dictionary (median 10–19 bits) comes first (first
   target at ~25 % of the program); target-sized partners come late; target = partner op dictionary value. The
   partner is built a median 53–70 steps after the dictionary value, so a step-by-step (greedy / beam / Hcub) score
   sees only 23–32 % of the early choices (random alternatives 5–10 %). Late choices are visible (60–93 %).
5. **The dictionary is tuned to its targets (exp 22, 22b, 22c — two independent measures agree).** Full rebuild with a
   random size-matched dictionary: +38.8 (mixed), +37.1 (shared), +12.5 (independent) instructions. Exact distance:
   real targets are 0.65 ops closer to their own dictionary than to a random one on all 11 puzzles; the original
   dictionary is no better than random for random targets. Tuning is weakest on independent puzzles.
6. **The leaders run an offline solver (survey).** 124k → 119.5k within 9 days, 121.8k with 2 submissions. The best
   public engine is fleongg's slow-cooling "grand canonical" annealer (`gcg.cpp`) from rough independent starts:
   +7.9 % over our bank after 25 s (exp 24a), one best-known match (scored_0174 = 115). Our melt-and-cool escapes the
   basin but lands 12–17 % longer (exp 23). Waypoints (values that independent runs agree on) were real on one puzzle
   only (exp 24b).

**What this implies.** A whole-program search (annealing) can tune the dictionary and the partners together; a
step-by-step constructor cannot (points 4–5). The survey lists *moves that repair several targets jointly* as missing
from every public engine; our joint decoder (point 1) is exactly that, and it reproduces the best tails.

**After exp 25–26 and E1–E8 (22 Dec), three sessions merged.** Numbering: exp 26 = joint repair inside slow cooling (research session); E1–E8 = own
triangle engine (`src/tri.cpp`; its commits say "Exp 26").
* *Joint multi-target repair has now failed four independent ways:* CP-SAT tails (16), detach-and-reattach on bank programs (E3), detach-and-reattach
  from scratch (E3, one puzzle), and as a move inside the best public engine (26a: −0.07 / +0.31 pp at equal time; gains 2x as often, costs 10x).
  The idea is not wrong per attempt; it is too expensive per attempt. Only a much cheaper version is worth another try.
* *A cheap two-value move does pay on small puzzles* (E2: −4.6 pp, worth 4x time) but not visibly on big ones, where the score is.
* *Time alone does not close the gap at the shipped start temperature:* 60x time moved 0576 from 163–167 to 160–164 (25, shi=1). **Superseded by 27b/c:**
  with a hot start (shi 12–40) time does pay: 8.8 → 5.0 % at 600 s on hard puzzles. Exp 23–26 were all run at shi=1, i.e. still held by the start.
* *No cheap state feature predicts improvability* (E5), so there is no obvious guide for a plateau walk.

**Recommended next steps**
0. Tried 22 Dec (exp 26): a fast C++ joint move for 2–3 values does **not** help, even when its time is free.
1. ~~Joint repair inside slow cooling~~ done as exp 26a: no gain at equal time. Original wording: use `bin/mitm enum` + the CP-SAT minimum-union selection
   (`experiments/joint_decode.py`: `enum`, `select`) as a near-miss move in the slow-cooling annealer: rip out the
   cones of k targets, re-solve them jointly, accept by temperature. Not tried yet by anyone we know of.
2. ~~Run exp 25~~ done: fixed waypoints exist on 1 of 4 puzzles only; more time with the same moves barely helps hard puzzles.
3. Late-phase anatomy (open question below).
4. Spend Kaggle time only once one of these beats a best program on our own cores. We have ~30 h of T4 GPU a week and CPU notebooks
   without a weekly limit (`docs/COMPETITION.md`, last section).

**Open research question (late-phase anatomy):** how are the partners built so cheaply? What are they made from, how
often do two partners share a value and how many levels down, and do two targets with a shared partner differ by a
dictionary value?

**Tools** (build with `make`): `bin/mitm` (exact min tree size over a pool; modes default / `pairs` / `enum CAP SLACK
WB`), `bin/rank` (exp 21 score), `bin/hidden` (Pollard-rho divisor census), `bin/swap` (exp 22 rebuild), `bin/elf`
(core engine: resched / recomplete / aco / grow), `src/melt.patch` (applies to public triwalk). Python: `santa/core.py`
(replay = exact referee, recipes_of, needed_recipes, write_submission), `santa/schedule.py` (48-register scheduler).
Data (not committed, download from Kaggle): `data/puzzles.csv`, families in
`data/raw/santa-2026-dag-lns-programs/families.csv`. Run logs go to `runs/` (not committed).

## Survey of public methods (22 Dec) — what exists, what is missing

Read: READMEs, headers and result tables of the public datasets; only `gcg.cpp` was run here afterwards (exp 24a).

| method | who (Kaggle) | what is reported |
|---|---|---|
| merge best-of per puzzle | everybody | most of the public total; converges to the same basins |
| plateau walk on value sets (triwalk) | goodpjw2008 | +11.1 / 10.4 / 9.7 % over the public best after 40 / 160 / 640 s from rough independent starts (measured by fleongg, 47 puzzles) |
| **slow cooling, "grand canonical"** (`gcg.cpp`: spare values are added / removed at balanced rates, their mean number is cooled slowly) | fleongg | +9.1 / 7.7 % after 160 / 640 s, same puzzles. **Near-miss rebuild moves: −4.2 pp (se 0.6)** on puzzles with >= 3.9 instr/target; **12x faster engine: −5.8 pp (se 1.2)** below 3.9, no gain above; GPU deep search instead of near-miss: no better |
| exact local repair on GPU (depth 3–5 MITM) | vibekaggler, lightningv08, others | small gains at the public frontier (13–75 instr per source) |
| from-scratch backward beam | raunakdey07 (169,463), sefacicek46 `co_beam` | constructor alone is far away |
| rip K targets / hubs + beam rebuild | sefacicek46 `mega_lns`, `rb_wrs` | closest to our "big move"; no isolated gain reported |

**Leaderboard history** (mahdiseddigh; no snapshots between 10 and 19 Dec): in those 9 days "67" 124.2k → 119.5k, wata 122.4k → 119.5k,
Chubachi 123.0k → 120.3k, thoth 130.0k → 121.1k. yuito komine reached 121.8k with **2 submissions**, kAIto47802 122.0k with 2,
thoth 121.1k with 6. So ~121–122k is reachable by an offline solver in days, not by slow public merging.

**Inference (not proven):** the leaders run an independent-start annealer that is much stronger per second than the public ones.
Not found in what we read: (1) near-miss moves that repair several targets jointly (correction: the public GPU code, `walk.h` / `deep_inc.h`, does have a group move), (2) thousands of annealing replicas on a GPU,
(3) both together. Slower cooling alone is not enough: 4x time buys ~1.3 pp and 640 s still sits at +7.7 %.
(That was measured from cold starts, shi=1. With shi=40 it is +5.0 % at 600 s and +3.0 % at 3300 s, exp 27.)
Exp 23's melt is a crude version of slow cooling without near-miss moves.
**115k** is 7.4 % below our bank and 3.7 % below #1: no evidence for or against it yet.

## Below 115k? (22 Dec evening): see `docs/BEYOND_115K.md`

* Structured puzzles are converged: the engine from scratch reaches bank + 1 in 150 s (4 of 4), and finds every planted structured-like program.
* For independent and mixed puzzles the first-moment threshold is optimistic: most short programs make clustered / lattice-like target sets, unlike real ones.
* Realistic target ~118-119k. Parallel tempering / successive halving (gcg `plan=3` / `plan=1`): a tie with one hot run from rough starts (B1), and 0 of 36 known improvements from the bank (B2).

## Lower bounds and headroom (22 Dec): see `docs/BOUNDS.md`, per puzzle `data/bounds.csv`

* About 90 % of the estimated headroom is in the 424 independent and mixed puzzles, most per puzzle at large targets. Structured puzzles look nearly finished.
* Family labels in the public `families.csv` are partly wrong (62 "shared"/"multiplicative" puzzles are mixed, 54 "mixed" ones structured). Use `data/bounds.csv`.
* The estimated optimum is ~118k (range 115k-119.4k). The 48-register limit matters only for 10^17 targets.

## What the leaderboard history says (22 Dec)

From `top100_by_snapshot.csv` (branch `claude/kaggle-downloads`; public history by mahdiseddigh, 24 Nov – 19 Dec, nothing between 10 and 19 Dec).

| team | 28 Nov | 8 Dec | 10 Dec | 19 Dec | per day, 10–19 Dec | submissions in those 9 days |
|---|---:|---:|---:|---:|---:|---:|
| wata | 123,937 | 122,442 | 122,358 | 119,490 | 319 | 27 |
| 67 | – | 124,214 | 124,214 | 119,500 | 524 | 38 |
| KaizaburoChubachi | 125,074 | 123,143 | 122,978 | 120,300 | 298 | 2 |
| Rauru | – | 123,702 | 123,533 | 121,170 | 263 | 123 |
| Egor Trushin | 126,182 | 124,030 | 123,958 | 121,421 | 282 | 114 |

On 19 Dec: 2 teams below 120k, 4 at or below 121k, 16 at or below 122k, 53 at or below 123k.
* Many teams fell by 150–350 a day at the same time, some with only 2 submissions: an offline solver at work, not merging. Our public pool is not what they use.
* wata fell ~150 a day from 28 Nov to 8 Dec and ~319 a day after 10 Dec: more machines or a better solver; the data cannot tell which.
* fleongg's own long runs (up to 5,760 s) used shi=1 and beat the record in 6 of 47 runs: the public engine was run in the held-by-the-start regime.
* Per-puzzle lengths of private teams are not public, so *which* puzzles they improved is unknown.
* Working hypothesis (untested): leaders = hot start + long cooling + a lot of CPU. Test: how does the excess of hot runs fall with run time?

## What the "280 ideas" notebook adds (22 Dec)

Source: public Kaggle notebook "Santa 2026: 280 ideas, one by one" (discussion 771227; given to us by the team owner, licence not stated in the
file). **Copy, one-line index of all ideas and a full comparison with our experiments: `docs/ideas_280/README.md`; read single ideas with `python -m tools.idea ID`.** One competitor's own log; they grade many of their tests as weak: only ~18 of ~130 rejections came from a sound test (#201). Numbers are theirs unless marked *ours*.

| finding | theirs | what it means for us |
|---|---|---|
| Smallest change that makes a public program shorter, proven by CP-SAT for 169 of 290 pairs (#195b) | median 27 values: 14 out, 13 in (the full difference is 59) | *Our* 37 in E16 is the full difference, so it overstates what is needed by about 2x |
| Shape of that change (#212, #198, #228) | one connected block in 146 of 169; 98 % of new values within 3 instructions of old ones; about 4 joins | the unit of search is **one linked block of ~13 helpers**, not scattered edits |
| How far uphill (#199, #221, #202) | swap steps: median 3 extra values where solved (58 of 169, large cases unsolved); raising the search's own limit from 2 to 8 did not help | no high wall; the difficulty is choosing the ~13 together from 25,000-75,000 one-step candidates |
| Too-small moves | two values for one: 0 of 1,000 programs (#171, sound); 54 of 54 planted two-value chains made the program longer (#232); joint rebuild of 3-6 targets: 0 of 24 known gains (#175) | **a pair move, or a joint move on a few targets, cannot improve a polished program.** This closes our open "coupled pair move in gcg" for programs from the bank |
| Walk at constant length stays near the start (#143, #223) | median lowest similarity 0.85 | same as *our* E18 drift: closed pocket |
| Exact block rebuild (#196) | works with 2 spare values, 0 of 8 with 4-5 | exact solvers do not reach the needed size; the rebuild step must be an annealer |
| Yield | public wins on polished puzzles ~0.035 per CPU hour (#162); their walker 2.5-3.8 hits per CPU hour on 24 puzzles with a known one-instruction gain (#202) | a scale for our tests; at the public rate 4,400 instructions = ~125,000 CPU hours, so the leaders' search must be far more efficient or have far more machines |

**Gap in their list, our next test (E19): regional melting.** Cooling a whole program ends ~1-3 % (several instructions) too long. If that loss grows with the
number of melted helpers, melting one connected block of 10-60 and freezing the rest should lose far less and hit -1 far more often per CPU second. They rebuilt
blocks with a beam and with exact solvers, never with slow cooling. Built: `tools/build_drift.py ENGINE_DIR gcr`, option `reg=`.

## Genetic algorithms (22 Dec, G1-G8): tested, not a route

Recombination of public or own programs does not find shorter ones, and we know why: a gain is one linked change of ~29 values, other lineages hold
about a sixth of the values it needs, and with even one value missing the search usually fails. Do not spend more CPU on crossover.
**Usable by-products:** (1) `python -m tools.gene_pool` finds public gains before they reach the merged banks (two on the first run); re-run it daily.
(2) The 0.2 s restricted cooling (`recombine` in `src/ga_inc.h`) is a cheap, checked test of any *guessed* value list: a generator that proposes a complete
set of ~13 linked values is what is missing. (3) Any new method can be measured on the G4/G7 task "one needed value missing" (now 3 of 26), a much easier
goal than the full test bed, where everything scores 0.
**The generator was built (G9-G12, `src/gen.cpp`) and finds nothing on the test bed**, although it finds every planted saving. Pairs of small linked moves are not
enough: the known edits need 5-10 new values at once, often with several values rebuilt jointly. Do not run it on the current bank as it is.
A walk that may be 1-2 longer for a while (G13-G16) helps clearly on one test puzzle (0036) but found nothing on the other 163 and 0 of 850 on the current bank.

## Optimizer session (22-23 Dec): where does the CPU go, and does it pay?
Method: all arms inside one `bin/gcg` process on the CPU clock, judged by the shortest value set ("set"), not the program length: the length is capped at the start,
so most comparisons are ties. Big independent and mixed puzzles, rough starts. Tool: `experiments/cool_window.py`.
* **The inner loop of `gcg.cpp` is not the bottleneck.** ~25 % of adds become real swaps (~20k/s). A divisor cache and a profile-guided build gave no measurable speed-up
  (same binary varies +-10 % between repeats). Do not spend time on micro-optimisation. The `-DPROF` build overstates small hot spots.
* **The hot part of the schedule is wasted in short runs only.** Until s = 2.5 the state says nothing about the final length (r <= 0.25); at s = 1.0 / 0.4 / 0.25 r = 0.46 / 0.64 / 0.79 (O3).
  Starting at s = 10 instead of 40 gains ~1.5 pp at 40 s and at 160 s (O1, O2; at 160 s only 1.7 se). Starting at 4 may add ~1 pp more (O4, not significant).
* **At 600 s no proven difference (O6):** value sets -1.20 pp (se 0.83) for the cooler start, placed programs +0.11 pp (se 0.50). 27c (600 s) leaned the other way (40 over 12).
* **Suggested setting: `shi=4 slo=0.1` for runs up to a few minutes; keep `shi=40 slo=0.01` for 600 s and longer** until something shows a clear difference there.
* **Stopping bad runs early does not pay for hot runs**, although it would for cold ones (O3, O5).

## Remix ledger (22 Dec) — which small gains are left to combine?

Targets: #1 is 3.8 % below our bank (21 Dec); 115k is 7.4 % below our bank and 3.7 % below #1. So copying the leaders is worth ~119k at most;
115k needs something not yet shown by anyone. Effects are from from-scratch runs unless stated and **need not add up**.

| ingredient | measured effect | already in `gcg.cpp`? | left to gain |
|---|---|---|---|
| slow cooling with a controlled number of spare values | 9.1 vs 10.4 % (160 s), 7.7 vs 9.7 % (640 s) against triwalk | yes | – |
| near-miss rebuild (single value) | −4.2 pp (se 0.6) where >= 3.9 instr/target | yes | – |
| 12x faster engine | −5.8 pp (se 1.2) below 3.9 instr/target, 0 above | partly | easy puzzles only (32 % of big-puzzle instructions) |
| GPU deep search instead of near-miss | no better | – | none seen |
| joint repair of 2–3 values | −0.07 / +0.31 pp at equal time (26a) | our patch | only if ~10x cheaper; cost-compensated test open |
| coupled pair move, exact all-target test | −4.6 pp (se 1.2) small puzzles, none visible on big (E2) | not checked | test in gcg |
| hot start (shi 12–40 instead of 1) with long cooling | −2.9 / −3.8 pp at 600 s on hard puzzles, first new best (27b/c); nothing at 90 s | option exists, not the default | **main lead** |
| more time at shi=1 | 4x = ~1.3 pp; 60x moved 0576 by ~3 instr (25) | – | poor |
| merging public programs / lineages | adds 0 now (24a), recombination 0 (15) | – | none now |

Reading: the ingredients we can name are mostly in the best public engine already, and that engine still sits ~8–10 % above the bank per run.
The leaders' edge is therefore probably not in the small tricks; the hot start is the one setting that changed the regime.

## Experiments log

| # | date | question | result |
|---|---|---|---|
| 1 | 21 Dec | `experiments/private_mitm.py`: can a target's private chain be rebuilt with ≤2 new values from the rest of the program (bidirectional MITM)? | **No, never** (20 puzzles, 309 chains). Locally optimal per target → the gain is in the scaffold. |
| 2 | 21 Dec | `experiments/sched_check.py`: can our scheduler re-fit public value DAGs into 48 registers from scratch? | greedy + order annealing 890→921/1000; lazy DFS orders peak at 54–59 regs (originals build scaffold *early*). With the original order as hint: 1000/1000. **Open:** a from-scratch scheduler for ACO tours. |
| 3 | 21 Dec | `experiments/recomplete_check.py`: keep scaffold, drop private chains, re-complete with C++ MITM depth ≤3, hinted schedule | 40/40 feasible and referee-valid, all equal length (confirms exp. 1 at depth 3, in C++). Core works end to end. |
| 4 | 21 Dec | `experiments/aco_sweep.py`: ACO (binary MAX–MIN, pool = program values + Pollard–rho divisors + target gcds/differences + discovered values; tour = cheapest-first completion depth ≤3; taboo on unpicked values) anchored on the current program | ~600–900 tours/s, all outputs valid, but a **hard floor at the reference length** (thousands of tours at exactly ref, none below) for every setting tried (τ_ref 0.5–0.95, ρ 0.01–0.1, taboo on/off, candidate depth 2–3). |
| 5 | 21 Dec | `experiments/improvement_anatomy.py`: what did the 7,967 instructions saved on big puzzles since 22 Nov look like? | **New lineages, not edits**: median 72% of values replaced (p10 34%), no improvement removed ≤ 6 values. Anchored search cannot find them → we need a **from-scratch generator**; ACO must steer construction, not perturb a reference. |
| 6 | 21 Dec | `experiments/target_grammar.py`: how do best programs build targets? | No single formula: most common is target = (product) ± (shared value), operand sizes spread over 10⁰–10¹⁷; products feeding targets range (10⁵×10⁵) … (10¹¹×10¹). The frontier is a search result, not a recipe. |
| 7 | 21 Dec | `--mode grow`: keep a random prefix of the reference, regrow with a sharing-aware constructor (bitmask of targets per one-step value), depth-3 completion, recursive near-factorisation `t = x·q ± r` (residue hits), pheromone on values | 2–20 tours/s. Prefix 0–20 %: tours +3…+18 longer than reference, ~9 of 30 targets still need the reference chain (deep completion rescues only 2–5/tour). Prefix 20–50 %: ties the reference, never beats it. **Generator is far from competitive at depth ≤ 3+NF on CPU.** |
| 8 | 21 Dec | `experiments/hidden_structure.py`, `shared_factors.py`: hidden generator structure in targets (vs random baselines)? | Practice set labels families (independent / mixed / multiplicative / shared / tiny); no target triples, no LLL relations beyond chance. Shared/multiplicative families plant large common factors (gcd up to 1e7.6) — **all 754 are already used by the best programs**. No untapped skeleton. |
| 9 | 21 Dec | `experiments/union_milp.py`: exact min over union of lineages (HiGHS, lazy cycle cuts) | written, run stopped — parked. |
| 10 | 21 Dec | `experiments/bit_budget.py`: capacity per instruction (log2 distinct values producible from filled registers) vs information delivered (Σ log2 T) | Capacity ramps 6.1 → 11.4 bits as registers fill (first 20 instr: 7.3). Utilisation by family: **independent 66.5 %** (215 puzzles, 42.6k instr, 6.60 instr/target, 85 % at the 48-register wall), mixed 75.9 %, shared 89.4 %, multiplicative 87.2 % (the last two inflated: structured targets carry < log2 T bits). Independent per target: **scaffold 4.0**, private 1.6, final 1.0 — the cost is the shared pool, not the chains. Utilisation falls with length (93 % < 120 instr → 65 % ≥ 210). |
| 11 | 21 Dec | `experiments/gap_accounting.py`: does the independent slack explain the 4,790 gap to #1? (a) per-family public savings 20 Nov → 22 Nov → now; (b) savings if each big puzzle matched the p10/p25 instr-per-target-bit of its peer group (family, #starts, limit decade, #targets) | **Size: yes, attribution: unproven.** The gap is 3.9 % of the total, or 10.8 % of independent (44.2k) — inside the ~33 % information-floor bound. But public progress since 22 Nov (8,080) was spread across families (independent 5.7 %, mixed 8.3 %, shared 5.2 %, mult. 4.7 %), and the gap is smaller than one month of that pace, so a uniform ~4 % gain explains it equally well. Independent puzzles are homogeneous (p10 headroom only 303): their slack is systematic, needs a new method. Shared/mixed show dispersion worth 4.2k at p10 (shared 2.75k, mixed 1.47k; shared partly puzzle difficulty, not slack) — a second, separate source. |
| 12 | 21 Dec | `experiments/pool_depth.py` + `src/mitm.cpp` (exact meet-in-the-middle: L0/L1/L2 tables + 2^32-bit hashed set of ≤3-op values; min tree-expression size of a target over a fixed pool, every expression re-checked): freeze the live pool after W instructions of the best program, build every remaining target from it alone | **Negative.** From a fixed 38–45-value pool a random independent target needs **≥ 7 ops** (K=6 on 4 puzzles, W=60: 63/108 targets ≥ 7, est. ≥ +27.6 %; K=5 on 20 puzzles: 453/557 ≥ 6). Aimed construction from a generic pool gets ≈ 6.9 bits/op, *below* the 7.3 the best programs reach through sharing. So the exp-10 capacity (11.4 bits) cannot be aimed, and its 4.4 instr/target floor is not a realistic bound; the scaffold is what makes programs work. The independent slack is unproven, not refuted. |
| 13 | 21 Dec | `experiments/limit_meta.py`: does the value limit leak information? | **No.** limit ≈ max(target) × U(1, 4), capped just below 1e18 (127 of the 230 puzzles with ratio < 1.25 sit at the cap). Smoothness matches random integers (85 vs ~83), gcd with a target > 1e3 in only 29 puzzles (mostly structured families). Headroom does not change cost: independent 6.62 / 6.62 / 6.65 instr per 48 target-bits for ratio 1–2 / 2–3 / 3–4. The limit is random slack, probably set for int64 safety. |
| 14 | 21 Dec | `experiments/collision_census.py`: backward clouds C(t) = values w that finish t with ≤ 2 private ops from the field; hash all clouds, look for values in ≥ 2 clouds; exact costs and distance profile via `bin/mitm`. `experiments/share_arity.py`: from how many shared values is each real target assembled | **Negative for single values.** Ref field (W=40, 20 puzzles, 591 targets): only 367 two-target collisions, none in ≥ 3 clouds, 14 of 20 puzzles have none, best distance-profile gain ≤ 3; just 6 of 3,311 later reference values are such collisions. Free field (starts + 1 op): zero. Real programs share *jointly*: only 79 of 6,450 independent targets hang on one shared value; 35 % are s1 ∘ s2 of two shared values with no private op, the rest combine 3–6. The unit of design is a set of values, not a value. |
| 15 | 21 Dec | `experiments/pool_milp.py`: exact selection over a candidate pool (union of all program lineages + 2-op bridges); HiGHS with lazy cycle cuts, HiGHS with MTZ ordering, then OR-Tools CP-SAT (enforced ordering, hint = best program) | Lazy cuts: 171 rounds without convergence (cyclic supports). MTZ/HiGHS: gap 44 % after 120 s. **CP-SAT proves the union of the 3 distinct lineages of scored_0992 optimal at 242 in 33 s**: recombining public lineages gives nothing there. With all-pairs bridges (143k recipes) no solution in 120 s; targeted bridges (2 recipes each) written, run stopped. Kept as the exact-selection stage for generated variants. |
| 16 | 21 Dec | `experiments/joint_decode.py` + `bin/mitm enum`: rebuild the tail after W instructions. `mitm` enumerates many cheapest trees per open target (cost ≤ c*+slack, depth ≤ K); CP-SAT picks one tree per target to minimise the number of distinct new values; chosen values join the pool; repeat | Joint selection is a real mechanism: 11–40 % fewer new values than independent minima (scored_0008 W=40: 87 → 60). After fixing an enumerator bug (table-cheap targets returned one tree only) it **re-finds the reference exactly** where the reference's tail cones are within slack (scored_0008 W=60/80: 102 = 102, scheduled and referee-valid). It does **not beat** it: scored_0008 W=40/50 +2/+1, scored_0791 W=80 +3 (also with slack 2, depth 7: 782 s), W=60 +6. The reference tails share values whose cones cost c*+2 (one at depth 8), outside a slack-1 enumeration. |
| 17 | 21 Dec | `experiments/scaffold_complete.py`: keep the best program's values before its first target (the scaffold), complete all targets greedily with exact MITM | scored_0791 (scaffold 38): 125 + 2 stuck vs 117. Greedy completion wastes what joint selection saves. |
| 18 | 21 Dec | `src/hidden.cpp` (Pollard-rho on t − r, \|r\| ≤ W) + `experiments/hidden_census.py`: are there hidden divisors d with t_i = q_i·d + r_i for ≥ 3 targets? Surprise = Poisson tail, threshold = max over random-target null replicates | **Structure exists statistically**: top surprise beats the null on 0001, 0008, 0791, 0003, 0111, 0314, 0416 (e.g. 0008 11.4 vs 6.9) and massively on some shared/multiplicative puzzles (0307, 0651, 0006, 0575: dozens of groups). Independent puzzles: mostly nothing. Many significant groups are absent from the best programs. |
| 19 | 21 Dec | `experiments/starts_depth.py`: min depth of each target from the starts alone, real vs random | Every real and random target needs > 10 ops from the starts (K = 10). No short generator programs hide in the targets. |
| 20 | 21 Dec | `experiments/hidden_exploit.py`: cost the hidden route cost(d) + Σ[cost(q) + cost(\|r\|) + 1 + (r≠0)] (exact MITM over the 45 most-used values) vs the targets' private cones today | **No gain anywhere**: 0008 14–20 vs 5, 0003 23–35 vs 3–10, 0111 27–30 vs 3–10, 0314 13–20 vs 2. The divisor groups are real but building d, the quotients and the residues costs 4–6 per target; the best programs already pay ~1–2. |
| 21 | 21 Dec | `src/rank.cpp` + `experiments/scaffold_rank.py`: can an Hcub-style exact distance score (drop in distance to the open targets once a value is added, value as an operand of a target's final op or one level below, horizon 5 ops) recognise the values the best programs chose? Real register contents as pool, rank of the chosen value among 400 random one-op alternatives, 12 puzzles (4 per family), 940 steps. `experiments/partner_timing.py`: for early shared values that are direct operands of a target's final op, when is the partner built? | **Late steps visible, scaffold blind.** Chosen values with a positive score: late shared 0.91–0.93 (mixed/shared), 0.60 (independent); **early shared (first third) only 0.23–0.32**, random alternatives 0.05–0.10; top-5 % hits early 0.19–0.20. Early scaffold values are *not* deep: height 1 (direct operand of a target) 136, height 2 141, height 3+ 40. They are invisible because **the partner in the target's final op is built later in 86–90 % of cases, median 53–70 steps later**. Early values are small (median 10–19 bits), partners near target size (26–40 bits; targets 32–47). So a step-by-step builder (greedy, beam, Hcub) cannot see the scaffold; the programs are designed backwards: a small-number dictionary first, target-sized partners late, target = partner op small. |
| 22 | 22 Dec | `src/swap.cpp` + `experiments/dictionary_swap.py`: is the early dictionary (everything before the first target) generic or tuned? Replace it by random one-op values of matched bit length, rebuild the rest with `grow` and no reference fallback (stuck target = 7 ops), vs the original dictionary | **Tuned on mixed/shared, open on independent.** Random − original: mixed +38.8 (se 6.6), shared +37.1 (se 6.8), no random dictionary better in 8 puzzles (5 each). Independent: +4.8 (se 9.7), not usable (scored_0774, 32 targets, all stuck; others only 3 tours). Caveats: the rebuilder ends ~29 above the best programs even with the original dictionary; the `none` arm is mostly all-stuck and its penalty of 7 is too low, so ignore it. Takes ~2m15s at the default settings. |
| 22b | 22 Dec | exp 22 repeated on 8 more independent puzzles (28–31 targets, seed 2, `bin/swap 3 4 2`, 4 random dictionaries each) | **Weakly tuned.** 5 puzzles where every arm finished (0677, 0688, 0875, 0248, 0776): random − original +12.5 (se 2.3), no random dictionary better, vs +37…39 on mixed/shared. The other 3 (0845, 0771, 0249) had stuck targets and are excluded (flat charge of 7 is too low); only 3–7 tours per arm. Independent puzzles are the least tied to their dictionary, so the most promising place for a from-scratch (melt-and-cool) search. |
| 22c | 22 Dec | (main session; same question as 22, different measure) `experiments/dict_tuned.py` (+ `dict_swap.py`, a full joint-decoding rebuild per arm: too slow and memory-hungry, >4 GB at pool 129, stopped after scored_0008): is the early dictionary (all values before the first target) generic or tuned? Exact min cost (depth ≤ 6, 7 = farther) of each target from starts + dictionary: original dictionary vs real targets, vs random targets of the same bit lengths (3 reps), and random size-matched dictionaries vs real targets (3 reps); 11 puzzles (scored_0265 stopped after 30 min) | **Tuned, on every puzzle.** Real targets are 0.65 ops closer to their own dictionary than to a random size-matched one (min 0.18, max 0.97; a lower bound, the cap at 7 compresses it), and 0.66 closer than random targets are to the same dictionary. For random targets the original dictionary is no better than a random one (mean difference −0.01, max 0.17). So the dictionary carries information about these specific targets; "generic dictionary + search only the visible late phase" is ruled out. Full rebuild (scored_0008): first round reaches 27/28 targets from the original dictionary, 12/28 from a random one. |
| 23 | 22 Dec | `src/melt.patch` (public triwalk + melt-and-cool, forgets the incumbent; `--tabu` = reference values may leave but not return) + `experiments/melt_kick.py`: can annealing escape the current basin? | **Escape works, but the other basins found are worse.** (a) Heat alone does not escape: at up-move probability 0.3–1 the set grows (147 → 229) around the old core and overlap rises again on cooling (0688 74 → 92, 0139 94 → 116). (b) Tabu for the whole run does escape on 0082 / 0190 (0–2 of 63, 1–6 of 76 old values left) but ends +12–17 % longer, and time barely helps: 0082 104–107 at 7 s, 108 at 28 s, 104 at 100 s (ref 92); 0190 120–123, 120, 121 (ref 106). Few seeds. (c) Lifting the ban after 10–40 %: 0688 and 0139 regain the old values (0688 about 38 → 95 of 119) and the old length = one funnel; 0082 / 0190 reach the old length or within 1–5 with only 40–80 % of the old values = many near-equal solutions. 4 puzzles only. (d) Paired test, 28 puzzles with a published shorter length, 8 s per arm: plain annealing saved 0, ban-and-lift saved 0 (end − ref +0.32 vs +0.68). Too short to exclude rare gains. |
| 24a | 22 Dec | fleongg's slow-cooling engine (`gcg.cpp`, Apache 2.0, not committed) from its rough non-public starts, 8 puzzles, one seed, 25 s per run, 1 thread each | **Best engine so far; adopt as base.** Mean excess over our bank +15.9 % → +7.9 %; scored_0174 143 → 115 = best known. Our own exp 23 melt was still +13–14 % after 100 s (other puzzles). No new best. All newly downloaded public files together add 0 to the bank. |
| 24b | 22 Dec | `experiments/waypoints.py`: do independent runs agree on intermediate values ("waypoints", in >= 4 of 6 runs), and does locking them help? 13 puzzles, 6–8 s runs; phase 2 on 6 puzzles x 3 seeds | **Real on one puzzle, not general at this run length.** 0174: 15 of 27 waypoints are in the best known program (never shown to the search) vs 8 of 321 once-only values and 8 of 110 start values. Elsewhere waypoints are mostly leftovers of the common start (0–7 new values per puzzle; 0174 has 12) and match the best program about as rarely as the start does. Locking waypoints vs nothing: −0.07 % (se 0.43); vs locking random values: no clear difference (+0.55 %, se 0.70 for random − free). Limits: all seeds share one start and 6–8 s does not forget it, so long independent runs could still show waypoints. |
| 25 | 22 Dec | `experiments/waypoints_long.py`: waypoints between runs from 3 separately built starts (2 seeds each, 600 s per run, `gcg.cpp`), values already in any start excluded | **Fixed waypoints are a property of a few puzzles, not a general guide.** 0174 (mixed, 3.6 instr/target): all 6 runs reach 115 = best known, overlap between different starts 58 %, 45 values common to all three start groups; but the public 115 shares only 25–33 %, so there are at least two solution families. 0549 (shared): runs reach 100–103 (best 99) yet overlap only 10 % = many different near-best solutions. 0076 (mixed): 135–139 (best 128), overlap 6 %. 0576 (independent, 5.4 instr/target): 160–164 (best 151), overlap 1 %. Waypoints in the best known program: 12/59, 2/18, 1/8, 0/1; one-start-only values: 3/73, 8/315, 3/509, 1/569. No new best. **Time scaling is poor on the hard puzzles:** 60x more time (10 s → 600 s) moved 0576 from 163–167 to 160–164. More compute with the same moves will not close the gap; next: a stronger (multi-target) move. |
| 26a | 22 Dec | `src/joint_inc.h` + `tools/build_joint.py` + `experiments/joint_move.py`: joint repair inside slow cooling. Free 2–3 values that hang on one helper together, rebuild them with the fewest new values (shared value, one built from the other, or combined separate repairs). 12 hard puzzles x 2 starts, paired, 30 s per run, joint share of repair attempts 0 / 5 / 20 % | **No gain at equal time.** Excess over best 10.03 / 9.95 / 10.33 %; vs 0 %: −0.07 pp (se 0.32) and +0.31 pp (se 0.31). A joint attempt gains ~2x as often as a single repair but costs ~10x the time. scored_0129 never left its start in any arm except one run (−1). Follow-up: 26b. |
| 26b | 22 Dec | same, seed 2, 12 hard puzzles x 2 starts (new random draw, some puzzles overlap with 26a), time compensated: 0 = 30 s; 0x3 = 90 s; 0.2x3 = 90 s with 20 % joint attempts (single repairs 5.6M / 18.4M / 6.4M, so 0.2x3 = the 30 s engine plus 1.27M nearly free joint attempts) | **The move itself does not help, not just its speed.** Excess 9.01 / 8.19 / 8.94 %. Free joint attempts vs none: −0.07 pp (se 0.24). Same 60 extra seconds spent on ordinary moves: −0.81 pp (se 0.30). Joint vs ordinary at 90 s: +0.74 pp (se 0.32, worse). So speeding this move up is not worth it. Scope: groups of 2–3 values sharing one helper, at most 4 new values, 30–90 s runs; larger groups are untested. |
| 27a | 22 Dec | `experiments/gc_arms.py` (paired runner, keeps every program in `runs/gc_runs.jsonl`): start temperature shi = 1 / 4 / 12 / 40 of the slow-cooling engine, 12 hard puzzles x 2 starts, 90 s | **Hot starts forget the start at no measurable cost.** Start values kept 46 / 23 / 8 / 5 %; excess 9.84 / 10.02 / 9.15 / 9.38 %; vs shi=1: +0.17 (se 0.52), −0.69 (0.58), −0.46 pp (0.72). None is significant at 90 s; 600 s repeat of 1 vs 12 follows. In 14 of 16 runs on scored_0129 and scored_0207 (independent) the final value set had no 48-register program, so registers, not values, are the limit there (their excess is overstated). |
| 27b | 22 Dec | same runner, shi = 1 vs 12 at 600 s, 8 of the 27a puzzles (register-limited 0129 and 0207 left out, also 0045 and 0708) x 2 starts, seed 3 | **Hot start wins clearly once it has time to cool.** Excess 8.48 % -> 5.56 %; −2.92 pp (se 0.81), 12 better / 2 equal / 2 worse. Start values kept 26 % vs 4 %. Mean length on these 16 starts: shi=1 160.3 (90 s) -> 156.8 (600 s); shi=12 158.7 -> 152.6. So exps 23-26, all run at shi=1, compared moves in a regime still held by the start. Still no new best: these are runs from rough starts. |
| 27c | 22 Dec | 27b plus shi = 40 at 600 s, same 8 puzzles x 2 starts | **shi=40 is at least as good as 12.** vs shi=1: −3.80 pp (se 0.77), 15/0/1; vs shi=12: −0.88 pp (se 0.65), 9/0/7, not significant. **First new best from a rough start: scored_0275 135 -> 132, bank 124,129.** (Percentages in this row use the new bank.) |
| 28 | 22 Dec | `experiments/crossover.py` + `tools/build_cross.py`: cool the union of two independent 600 s shi=12 programs for 300 s, vs reheating the better parent alone; 8 puzzles, 1 seed, shi 1 and 4 | **No gain from pooling.** Independent runs share only 2-11 % of their values. Child vs better parent: union +1.75 / +1.03 %, better parent alone −0.06 / +0.15 %. Union minus alone +1.81 pp (se 0.70) at shi=1, +0.87 (se 0.83) at shi=4. One failed placement counted as unchanged. |
| 27d | 22 Dec | same runner, shi = 40 at 3300 s, the 8 puzzles of 27b x 1 start, seed 3 | **Longer cooling still helps.** Mean excess over the bank 3.00 % vs 4.98 % at 600 s (−1.98 pp, se 1.17). No new best; scored_0332 equals the bank (126) from a rough start. Start values kept 4 %. Every final set had a 48-register program. But 5.5x the time: against the better of two 600 s runs (3.68 %) it is only −0.67 pp (se 1.09), see 27e. |
| 27e | 22 Dec | same 8 hard puzzles, shi = 40, 600 s, seed 4 x 2 starts, pooled with the 600 s runs of 27c: best of four 600 s runs (2400 s) vs the one 3300 s run of 27d | **A tie: splitting the time does not matter much here.** Single 600 s run 5.00 %, best of four 3.16 %, one 3300 s run 3.00 % (vs best of four −0.16 pp, se 0.77; note the long run also had 1.4x the time). Same picture as E10 on easy puzzles. No new best. Extrapolation (weak, two points): ~0.8 pp per doubling of time, so an average hard puzzle needs roughly 12 core hours just to equal the bank. |
| 29 | 22 Dec | New public programs (ishankarnick frontier 123,909, takuyakataiwa22fb055 123,910; both Apache 2.0) merged after replay: 1000/1000 valid, **bank 123,905**. Where are the wins? Registers needed at once by our old program, big puzzles only | **The new wins sit where registers are tight.** Old program needs 47-48 registers at some step: 287 puzzles (55331 instructions), 132 improved, 179 saved. Fewer than 47: 563 puzzles (64255 instructions), 30 improved, 40 saved. takuyakataiwa's notebook only replays programs, the method is not described. Inference, not proven: a search that keeps the 48-register limit in view while it runs. Our engines ignore registers and lose many final sets at the scheduling step (27a, E13). |
| 30 | 22 Dec | `src/regwalk.cpp` + `experiments/reg_arms.py`: own annealer on ordered programs, 48-register limit enforced at every move (add, remove, reorder, switch derivation). 12 register-full puzzles with a known shorter program, start = old bank (124,127), 240 s, hi = 1 and 10 | **0 of 24, but this says little about registers: the engine could not melt.** 86-100 % of the values kept, even at hi = 160 or with 90 registers while hot. Do not read it as "register-aware search fails". Cause: exp 32. |
| 31 | 22 Dec | `src/barrier.cpp` + `experiments/barrier.py`: lowest path from our old value set to a shorter one, using only values of old and known new program, steps = add a value / drop values, registers ignored. 162 pairs | Median wall +8 instructions (54 % at 8 or less), and still 8 when the path may stop at the first shorter program. **Loose upper bound:** the 280-ideas notebook gets 4 (add/remove steps) from CP-SAT-minimal changes, so our beam does not find the smallest change. Use their number. |
| 32 | 22 Dec | What makes slow cooling forget its start? `bin/gcg`, shi = 40, 40 s, rebuild move off / on (`--rb 0` / `0.5`), 2 rough starts | **The rebuild move does all the melting.** Helpers kept: 86 % / 59 % without it, 3 % / 10 % with it. Adding and removing spares alone leaves the core intact even with 75 removable values present. A version of the move limited to the present order does not melt either: relations must be usable in both directions (x = a + b also gives a = x - b), so the order must be free to turn around. |
| 33 | 22 Dec | **`src/regcool.cpp`** (`tools/build_regcool.py` -> `bin/rc`): the unchanged gcg moves at full speed, register limit inside the cooling. After each small batch of moves the order is repaired from the old order; a batch that does not fit is undone; the limit starts loose (r0) and tightens to 48; batch size adapts | First check, one 40 s run each from rough starts: scored_0275 melts fully (22 % of values kept incl. targets), 148 -> 146, always placeable, layout < 1 % of the time. scored_0129 (heavily register-bound) does not: 78 % kept, no fit at the end. Self-checks passed. **Running (rc1): 12 puzzles of exp 30, 240 s, three temperature settings.** |
| G1 | 22 Dec | **Genetic algorithm (branch `claude/elegant-euler-zhbik0`).** `src/ga_inc.h` + `tools/build_ga.py` (plan=6 in the slow-cooling engine), `experiments/ga_arms.py`. Mutation = short cooling of one member; crossover = cooling restricted to the union of two value sets, so every differing part is chosen separately (partition crossover, as GPX for the TSP). E16 test bed, 24 puzzles, 30 s, 5 arms | 0 of 120 runs improve. **The two GA arms of this run are void:** the crossover operator was too cold (G3). Repeated as G8. |
| G2 | 22 Dec | `experiments/ga_exact.py core`: smallest edit (values added + dropped) of the old program that already saves one instruction, inside the union of old and new program, all triangles allowed (CP-SAT) | 28 pairs, 13 with the final model solved to optimality: **21-61 changes, median 29**, about half in, half out. Agrees with the 280-ideas notebook (#195b, median 27). No smaller gain exists inside the two parents: the gain is one piece, so there is nothing for a partition crossover to pick out. |
| G3 | 22 Dec | Positive control: old program + exactly the values the edit needs | Old operator: 0 of 13 (bug: adds drawn from values already present, about 10x too cold). Repaired: **11 of 13 found within 8 s, one crossover takes 0.2 s.** The two misses are register limits. So the operator works if the genes are there. |
| G4, G7 | 22 Dec | Dose-response: same, with part of the needed values removed; crossover plus ordinary mutation, 15-20 s, 13 puzzles | **A cliff.** All needed values: 8 of 13. One missing: 3 of 26. Two missing: 2 of 26. 75 / 50 / 25 % present: 0 of 13 each. Good parts are worth almost nothing until the set is complete, which is the opposite of what a GA needs. |
| G5 | 22 Dec | `tools/gene_pool.py`: all versions of the public datasets (about 2,000 versions, 9.5k distinct programs within 12 of the bank, median 10 per big puzzle). `experiments/ga_genes.py`: are the needed values in there? Then crossover of the bank with all lineages, 850 big puzzles, 5 s each | **Public programs hold only 16.6 % of the needed values, never all of them (0 of 27 puzzles).** 13,478 pair crossovers + 6,702 whole-pool grafts: **0 own gains.** Eight children were shorter than both parents, all in lineages worse than the bank. Side result: newest goodpjw2008 version (@1121, @1122) had two shorter programs, merged: **bank 123,903** (0594 197 -> 196, 0546 136 -> 135; public work, not ours). |
| G6 | 22 Dec | From rough starts, 12 puzzles, 90 s, one seed: one hot cooling / 4 coolings + mutation / the same + crossover / siblings (one trunk cooled to s = 1, then 4 branches sharing about 50 % of their values) + crossover | **No effect of crossover.** Excess 8.97 / 8.76 / 8.62 / 9.24 %, se of the differences about 0.7. 729 crossovers, none shorter than both parents, also not between siblings. Effects below about 1.5 pp would not be visible here. |
| G8 | 22 Dec | G1 repeated with the repaired operator: population of 6, 25 s, 24 puzzles, with and without crossover | 0 of 24 in both arms; 959 crossovers, 528 new equal programs, none shorter. |
| G9 | 23 Dec | **Generator of linked value sets** `src/gen.cpp` (one equal-length rebuild or swap that creates a value + one rebuild that uses it and gets one shorter; exact closure check). Positive control `experiments/gen_plant.py`. Old bank 124,127, the 164 big puzzles with a known shorter program, 40 s each | Planted savings: 24 of 24. **Real puzzles: 0 of 164.** |
| G10 | 23 Dec | `gen --walk`: many equal-length moves, full search every few moves (16-23 new values away from the start after 30 s) | Planted 24 of 24. **Real: 0 of 164** (82 puzzles at 30 s, 82 at 20 s). |
| G11 | 23 Dec | `gen --reach`: largest number of new values that must arrive together inside 11 known smallest edits (greedy pruning, so upper bounds; only routes inside that edit) | 10 of 11 decomposed. Never longer than the start: 5, 7, 5, 9, 5, 7, 5, 10, 9, 8 values at once; in 5 of 10 several values are rebuilt jointly. One longer allowed: 4-6; two longer: 3-5. |
| G12 | 23 Dec | `gen --deep`: one value that frees >= 4 helpers rebuilt with one fewer (3-5 new) | Planted (3-4 new helpers) 16 of 16. **Real: 0 of 164** (30 s each; 1,485 of 1,915 values tried, 47 puzzles not finished). 2.0M rebuilds looked one shorter, but the new value they use can only be paid for with a helper the rebuild already counts as its saving (checked on the four puzzles with most of them: 1,586,800 of 1,586,800). Not covered: a 3-helper swap followed by a 4-new-helper rebuild, the shape of the 0129 win (E21). |
| G13 | 23 Dec | Would going longer on the way help? `experiments/clump_cost.py`: number of candidates at each step when the linked block of 10 known smallest edits is added one value at a time, guided by the number of relations to the program | **No visible trail.** Until the last one or two values each has mostly just one relation, like 36,000-84,000 other values; blocks of 5 cost 61-65 bits in sequence, larger ones 80-142 (any order of the block works, so about 7 bits less for blocks of 5). Each extra instruction allowed only removes one value from the last jump (G11). |
| G14 | 23 Dec | `gen --star`: a value costing 1-3 instructions that shortens several rebuilds at once, exact join over all possible values. Planted `experiments/star_plant.py` | Planted 23 of 24, but `--walk` solves 24 of 24: relations are reversible, so the shared value can be made from one of its targets for one instruction and the longer detour is not needed. **Test bed: 0 of 164** (10 s each). |
| G15 | 23 Dec | Drift engine allowed to be +0 / +1 / +2 longer (`tools/build_pocket.py`, `DR_XS`), same time per arm, 164 puzzles of the old bank, 10 s each | +0: 0, +1: 0, +2: **1 of 164** (scored_0036, 215 -> 214, replay-validated; the bank already has 214). Repeats on 0036 with 16 other seeds: +0 0, +1 2, +2 2 wins. 64 further seeds on 0036: **+0 0 of 64, +2 8 of 64** (Fisher p = 0.006). Whole test bed again, new seed, 20 s: +0 0 of 164, +2 0 of 164. So allowing +2 helps clearly on one puzzle, but over the bed it is 1 win in 1.4 core hours against 0: not shown to help in general. |
| G16 | 23 Dec | The +2 walk on the current bank (123,897), all 850 big puzzles, 20 s each (4.7 core hours) | **0 of 850.** The engine reported 259 -> 258 for scored_0051, but that is not a win: it counts distinct values, and the program (still 259) computes one value twice for lack of registers. One shorter set each found in two blocks of 0258, not placed in 48 registers. The +2 walk is not worth more CPU as it is. |
| 33 | 22 Dec | **`src/regcool.cpp`** (`tools/build_regcool.py` -> `bin/rc`): the unchanged gcg moves at full speed, register limit inside the cooling. After each small batch of moves the order is repaired from the old order; a batch that does not fit is undone; the limit starts loose (r0) and tightens to 48; batch size adapts | First check, one 40 s run each from rough starts: scored_0275 melts fully (22 % of values kept incl. targets), 148 -> 146, always placeable, layout < 1 % of the time. scored_0129 (heavily register-bound) does not: 78 % kept, no fit at the end. Self-checks passed. Main test: exp 34. |
| 34 | 22 Dec | regcool (`bin/rc`) on the 12 puzzles of exp 30 from the old bank, 240 s, one seed: hi = 1 (30 s blocks), 4 (60 s), 40 (one block, r0 = 120). Reference: `bin/gcg` shi = 40, 300 s, 6 of these puzzles | **0 of 36 improved.** hi = 1 mostly returns to the start length, hi = 4 ends 0-9 longer, hi = 40 ends 6-29 longer, or without a 48-register fit on 5 of 12. On scored_0725 and scored_0671 every batch was undone (never moved, so these 6 runs test nothing; cause not looked into). The reference gave no 48-register program on 5 of 6 and +18 on the sixth: regcool fixes much of the fitting, not the search. |
| 35 | 22 Dec | `src/conefast.cpp` (`experiments/cone_search.py --fast`): the engine session's cone rebuild (E20) as a fast vectorised lookup, 5-helper shapes +-a+-c+-o, +-y+-c*o, +-y+-d1*d2. Check: 24 planted rebuilds. Then all 199 cones with 6 helpers in the old bank (124,127), all shapes, one round | Planted: 24 of 24 found. About 1-16 s per cone on one core. **Real cones: 0 hits in 199.** Rough chance estimate from 4 sampled cones (lookups x density of two-step values near X) was ~4 hits, probably too high. So the rebuild alone gives nothing on programs as they stand; it needs equal-length moves first (as E20 says), then a new search from each variant. |
| 36 | 22 Dec | `experiments/drift_cone.py --fast`: equal-length drift (3 s, E18 walk) alternated with the fast cone rebuild on every changed 6-helper cone (35 % sample of one shape family per search), 10 rounds. Bed: the 76 puzzles with a 6-helper cone in the old bank and a known shorter program; start = old bank | **0 improved** (all 76 finished), 1535 cone searches, 2.3 core hours, 7-41 values different after each drift. Fits E20b: the rebuild needs one specific earlier change that creates the missing value; random drift does not hit it. Stopped as a lottery. |
| 37 | 22-23 Dec | `experiments/knockout.py`: hot slow cooling (shi = 40, forgets the start) on all 111 big puzzles with >= 3.5 instructions per target and at most 45 registers needed; 220 s for all, then 900 s for those closest to our best | **0 shorter; stopped after 28 of 40 runs of stage 2.** 220 s: mean excess 3.36 %, 6 of 111 equal our best. 900 s on the 28 closest: mean +1.46 instructions, their selected 220 s runs had +0.86 (selection by luck inflates the first number, so this is no proof that time hurts, but time shows no gain). 0072, 0102, 0465, 0693 reach our length in both runs: probably little left there. "Closest to our best" is a poor filter: it picks finished puzzles. |
| 38 | 23 Dec | `experiments/pool_cone.py --drift 5` (`experiments/exp38.sh`): the engine session's two-step rebuild (E22: equal-length rebuilds of target cones -> pool of new values -> cone with one helper fewer), but from a different equal-length program each pass (5 s drift, bin/gcp). Pass 1: all 194 puzzles with a cone >= 5; passes 2-3: the 87 with a 6-cone | **1 win: 0067 246 -> 245** (6-cone rebuilt with 5 after 24 values moved). Pass 1: 194 puzzles, 782 cones, 4.7 core h; pass 2: 87 puzzles, 524 cones, 2.8 core h, 0 wins; pass 3 stopped after 9 puzzles. About 1 win per 8 core hours: useful as background work, no way to a 4 % gain. Larger pool (`--all_w 1 --K 100 --pool 300`, 4 puzzles) gives only 40-60 usable values per cone at much more time, dropped. |
| 39 | 23 Dec | **Population cooling** (`plan=7` in `tools/build_drift.py` -> `bin/gcpop`, `experiments/pop_cool.py`): 8 coolings side by side on one core, 24 temperature steps, after each step below s = 12 the 2 longest (pruned) are replaced by copies of the 2 shortest. The 8 hard puzzles of 27b-27e, 2400 s in total each; baseline with the same total time: best of four 600 s runs (27e, 3.16 %) | **Promising, not proven.** p8 (n=8, k=2, seed 3) against best of four 600 s: 0012 171/170, 0054 178/175, 0076 132/133, 0148 **154**/165, 0154 143/144, 0275 136/132, 0294 140/142, 0332 127/128: 5 shorter, 3 longer, mean excess over the present bank 2.64 % vs 3.33 % (the 3.16 % in 27e was against the older bank); without 0148 3.02 % vs 2.79 %. Nearly all of the gain is 0148 (reaches our bank length from a hot start; without it the sum over 7 puzzles is +3 instructions, i.e. slightly worse). No new best. One seed. The 8 copies end within 1-6 instructions of each other. **Control without copying** (`k=0`, arm c8, seed 3, same time): 0012 168, 0054 185, 0076 134, 0148 161, 0154 144, 0275 136, 0294 140, 0332 128 = 3.89 %. So copying helps at equal n: 5 shorter, 2 equal, 1 longer, 15 instructions in total (without 0148: 3.02 % vs 3.80 %). But 8 short runs without copying are worse than 4 longer ones (3.33 %), so the net gain over the plain best-of-four is still open. **Second seed of p8:** **0012 163 = new best (bank 166, -3) from a hot start**, 0054 177, 0076 134, 0148 164 (the 154 of seed 3 did not repeat), 0154 143, 0275 134, 0294 140, 0332 128 = 2.88 % (0012 still counted against 166). Two seeds of p8: 2.64 and 2.88 %, best of four 600 s 3.33 %, no copying 3.89 %. So copying looks better in both seeds, on 8 puzzles with large seed-to-seed spread; 1 win in 16 runs (10.7 core hours). **Next, running** since 08:55 UTC: seed 3 on 8 puzzles not used before (random order of the 37 puzzles with a rough start and a bank length of at least 110, list in `runs/pop_fresh.txt`, shuffle seed 39), to measure how often it beats the bank. First 4: **0756 137 = new best (bank 138)**, 0229 131 and 0174 115 equal to the bank, 0438 184 (bank 170). Last 4: **0382 128 = new best (bank 129)**, 0965 179 (176), 0491 174 (165), 0982 value set 282 without a 48-register program (252). **Size decides:** the 4 fresh puzzles with a bank up to 140 gave 2 wins and 2 ties, the 4 with a bank of 165 or more none (+3 to +30). Over all p8 runs with a bank up to 140 (0154, 0076, 0275, 0294, 0332 twice each, plus these 4): 2 wins and 2 ties in 14 runs = 9.3 core hours. 400 puzzles have a bank length of 90-139: about 267 core hours for one run each, very roughly 60 instructions at that rate (2 wins only, so very uncertain). **Next 8 of the list:** **0161 137 = new best (bank 139)**; others longer: 0860 132 (127), 0757 120 (116), 0080 137 (135), 0098 177 (173), 0917 201 (192), 0764 182 (179), 0802 173 (156). Bank up to 140, all p8 runs: 3 wins (4 instructions) and 2 ties in 18 runs = 12 core hours; fresh puzzles only: 3 wins and 2 ties in 8. Bank above 140, fresh: 0 wins in 8. So the 400 puzzles of 90-139 would give very roughly 90 instructions in 267 core hours. On the long puzzles the shortest copy stops improving after about step 16 of 24 (s about 0.1). |
| 40 | 23 Dec | Schedule of exp 39: arm q8 = shi 20 -> slo 0.08 instead of 40 -> 0.01 (same n, k, seg and 2400 s, so about 1.5x the time per factor of temperature), seed 3, paired with p8 on 0438, 0491, 0917, 0098 (long) and 0860, 0757, 0161, 0080 | **Probably a little better, not significant.** q8 / p8: 0438 177/184, 0491 175/174, 0917 202/201, 0098 173/177, 0860 130/132, 0757 117/120, 0161 142/137, 0080 **134**/137: 5 shorter, 3 longer, 12 instructions in total, -1.01 pp (se 0.87). **0080 134 = new best (bank 135)**; 0098 equals the bank (173), the first long puzzle to do so. The curves now keep falling slowly until the end. q8 is the default from here. **8 more fresh puzzles with q8** (bank up to 140): **0608 133 = new best (bank 135)**, the others 1-4 longer: 0740 113 (112), 0708 138 (134), 0201 136 (132), 0059 124 (122), 0105 139 (136), 0516 140 (137), 0185 125 (124). All p8 and q8 runs with a bank up to 140: 5 wins, 7 instructions in 30 runs = 20 core hours. |
| 41 | 23 Dec | Pilot for a large run: 363 of the 400 puzzles with a bank of 90-139 have no public rough start, so they must start hot from our own bank program. q8 seed 3, 2400 s, on the first 8 of a random order of these 363 (`runs/pop_bank.txt`, shuffle seed 41) | **Running** since 14:18 UTC. |
| E1 | 22 Dec | `src/tri.cpp` (needs AVX-512): own engine. a+b=c and a·b=c are undirected triangles, so one pair table serves forward ops and inverses; bit-parallel dominator sets (`D[v]` = values v cannot be derived without) test **all removals for all targets at once**, exactly. From the bank: single swaps, 171 gap puzzles, 8 s each | **0 saved.** Bank programs are swap-optimal at this run length, also where a shorter program provably exists. From scratch the engine is **not competitive on big puzzles**: +62 % over the bank after 4 s growth + 7 s annealing (4 puzzles, 2 seeds). |
| E2 | 22 Dec | Coupled pair move (`--pp`): insert w1 and a w2 built from it, drop >= 2 values, exact joint test | **From scratch on 13 small puzzles (6–18 targets): −4.6 pp (se 1.2), as much as 4x run time (−4.1, se 1.3).** Best rate about 0.3 (0.7: no better; 1.0 with 20 tries: worse). **No clear gain on big puzzles** (+0.4 se 0.8 at 0.3; −0.6 se 0.2 at 0.8; 4 puzzles, 2 seeds). From the bank: 0 saved on the 171 gap puzzles (7 s) and on 134 small puzzles (1.3 s). |
| E3 | 22 Dec | Joint multi-target move (`--lns`): detach k related targets, re-anneal the rest, attach them again by exact tiered MITM (3–6 new values), accept by temperature | **No gain found.** From the bank, k <= 5, 9 s: 0 saved on 32 gap puzzles. From scratch on 0174 (one seed, 35 s): k<=1 159, k<=3 159, k<=6 164 (bank 115). Early "143" readings were a bookkeeping bug (partial programs counted), fixed. |
| E4 | 22 Dec | Growth (`--grow`: targets enter one by one, annealing in between) vs a rough complete start; population search (`--ga`: child = union of two parents, cooled) | Growth: 0174 172 vs 187–190 (one puzzle), and its programs fit 48 registers. Population: no better than one long run at equal time (+0.3, se 0.9; 13 small puzzles). |
| E5 | 22 Dec | `--probe` + `experiments/plateau_features.py`: at constant length, which state features predict that a shortening insertion exists? 8 features, counted exhaustively | **No useful guide.** Triangle surplus does not predict it (corr −0.03 small, +0.03 big), which fits the triangle bonus (`--lam`) showing no trend. Best: number of available swaps on small puzzles (+0.24, se 0.02); on big puzzles nothing above 0.13 (6 runs only). |
| E6 | 22 Dec | Side results of the same engine: plateau guide, one-triangle values, rough starts, temperature | **All negative or descriptive.** Triangle bonus `--lam` 0.1 / 0.25 / 0.5: no trend (one seed, puzzle sets not identical, so weak evidence). Also proposing values with a single triangle (`--p1 0.3`): +0.4 pp (se 1.3). Rough complete starts are far too long (0174: 226–241 values, stuck at 187–190 after 10 s). |
| E7 | 22 Dec | What happens at a constant number of spare values (0174, `--z0 = --z1 = 20`)? | **The search does not forget its start.** From the bank program the length settles at about 142–147; from a rough start at about 250, same temperature, 6–12 s. On two small puzzles (best 33 / 35) a mean of 15 spares inflates the set to 57–68: large sets win by sheer number, so heat does not lead to better basins. Short runs, 1–2 puzzles. |
| E8 | 22 Dec | Engineering notes for whoever continues `src/tri.cpp` | Tier census of the exact attach on 0174 (growth): 1 target with 3 new values, 8 with 4, 13 with 5, 5 with 6. Speed: 5–16k accepted swaps/s on big puzzles, 35–95k on small. Two bugs made false gains look real before they were fixed: partial programs counted as best, and a stale free-set in the pair move that dropped targets. `--check N` now verifies tables, targets and derivability; use it after every change. |
| E9 | 22 Dec | `experiments/gc_arms.py`, shi = 1 vs 40 on 12 **easy** puzzles (< 3.9 instr/target; this class is 387 puzzles, 38.4k instructions), 240 s, 1 start, seed 11 | **Hot start helps here too, and much sooner than on hard puzzles.** Excess over best 3.63 % -> 1.10 %; −2.52 pp (se 1.30), 6 better / 6 equal / 0 worse. The mean leans on scored_0420 (137 vs 119). Hot runs matched the best known length on 3 of 12 (0757, 0174, 0760), none beat it. Follow-up: E10. |
| E10 | 22 Dec | Same 12 easy puzzles and starts, shi = 40: one 960 s run vs four 240 s runs (seeds 11–14) | **Two new bests, both from the 960 s runs: 0757 118 -> 117, 0574 92 -> 91.** Excess over the new bank: single 240 s run 1.50 %, best of four 0.85 %, one 960 s run 0.75 % (vs best of four −0.10 pp, se 0.19: a tie; vs a single run −0.75 pp, se 0.28). **Returns flatten close to the bank:** on 0420, 0116, 0174, 0178 all 5 runs ended at the same length, on three of them 1–2 above the bank (one start per puzzle). Yield: 2 instructions for about 6.4 core hours. If the 960 s yield held, all 387 easy puzzles (103 core hours) would give very roughly 65 instructions; that rests on 2 wins only. |
| E11 | 22 Dec | `tools/sweep.py`: 24 random easy puzzles (not the 12 of E10), shi = 40, 960 s, 1 seed, started **from the bank program** | **0 improved.** 14 of 24 came back to exactly the bank length, 10 ended 1–2 above. Some of these ties may be the old program surviving: in 100 s runs from the bank, 29–68 % of its helpers were still in the end state (4 puzzles; not measured at 960 s; from rough starts 1–28 % of the start survives). With E10: 2 instructions from 36 puzzles at 960 s, so about 20 for the whole easy class, not the ~65 guessed in E10. |
| E12 | 22 Dec | Helper overlap between the five E10/E9 hot runs and the bank, puzzles where all runs end at one length | **No single missing move.** 0178: five runs, all 66 helpers, only 4–16 in common pairwise and 3–7 with the bank (64 helpers). 0116: all 52, 2–18 in common pairwise (bank 51). So unrelated programs land on the same length, which points to a floor for this kind of search, not one trap. 0420 and 0174 do share a core (41 and 45 helpers in all five runs). |
| E13 | 22 Dec | `tools/sweep.py`, 12 random puzzles with >= 6 instr/target (197 puzzles, 41.7k instructions), from the bank, 300 s, shi = 1 vs 40 | **0 improved in either arm.** shi = 1: never below the bank, 52–88 % of the end state's helpers still from the bank (6 puzzles with a program). shi = 40: the shortest value set **with registers ignored** is still 6.8 % above the bank on average (1.3–13.0 %), and on 9 of 12 puzzles 47–61 sets had no 48-register program. So at 300 s the length itself is the first problem; registers are a second one on top. |
| E14 | 22 Dec | `experiments/counting_floor.py`: how short can programs be at all? First-moment bound with instruction order divided out (exp 10 counted every ordering as a new program). Exact recurrence for acyclic recipe systems, checked against brute force on 5 small cases; registers ignored | **The slack sits in the independent family.** Independent (215 puzzles, 42.5k): floor 21 % below the bank (25.6 % in the loosest version), very uniform (bank/floor 1.21–1.32). Mixed (30.1k): 9 %. Multiplicative (10.2k): 2.6 %. Shared (36.8k): bank already at or below it. The bound assumes random targets, so it is only valid for independent; on the other families structured targets allow shorter programs and the number is only a yardstick. It says programs may exist, not that they can be found, and 48 registers push the real floor up. **For 115k:** 9,127 instructions are needed; the whole independent slack is about 9,000. |
| E15 | 22 Dec | Same hard class, shi = 40 for **3300 s**, 4 puzzles from the bank; plus `experiments/author_anatomy.py` (who wrote the best independent programs, and are they built differently?) | **0 improved, no shorter value set even without the register limit.** Best set vs bank: 0993 206 / 193, 0251 195 / 191, 0786 263 / 226, 0444 257 / 228; the last two are *worse* than after 300 s (241, 241), i.e. a long hot run first loses the bank program. Hot starts are the wrong tool here. On the 197 puzzles with >= 6 instr/target the best programs were not mainly from the slow-cooling line: liuyfu 61, alexchilton 47, goodpjw2008 20, deepios 12, sefacicek46 9. Style does not differ: every author reaches 7.2–7.3 target bits per value on independent puzzles. |
| E16 | 22 Dec | Merged `ishankarnick/santa-2026-frontier-programs` (version of 22 Dec, 123,909): 164 puzzles shorter, **bank 124,127 -> 123,905**. `experiments/diff_anatomy.py`: what did the new author takuyakataiwa22fb055 (146 of these puzzles, −201) change? Sources per puzzle: `docs/credits_22dec.csv` (the lists say Apache 2.0) | **The missing step is big and near.** All 146 puzzles have >= 5 instr/target (of 344 in that class), 114 end at 48 registers. A saving of 1–2 instructions replaces a median of **37 helpers** (smallest case 11), in about 11 separate groups, the largest linked one 19; 50–90 % of our program is kept in 132 of 146. So: neither a fresh start nor a local swap, but long drift around the best program at constant length within 48 registers (interpretation, his code is not readable for us). 8 of the 12 puzzles where E13 found nothing are among the improved ones, so E13's null was our method, not the puzzles. **These 146 pairs are a test bed:** start from the old bank (124,127), see which method finds the known improvement. |
| E17 | 22 Dec | Test bed of E16: 12 puzzles where a shorter program is known, start = old bank program, unchanged slow cooling (`bin/gcg`) with start temperature shi 0.3 / 1 / 4, 600 s each (`runs/sweep_testbed.jsonl`) | **0 of 36 runs find any improvement.** It is not only the registers: at shi 0.3 and 1 almost no end state is even as short as the start ignoring registers (0 unplaceable sets, except 5 of start length on scored_0781). On the roomier puzzles the cooling ends 1–10 instructions longer with only 40–88 % of the start kept: it leaves the good region and does not come back. At shi 4 the register-full puzzles (0165, 0781, 0183) produce 46–139 sets without a 48-register program, all longer than the start. Conclusion: one long cooling is the wrong shape; walk at constant length instead (E18) |
| E18 | 22 Dec | Drift at constant length (`tools/build_drift.py ENGINE_DIR gcw`, plan=5): short coolings from the current program, keep every result that is not longer and fits 48 registers, placement warm-started from the current schedule (warm=2), overflow allowed as a soft energy. Same 12 puzzles as E17, 120 s, blocks of 0.4 ms at rhs 0.2 and 2 ms at rhs 1; a third setting (10 ms, rhs 4) stopped after 4 puzzles | **Registers solved, search not.** 0 of 24 runs improve (0 of 4 for the third setting). The warm start cuts placement from ~80 % of the time to a few % on roomy puzzles, and 5,500-73,000 equal programs per run are accepted, also on register-full puzzles (6 s smoke tests with large blocks: 0-8). But the walk is never more than 14-30 helpers from its start, no more than after 6 s: a **closed pocket**. Not one shorter set was seen, even ignoring registers. The same is reported in the 280-ideas notebook (#143) and by the research session's regwalk. Next: E19 |
| E19 | 22 Dec | Regional melting (`tools/build_drift.py ENGINE_DIR gcr`, `reg=m`): each block melts one connected region of m/2-3m/2 helpers (others frozen, not removable), cools from rhs to 0.01 in bt s, keeps the result if not longer and placeable (warm placement). Same 12 puzzles, 120 s: m = 20/40/80, rhs = 10/40, bt = 0.2-4 s; control without regions (rhs 10, bt 1) | **0 of 72 runs improve.** Most blocks come back at the same length (ties 4-357 per run) or longer; the walk drifts 12-23 helpers from the start, like E18. Hotter or larger regions only give fewer, longer blocks. Melting the right region (oracle, `GCR_HOT`) was smoke-tested on 2 puzzles for 12 s: nothing, not run in full; the slow-cooling rebuild itself seems to be the weak step, as in the notebook's #181 |
| E20 | 22 Dec | What do the 146 known improvements need? `experiments/smallest_change.py` (CP-SAT, as the notebook's #195b, 40 s per pair): smallest change from the old to the new program. `experiments/reach_check.py`: can single additions with >= 2 relations (the engine's rule) assemble it? `experiments/move_anatomy.py`: split it into the smallest moves that never lengthen the program. `experiments/private_cones.py`: private cones (helpers only one value needs) | Smallest change (first 69 pairs, 31 proven): median ~14 out / 13 in, as in the notebook. **Single additions never suffice** (0 of 56): jumps of 4-5 linked values are always needed. Decomposed (5 of 12 small proven cases): a few equal-length moves (1-3 values), then **one move that replaces a private cone of 6 helpers by 5 new ones** (4 of 5) or 7 by 6. **Private cones predict the wins:** class 6-7 instr/target: puzzles with a cone >= 6 improved 71 % vs 42 % without; class 5-6 with a cone >= 5: 54 % vs 12 %; >= 7: 85 % vs 44 %. Inference: the author's search (at least) rebuilds a value with a 5-6 helper cone using one helper fewer, a depth-5 synthesis, after tie moves. -> `src/cone.cpp` (exact search for such rebuilds, two-chain shapes), `santa/warm.py` (schedule keeping the old order: 299/300 own programs), `experiments/cone_search.py`. Running on the whole bank |
| E18 | 22 Dec | Drift at constant length (`tools/build_drift.py ENGINE_DIR gcw`, plan=5): short coolings from the current program, keep every result that is not longer and fits 48 registers, placement warm-started from the current schedule (warm=2), overflow allowed as a soft energy. Same 12 puzzles as E17, 120 s, blocks of 0.4 ms at rhs 0.2 and 2 ms at rhs 1; a third setting (10 ms, rhs 4) stopped after 4 puzzles | **Registers solved, search not.** 0 of 24 runs improve (0 of 4 for the third setting). The warm start cuts placement from ~80 % of the time to a few % on roomy puzzles, and 5,500-73,000 equal programs per run are accepted, also on register-full puzzles (6 s smoke tests with large blocks: 0-8). But the walk is never more than 14-30 helpers from its start, no more than after 6 s: a **closed pocket**. Not one shorter set was seen, even ignoring registers. The same is reported in the 280-ideas notebook (#143) and by the research session's regwalk. Next: E19, regional melting (running) |
| O1 | 22 Dec | Cooling window, 40 s, 24 puzzles, 5 arms, vs shi=40 slo=0.01 | shi=10 slo=0.1: **-1.50 pp (se 0.53)**; 5 / 0.1: -1.17 (0.63); 10 / 0.01: -0.81 (0.62); 40 / 0.1: +0.22 (0.53). The hot end is the waste, cutting only the cold end does nothing |
| O2 | 22 Dec | Confirmation, 160 s, new seed and starts, 17 puzzles (planned 24, stopped early) + two candidates from a 20 s screen of 41 puzzles: rebuild moves mostly below s = 1.5 (screen -0.89, se 0.36), fewer helpers of 20-60 % of the target's bit length (screen -0.60, se 0.34; the engine's programs hold too many of these) | Window 10 / 0.1: **-1.42 pp (se 0.83)**, same size as O1. **The two screen winners did not replicate:** adding them gave -1.28 (0.93) and -0.42 (0.94) vs today, i.e. nothing on top of the window. Dropped |
| O3 | 22 Dec | `experiments/predictability.py`: when does a run show how it will end? 8 puzzles, 36 runs of 60 s, shi=10 slo=0.1 | Correlation with the final length: s = 4.0: -0.04, 2.5: 0.25, 1.0: 0.46, 0.4: 0.64, 0.25: 0.79. Cold runs (fleongg's traces, shi=1) are predictable much earlier: 0.64 at 30 % of the run |
| O4 | 23 Dec | Lower starts, 160 s, 24 puzzles, vs shi=10 slo=0.1 | shi=4 slo=0.1: -1.11 pp (se 0.74); 4 / 0.03: -0.71 (0.67); 2 / 0.1: -0.49 (0.76). A flat optimum around 2-10. **New best: scored_0756 138 -> 137** (shi=2, 160 s, rough start) |
| O5 | 22 Dec | Race (start 8 runs, keep the best 2 at 30 %) replayed on fleongg's cold traces | Quality of best of 8 for the price of 3.8 runs: 2x cheaper than plain best-of-n. **For hot runs it should lose** (order statistics with the O3 correlations; not run): the outcome is only visible after ~80 % of the time |
| O6 | 23 Dec | shi=4 slo=0.1 vs today's 40 / 0.01 at 600 s, 20 puzzles, rough start | **No proven difference.** Sets -1.20 pp (se 0.83), 11 better / 2 equal / 7 worse; programs +0.11 pp (se 0.50), 8 / 6 / 6. The first 6 puzzles alone said +1.27 pp (se 1.08): too few to read. No new best |
| E20 | 22 Dec | What do the 146 known improvements need? `experiments/smallest_change.py` (CP-SAT, as the notebook's #195b, 40 s per pair): smallest change from the old to the new program. `experiments/reach_check.py`: can single additions with >= 2 relations (the engine's rule) assemble it? `experiments/move_anatomy.py`: split it into the smallest moves that never lengthen the program. `experiments/private_cones.py`: private cones (helpers only one value needs) | Smallest change (first 69 pairs, 31 proven): median ~14 out / 13 in, as in the notebook. **Single additions never suffice** (0 of 56): jumps of 4-5 linked values are always needed. Decomposed (5 of 12 small proven cases): a few equal-length moves (1-3 values), then **one move that replaces a private cone of 6 helpers by 5 new ones** (4 of 5) or 7 by 6. **Private cones predict the wins:** class 6-7 instr/target: puzzles with a cone >= 6 improved 71 % vs 42 % without; class 5-6 with a cone >= 5: 54 % vs 12 %; >= 7: 85 % vs 44 %. Inference: the author's search (at least) rebuilds a value with a 5-6 helper cone using one helper fewer, a depth-5 synthesis, after tie moves. -> `src/cone.cpp` (exact search for such rebuilds, two-chain shapes), `santa/warm.py` (schedule keeping the old order: 299/300 own programs), `experiments/cone_search.py`. First results below (E20b) |
| E20b | 22 Dec | Cone rebuild, tests. (1) `bin/cone` on the plain bank: all cones >= 5 of the big puzzles, stopped after 176 of 804 cones. (2) Validation on 0129 (old bank): known first move (an equal-length 3-for-3 rebuild of a target) applied, then `bin/cone`. (3) `experiments/drift_cone.py`: 10 s equal-length drift (`bin/gcp`, plan=5 rhs=0.2 bt=0.0004 warm=2 to=1) then cone search, 5 rounds, 5 puzzles with known wins from the old bank. (4) `experiments/free_cone.py --mode free`: free a helper X shares with one other value w by rebuilding w at equal length, then rebuild X; and `--mode new`: equal-length rebuild of a target w (new values), then search all cones >= 5 again; on 0129 (old bank) | (1) **0 hits in 176 cones**: polished programs have no 4-for-5 or 5-for-6 rebuild of the searched shapes. No program has a private cone above 6 (the engine removes them). (2) **Hit**: after the known first move, X (a 6-cone) is rebuilt with 5 helpers, 1 of them a new 56-bit value from the first move; before it, nothing. So the first move matters because it **creates** values X can use, not because it frees helpers (checked: rewiring enlarges only ~25 of 120k cones). Cost: 4 s per cone for <= 4 helpers, ~60 s with 5. (3) **0 of 5**, 25 rounds: random drift does not hit the needed first move. (4) free: 17 w rebuilt / 1 cone grew / 0 X; new: 2 of 21 targets have an equal-length alternative (`bin/cone` gives one per value, which is too few), 18 X searches, 0 hits. The needed move is one specific alternative among many |
| E21 | 22 Dec | How the known wins really work (0129 traced end to end) and what blocks them. `experiments/move_anatomy.py` first move + `bin/cone` (validation), forensics of removed values, `experiments/place_check.py` (can the smallest change be placed in 48 registers? order + recipe annealing, `santa/place.py`), register peaks of all bank programs | 0129: **two targets with 6-cones**. The 60-bit target swaps the upper 3 helpers of its cone for 3 new ones (equal length; it keeps 2 lower cone members); one of the new values (56 bits) then lets the 59-bit target replace its whole 6-cone by 5 new helpers: 9 out, 8 in. Our cut 'cone minus one member' missed the first move; the general cut is 'cone minus any part closed under operands'. **Registers bind:** programs at the 48-register peak: class 5: 91 of 147, class 6: 109 of 135, class 8: 52 of 54 (classes 2-4: 4 of 506). 104 of the leader's 146 improved programs are still at 48. The smallest change (which ignores registers) could be placed for 4 of 7 puzzles (0287, 0321, 0094, 0074), not for 0129, 0249, 0403; the leader's real programs differ from ours in 26-45 values, not 9-14, probably to fit 48 registers |
| E22 | 22-23 Dec | Search for the E21 shape. `experiments/free_cone.py --mode new` (one equal-length rebuild of a target with a 1-4 cone, then all cones >= 5 with <= 4 helpers) on the 192 bank puzzles with a cone >= 5; `experiments/cone_search.py --partial` (6-cones minus one member, <= 4 helpers) on all big puzzles; `experiments/pool_cone.py`: (1) all equal-length rebuilds of every upper part (1-4 values) of every target cone (`bin/cone4` list mode, tables per target), (2) per cone >= 5: their new values as a pool, rebuild with one helper fewer, (3) place (warm order, order+recipe annealing, engine repair via `tools/repair_sets.py`). Validation on 7 puzzles with known wins (old bank) | free_cone: **0 of 192**; partial cones: **0 hits in 396 jobs**. pool_cone validation: **0129 found by itself** (the 5-helper rebuild of the 59-bit target, using a pooled value), but no placer fits it into 48 registers (engine repair 60-90 s: no). 0287, 0321, 0094, 0074, 0249: no hit (their paths need several equal-length moves or other shapes). Cost ~2 min (step 1) + ~1 min per 6-cone (step 2) per puzzle. The engine's repair (`--finish 1` with a .raw file) **places the smallest changes of 0249 (238) and 0403 (204)** that `santa/place.py` could not: use it for every unplaced hit |
| B1 | 22 Dec | Parallel tempering and successive halving in gcg (`plan=3 n=8`, `plan=1 n=8`, shi = 12) vs one hot run (shi = 12), equal time, `experiments/gc_arms.py` (name pt480): 8 hard puzzles (0576, 0098, 0829, 0381 independent; 0917, 0764, 0003, 0054 mixed with the most headroom), 2 rough starts, 480 s, seed 21 | **A tie from rough starts.** Excess over the bank: hot 8.09 %, PT 8.64 % (+0.55 pp, se 0.92, 7 better / 2 equal / 7 worse), halving 8.35 % (+0.26 pp, se 0.96, 8/1/7). PT always ended with a 48-register program (hot lost 6 of 16 at placement) and kept 56 % of the start's values (hot 4 %), so it melts less. No new best. (Bounds session; numbered B to avoid a clash with E21.) |
| B2 | 23 Dec | `bounds/pt_testbed.py`: PT (`plan=3 n=8`, shi 4 and 12) and successive halving (`plan=1 n=8`, shi 4) from the **old bank program** (124,127) on 12 puzzles where a shorter program is known (0002, 0119, 0148, 0287, 0470, 0574, 0638, 0719, 0728, 0793, 0819, 0998; 15 instructions known), 600 s, 1 thread | **0 of 36.** No end state, even ignoring registers, was shorter than the start: mean final value set +0.92 / +0.58 / +0.92 over the start length. The hot replicas leave the good region (best placed program up to 41 longer, e.g. 0574 92 -> 129 at shi 12) and the cold one does not move. Like E17-E19, a restart-style search from the bank does not find these wins; replica exchange adds nothing. Parallel tempering in gcg is closed. |
| B3 | 23 Dec | Does the `headroom` column of `data/bounds.csv` (estimated optimum from the first-moment threshold) predict where the 22 Dec public improvements happened (old bank 124,127 -> 123,904)? Big puzzles | **Yes, also within one instructions-per-target class.** Independent: improved share by headroom quartile 8 / 19 / 62 / 64 %; mixed 15 / 33 / 38 / 54 %; structured 5 of 426 improved (converged, as predicted). Within a class (independent + mixed), low vs high headroom half: 4 instr/target 5 vs 10 %, 5: 12 vs 34 %, 6: 43 vs 59 %, 8: 70 vs 85 %. Use relative headroom as a priority on top of the class. |
| B4 | 23 Dec | `bounds/drift_sweep.py`: equal-length drift (`bin/gcp`, cfg of `experiments/drift_cone.py`), 120 s from the **current bank** on all 424 independent + mixed big puzzles in order of relative headroom, seeds 1 then 2 (about 7 h on 4 cores). Bests merged into `data/best.csv` and pushed every 30 min | **Seed 1 (all 424): 3 wins, 0725, 0552, 0349, all three found independently by E26 the same night (so 0 net). Seeds 2 and 3 (top 212 by headroom each): 0 of 424.** 848 runs, 28 core hours, 0 net wins. Repeating equal-length drift with new seeds is exhausted on the current bank. |
| B5 | 23 Dec | `bounds/hidden_share.py`: realistic plants. 8 real independent puzzles; P = real targets + 8 values the bank program already computes (free), C = + 8 random targets. Rough start + 600 s engine each | **Share (P-R)/(C-R) = 0.46 (se 0.06)**: the engine pays half the price of a random target for a free hidden one, ending ~15 % over the known bound on P vs ~4.5 % over bank on R. Short runs miss hidden sharing; says nothing direct about the bank, which B2/B4 show is locally exhausted. Details in `docs/BEYOND_115K.md` §4.5 |
| B6 | 23 Dec | `bounds/pop_check.py`: exp 39 population cooling (p8: n=8 seg=24 k=2, 2400 s, one core) vs its plain baseline at equal time (b4: best of four hot shi=40 600 s runs of `bin/gcg`), same rough start, on 8 puzzles exp 39 did not use (pool >= 28 targets, bank >= 110, shuffle 51), seed 1 | **A tie; no edge over best of four on fresh puzzles.** p8 / b4 (bank): 0802 172/167 (156), 0201 137/136 (132), 0629 142/143 (139), 0059 126/126 (122), 0335 178/178 (171), 0105 139/140 (136), 0080 136/135 (135), 0516 140/140 (137). Excess over bank 3.59 % vs 3.18 %, p8 − b4 = +0.41 pp (se 0.45), shorter/equal/longer 2/3/3, sum +5 instructions (0 without 0802). A single 600 s run: 4.83 %. No new best (0080 b4 equals the bank). With exp 39's two seeds on its 8 hard puzzles (−0.69, −0.45 pp) the pooled difference is about −0.2 pp: population cooling is as good as best of four at equal time, not better. Its two wins (0012, 0756) are what any 2400 s of hot cooling from a rough start yields now and then. Results `bounds/results/pop_check.jsonl`. |
| E23 | 22-23 Dec | Are 48 registers what stops our engine? `bin/gcp64` = `bin/gcp` with every register limit 64 (measurement only, its programs are not valid). `experiments/reg_limit_drift.py`: equal-length drift (plan=5 rhs=0.2 bt=0.0004 warm=2 to=1), 120 s, 12 test puzzles from the CURRENT bank, both arms paired; `experiments/reg_limit.py`: standard cooling 300 s (stopped after 3 puzzles) | Drift: **48 registers 1 of 12 shorter, 64 registers 1 of 12** (the same puzzle, 0594 197 -> 196; the 48-register program is valid and merged: bank 123,904). The drift neighbourhood is not limited by registers. Cooling: end lengths 233/229, 229/231, 211/202 (48/64): mixed. **Side result that matters more: the leader's 146 programs were never polished by our engines** (E17/E18 started from the old bank); 0594 improved in 120 s. -> drift over the 146 (running) and over the other 198 class >= 5 puzzles (running) |
| E24 | 23 Dec | Crossover: smallest derivable subset of the UNION of our old program and the leader's (`experiments/union_min.py`, CP-SAT 20 s, registers ignored), then placement (`experiments/union_place.py`: up to 12 different minimum subsets, annealing placer + 30 s engine repair each) | First 45 of 146: the union minimum is shorter than both for **0051 (257 vs 258) and 0258 (254 vs 255)**; neither set fits 48 registers (python placer, engine repair 120 s). Also: the bank's 0051 has 259 instructions for 258 values (one value computed twice, for registers). All 146: union minimum shorter than both for **only 2** (0051, 0258); equal to the leader's in 110 (optimal), 27 feasible-equal, 7 unknown: the leader's programs dominate ours. union_place: 0258 has a single minimum set (unfit); 0051: 12 different 258-value sets (its program has 259 instructions), none placed (annealing + 30 s engine repair each) |
| E25 | 23 Dec | Register-aware crossover `experiments/union_sched.py`: CP-SAT chooses values, recipes and an order with live intervals [step, last use) and a 48-register cumulative constraint (exact: such intervals always get registers); hint = the leader's program | Sanity (limit 255 on 0258): finds a valid 255 program in 90 s, bound 208 (weak). With limit 254: UNKNOWN in 240 s. Running with 2 workers, 20 min per puzzle, low priority, on 0258 and 0051 |
| E26 | 23 Dec night | Overnight on the current bank: (a) `drift_cone.py` (10 s drift + cone rebuild <= 4 helpers, 6 rounds) over the 146 leader programs; (b) `pool_cone.py` with `bin/conefast` for the 5-helper step (exhaustive, FRAC 1.0: the 0129 move in 10 s, a miss 10 s instead of 59 s) on the 192 puzzles with a cone >= 5; (c) plain drift over the 198 other class >= 5 puzzles; (d) `union_sched.py` 20 min on 0258 | **(a) 0349 158 -> 157** (after ~45 puzzles); **(b) 0725 191 -> 190** (moves [5, 4]: an equal-length rebuild of one target gives a value that lets a 5-cone be rebuilt with 4: our own pipeline found a leader-style move); **(b) 0058 246 -> 245** (moves 4->3 and 6->5); pool_cone 2 wins in the first ~40 puzzles, the best rate of the night; drift_cone over the 88 remaining leader programs: 2 wins (0349, 0552) + 0725 again; (c) 0 so far; (d) UNKNOWN after 1200 s (no 254 solution, no bound). Bank 123,900. Worker restarts at ~00:50 and ~02:35 stopped everything (`runs/night_restart.sh` resumes); scripts now store each program as soon as it is found (merge with `tools/merge_side.py`) |
| E26b | 23 Dec 02:35-05:30 | Continuation after the second restart (`runs/night_restart.sh`) | Undrifted pool_cone over all 192 puzzles with a cone >= 5 is complete: **2 wins (0725, 0058), both among the 86 puzzles with 6-cones; 0 in the 106 with only 5-cones**. drift_cone over the 198 non-leader class >= 5 puzzles is complete: **0 wins** (our own programs are already at their local minimum for this move). drift_cone seeds 2-5 over the 146 leader programs: **0 wins in ~200 runs** (seed 1 had 3), so the easy leader-program moves are gone. Research session (exp 38, pool_cone with a 5 s drift per round): **0067 246 -> 245**, merged (bank 123,899). Hits are rare, not placement-limited: all pool hits were placed. pool_cone `--all_w 1` (non-target values may also supply equal-length rebuilds), 05:30-07:30: **0 wins in 56 of the 86 6-cone puzzles**, ~8 min per puzzle. Final at 07:30: drift_cone seeds 2-5 on the leader programs 0 wins in 281 runs. **Night total: 5 programs shorter, bank 123,904 -> 123,899** (0349, 0552 cone drift on leader programs; 0725, 0058 pool_cone; 0067 research session's drifted pool_cone) |
| O7 | 23 Dec | The owner's idea: delete part of a good program (random / a stretch / connected, 8-60 values, freed values optionally banned), rebuild it, keep ALL results up to +3, then combine many rebuilds of the same program. `tools/build_pool.py` (bin/gcv), `src/poolmin.cpp`, `experiments/pool_union.py`. Bed: old bank (124,127), 12 puzzles with a known shorter program (0002 0119 0148 0287 0470 0638 0719 0728 0781 0793 0819 0998), 600 one-second rebuilds each, then 2 x 200 s combining | **0 of 12, no shorter set even ignoring registers**, neither from 7,200 single rebuilds nor from ~24,000 combinations. **The rebuild step is the bottleneck:** the pools (526-1,131 new values each) hold only 72 of the 309 values (23 %) that one known improvement per puzzle needs (0287: 8 of 13, 0470: 3 of 13, 0148: 4 of 54), and 0002 / 0287 gained none between minute ~5 and 10. Other improvements could exist that this count does not see. No deletion mode, ban or size clearly better per new value; +1..+3 rebuilds bring more needed values only because they bring more values. **Combiner is only a weak test:** with the known values added to the full pool as one group it finds 2 of 4 (0470, 0819), scattered over 3 groups 0 of 4. CP-SAT solves old + new values in 0.4-3 s but fails in 40 s with 100 extra values |
| O8 | 23 Dec | Where does the time of `pool_cone.py` go? | **The first step spent ~90 % of its time building nearly identical tables, one per target.** `src/cone6.cpp`: no table for rebuilds of 1-2 values, a bit filter for 3, the full table (radix sort, 2.5x faster build) only for 4. Same alternatives as `cone4` on 181 jobs (0594, 0403; repeated on a drifted 0594 after merging E29), first step 36.7 -> 9.8 s and 57.3 -> 14.6 s; the same 87 puzzles take 1.15 instead of 2.8 core hours (exp 38 pass 2, other container). One shared table per program does NOT work (loses 25 of 95 alternatives, slower). **Gap of E29 also in `bin/conefast`** (the 5-helper step of the pipeline): X = (y + o) - a with o > X was never tried; fixed, `experiments/planted_pattern.py` finds 12 of 12 instead of 1. **Yield:** one pass over the 87 puzzles with a 6-cone (5 s drift, seed 77): 527 cones, 0 hits; its 163 five-helper jobs again with the fixed search: 0 hits |
| O8b | 23 Dec | O7's combiner fed with cone alternatives instead of random deletions (`pool_cone.py --supply DIR --all_w 1 --umax 3`, then `pool_union.py solve`), old bank, the 12 puzzles of O7 + 0249 0321 0403 0129 0094 0074 | **0 of 18** (8 s each). Pools are ~8x smaller and needed values ~5x denser than in O7, but only 41 of 309 are there (O7: 72). A second generation (alternatives that may use first-generation values) makes the pool ~70x larger for 0-2 more needed values per puzzle (4 puzzles checked): dropped. The plain cone search on the same 18: 1 hit (0129), not placeable in 48 registers, as before |
| E27 | 23 Dec morning | Broader two-target search. (a) `--xparts 1`: the receiving side may be any value with a private cone, rebuilding an upper part (1-5 values) with one fewer from base + pool; `bin/cone5` 'b' blocks skip the C2 table (4x faster, same results). (b) Shape coverage: in our own programs only 30% of 3-cones and 12% of 4-cones have the shapes cone4 searches (C1 op C2); cone5 adds o op C3 and o op (C1 op C1) | (a) 0 hits in 27 of the 86 6-cone puzzles (~200 extra jobs each); still finds 0725 and 0058. (b) Planted: 16/16 instead of 13/16, but on real puzzles 0 extra alternatives (values are reachable by many shapes) |
| E28 | 23 Dec morning | Why pool_cone misses 4 known leader wins (0249, 0287, 0321, 0403; old bank). `move_anatomy.py` now prints operations and marks operands made by earlier moves | **Every final move uses two values made by earlier equal-length moves** (mostly 1-in-1-out swaps); the supply side DOES produce those values (0287: the 38- and 50-bit ones). 3 of 4 final moves also free a shared operand of X's cone whose only other user u is rebuilt; in 0287 and 0321 **u's new recipe uses X's new helpers** (a joint 2-sink rebuild with a shared helper), which one-value-at-a-time cone search cannot express. `--release 1` (targeted alternatives for u without v): 0 of 4. cone5 lists 5-helper rebuilds (K mode): for 0287 it lists 15 rebuilds of X, sharing 3 of the leader's 5 helpers; the leader's is the one whose helper u can also use. Next: a joint search (X and u rebuilt together, helpers shared), or set minimisation (CP-SAT) over program + all listed rebuilds and alternatives |
| E29 | 23 Dec | Joint rebuild search, `pool_cone.py --joint 1`: for X (cone c) and the only other user u of a shared operand v, list rebuilds of X (cone5 list mode, all pairs per sum) that cost < c + v + cone(v) + cone(u); for each, look for u's new recipe from old values + X's new helpers with <= 1 extra value (`bridge`, unit-tested); apply + place. **Engine fix:** the 5-helper sweep (cone4 and cone5) never tried X = (c + o) - a with o > X (sign pattern +o +c -a); added in cone5 (the leader's 0287 rebuild has exactly this shape; listing now finds 4 of its 5 helpers). | Known cases do not fit after all: 0287 is a chain of three equal-length swaps (u's new recipe needs two values of its own, paid by a third swap), 0321's X rebuild needs 6 helpers (o + o * (C1 * C3)), beyond the engine; 0249 (plain 5-helper rebuild with two supplied values) is missed because the pool (854 values) is cut to a random 120. Joint jobs: ~3 s each without 5-helper shapes, ~100 s with. Running: --joint 1 --xparts 1 --release 1 --drift 5 on all 192 bank puzzles with a cone >= 5 |
| 25 | 22 Dec | `experiments/waypoints_long.py`: long waypoint test, 3 separately built starts per puzzle (pairwise overlap ≤ 10 %), slow-cooling runs from each; a waypoint = non-target value found from ≥ 2 different starts and absent from all starts | **Script written, not run yet.** Needs the slow-cooling engine directory (`ENGINE_DIR`, fleongg `gcg.cpp`, not committed). |
| 26 | 23 Dec | `experiments/register_cap.py` + `src/nreg.patch` (register count as a compile-time `NREG` in fleongg `gcg.cpp`): is the 48-register cap binding? Anatomy first: 263 of 850 big best programs peak at 48 live registers, none recomputes a value, none has a dead instruction. Test: same engine, starts, seeds and time, 48 vs 64 registers; 8 big puzzles at the cap + 8 peaking ≤ 36, 2 seeds, 30 s, 4 threads | **Not binding at this search strength.** From rough starts: 64 − 48 = +0.12 (se 0.64) at the cap, −0.12 (se 0.29) below it, although 64-register runs did use up to 64 registers. Reheating the best programs: no 64-register run beat a best program; −0.70 (se 0.40, 5 pairs) at the cap, +0.25 (se 0.25) below it. (3 cap puzzles gave no 48-register result at all in reheat mode, cause not checked.) So register pebbling / recomputation is not where the gap to #1 is. Context (same session): mapping to related problems: multiple constant multiplication and shortest linear programs are the closest relatives, none has a solver that scales here; addition sequences (Bos–Coster) are dominated (target reused as an operand in only 7 % of target recipes; best programs: 40 % big ± small, 31 % big ± big, 18 % with ×). |
| 27 | 23 Dec | `experiments/backward_split.py`: backward splitting (from the shortest-linear-program literature) as a constructor of starts. Pending values are split backwards: q = a op w (a built or pending, w new pending, shared by construction), q = k·m + r, and q = a op (b op c) via a hashed table of pairs of built values; softmax choice, cost = bits / BPO. First checked fleongg `gcg.cpp`: its joint near-miss rebuild (2–3 targets sharing a helper or numerically close, splits d1 op d2, A·B ± R, d1 ± k·w, Horner) already is backward splitting as an annealing move, so only the constructor was new | **Negative.** From scratch: +55–70 % over the best program (scored_0001 336 vs 214, 0475 295 vs 173, 0178 158 vs 96, 0012 265 vs 166), vs ~+16 % for fleongg's rough starts. Hybrid (keep the rough start's values < 2^cut, rebuild the rest backwards), 8 big puzzles: worse than the rough start itself at every cut (cut 16: +40–70 %; cut 32, ~75 % of the values kept: +0–14 %, e.g. 0012 211 vs 178, 0039 118 vs 115, 0059 138 = 138). Backward splitting only finds hits in the values already built, so it reduces ~log2(|Y|²) bits per instruction; the large layer needs forward-designed partners. Annealing from these starts was not run: exp 23 shows worse starts end worse. |
| 26 | 23 Dec | `src/bc_joint_inc.h` + `src/bc_joint.patch` (on fleongg `gcg.cpp`) + `experiments/bc_joint_ab.py`: joint Bos–Coster move. Two required values X1, X2 (70 % neighbours in size, the Bos–Coster approximation pairing) are rebuilt through one shared new value y, with Xi = y o k or (y o k) o k' (k, k' in K) and y in K, S1 or S2; the joint cone is freed and the plan is applied if net <= 0 (+1 at temperature). Note: the single-target Division / Approximation steps are **already in the engine** (`deepH`, near-miss kinds 3/4); only the GPU multi move was joint. A/B against the plain engine, 25 s per run, starts from starts.csv, same seeds | **No effect.** Pairs meet often (100k–600k intersections per run), but few plans are cheap enough: 5–140 accepted per run, 0–18 strict gains, against thousands from the single-target rebuild. First version (2M-entry table, share 0.15): +0.83 (se 0.76, 24 pairs), costing 36 % of the adds (cache). Smaller table, share 0.05: 8 + 16 puzzles × 3 seeds, **bc − base = −0.19 (se 0.30, 72 pairs)**, 26 better / 14 equal / 32 worse, 9 % fewer adds. Joint 2-value rebuilds at this depth are what the annealer already composes from single moves. Parked. |
| 27 | 23 Dec | Layered model (RELATED_PROBLEMS §4.3), first checking whether its two halves can improve a best program. (a) `experiments/layer_anatomy.py`: fan-out (targets whose cone holds the value) by value size, 850 big puzzles. (b) `experiments/layer_cut.py`: keep all values < 2^θ (whose ancestry is < 2^θ), re-solve everything above jointly from that pool (exp 16 machinery: `bin/mitm enum` + CP-SAT minimum union, rounds). (c) `experiments/layer_bottom.py`: keep everything ≥ 2^θ, rebuild the interface (values < 2^θ the top reads, + small targets) from the starts the same way | (a) Sharing reaches high: share of values with fan-out 1 is 2 % (0–9 bits), 10 % (10–19), 32 % (20–29), 53 % (30–39), 70 % (40–49). A target has 1.83 private values on average (21 % have none); targets meet the shared pool mostly at 20–39 bits. (b) **Top given bottom is optimal or close**: θ = 40: 0 on all 5 puzzles (ties); θ = 35: 0, +2, 0, +3, +7; θ = 30: +5, +4, +4, +3, +11, 0 (0791, 0008, 0012, 0105, 0201, 0001). Never below. (c) **Bottom given top is far off**: +21 (0791), +22 (0008), +85 (0105). The round-by-round joint solver cannot build the small-number layers as well as the annealer does. So the best programs are a fixed point of layer-by-layer re-solving, and the bottom solver is too weak to drive an alternation. **Layered facility location with exact joint decoding: parked.** What is left of the idea is a seeding question (§4.2), not a re-solve. |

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

**Revised after exp. 4–5:** improvements come from new lineages, so the ACO's tours must build programs **from the
starts**, not from a reference. Best programs follow a near-factorisation pattern: build mid-size multipliers (1e3–1e9),
then each target as `A·B ± c` with `A` or `B` private. Next: a backward-decomposition constructor
(`T = q·y ± r` with `y, r` in the set and `q` built recursively / shared between targets), randomised, with pheromone on
the decomposition choices (which `y`, which shared `q`) — then polish the best tours with the existing core.

## C++ core (`src/elf.cpp`, `make`)

Value set + incremental pair table, bidirectional completion (≤3 new values per target), greedy completion with
randomised tie-breaks, scheduler (greedy / lazy sink-order anneal / hint-seeded order + anneal), same I/O as triwalk.
Modes: `resched`, `recomplete`, `aco` (anchored; exp. 4), `grow` (cut & regrow; exp. 7). Driver: `tools/run_engine.py`.

## Repo as collection hub

* `data/best.csv` — our best bank (always referee-valid, written only by `write_submission`).
* `data/gaps.csv` — puzzles with a published shorter length (proven headroom; 171 puzzles / 276 instr. on 21 Dec).
* `experiments/` — one script per question, result recorded in the log above.
* Not committed: competition data and third-party downloads under `data/raw/` (re-download via the Kaggle API).

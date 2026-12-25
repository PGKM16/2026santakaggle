# How we improve, and why small steps do not become a large one

25 Dec 2026, session `claude/meta-analysis`. All branches up to 08:45 UTC, bank 123,600. No search runs were made for parts 1 and 2; the leash test in part 3 was added at 14:40 UTC. **[M]** measured, **[E]** estimate, **[G]** guess.
Data: `data/improvements.csv` (every improvement), `improvement_anatomy.csv`, `run_groups.csv`, `hot_runs_all.csv`. Scripts: `experiments/meta_*.py`.

## The answer in half a page

**Our small steps are not small changes.** A winning run of ours replaces about 85 % of the helper values, even if it saves only one instruction [M, 125 wins of hot runs]. Two
seeds on one puzzle end in programs that share about 10 % of their helpers. So a run is close to a **fresh draw**, not a step onwards:
on mixed puzzles it ends 2.1 instructions *above* the bank on average, with a spread of 2.4, and we keep the rare draw that lands below.

This explains the three things you asked about:

* **Why steps are small:** a step is only the distance by which a lucky draw beats the record. Saving 5 or more needs a draw three spreads better than average.
* **Why they do not add up within a puzzle:** the next run throws most of the win away again. Only about 15 % of a better start's advantage reaches the end.
* **Why it slows down:** every win raises the bar, while the draws stay where they are.

**How fast:** 556 instructions since 21 Dec, 341 from public files and 215 from our own search. Own search is speeding up (151 in the last 24 h), mainly because more
machines run: per core hour it rose only from about 0.26 (23 and 24 Dec) to about 0.36 (25 Dec).

**What would have to change:** the *average* result of a run has to move, not the number of runs. Only two levers are known to move it: longer runs (0.75 % per doubling) and probably the cooler
start. With the present engine and today's compute, first place is out of reach. **Realistic total on 28 January: about 122,100, range 121,500 to 123,000 [E].** Nothing in our data shows a 5+ step on many
puzzles to be within reach. The one cheap test meant to change that, the search on a leash, was run on 25 Dec and failed (0 wins in 12, Part 3). One safe option is left.

## Part 1: how we improve

**Method.** An improvement is a commit whose `data/best.csv` has a program shorter than in all earlier commits on any branch: 385 improvements, 124,156 -> 123,600. Method and seed come from commit texts and
the `PLAN.md` logs. **Gaps:** raw logs confirm 88 of our 134 own wins (143 of 215 instructions), the rest only the plan texts; 3 public merges (4 instructions) are inferred;
8 of the 12 puzzles of seed 36 and the core hours of cone and drift searches are not fully logged; seeds still running are not counted.

| instructions [M] | 22 Dec | 23 Dec | 24 Dec | 25 Dec (to 08:45) | total | from steps of 1 / 2 / 3 / 4+ |
|---|---:|---:|---:|---:|---:|---|
| own search | 5 | 32 | 112 | 66 | **215** (134 wins) | 84 / 56 / 54 / 21 |
| public files | 248 | 60 | 14 | 19 | **341** (251 improvements) | 182 / 102 / 48 / 9 |

Steps of 4+ give 5 % of everything: only 6 of 385, four of them ours (0876 -7, 0375 -5, 0037 -5, 0531 -4).

**Yield of hot runs** from a bank program: 1,637 runs were reconstructed, 731 core hours in local units (a Kaggle core hour counts as 0.27).

| group [M] | runs | instructions | per core hour |
|---|---:|---:|---:|
| mixed 90-159, 1300-2400 s | 403 | 46 | 0.29 |
| mixed 160-179, 2000 s (mostly chosen by ratio) | 116 | 44 | **0.67** |
| mixed 180-219: 2000 s / 6000 s | 71 / 60 | 4 / 32 | 0.10 / 0.32 |
| mixed 180-219, 6000 s, `shi=10` | 4 | 7 | 1.05 (4 runs only) |
| mixed, all lengths, Kaggle | 308 | 26 | 0.37 |
| structured 90-139: local / Kaggle | 114 / 268 | 14 / 3 | 0.19 / 0.07 |
| independent, all | 77 | 4 | 0.09 |

149 runs from rough starts added 2 instructions. Rebuilding cones and equal-length drift gave 7 in total; the drift sweep alone (B4) cost 28 core hours for 0 net.

**Repeated runs** on mixed puzzles of 90-159, instructions per core hour by pass: 1.00, 0.29, 0.14, 0.36, 0.23, 0.46, then 0.18 (2-10 wins each). Passes 1-2 together 0.58 (14 wins), all later ones 0.26 (30 wins):
the yield halves early, then stays level. At 160-219 later passes even look better (0.15 -> 0.5), but there we re-ran the promising puzzles, for longer, so those figures flatter repetition.

**Own search and public files are good at different things.** Independent puzzles: public 136 instructions, we 10. Mixed: 179 and 185. The public merge of 22 Dec alone was 222; since 24 Dec we find five times as much as the public files.

**Where the remaining room lies [E].** From `docs/BOUNDS.md` less what was saved since: independent about 2,450, mixed 2,600, structured 600. "4-5 per puzzle" is therefore misleading: it is about **10 per puzzle on
424 puzzles** and 1-2 on the 426 structured ones. This rests on the estimated optimum of 117,890, not on the leaders' programs,
and adds up to more than today's gap to first place (4,789).

**Projection [E].** I modelled runs as draws with the measured averages and spreads. Uncorrected, the model promised 150 instructions on past mixed runs where 94 were found,
so I scaled mixed down by that factor. It then gives 174-178 for 600 core hours, 158 found; that is no independent check.

| core hours to 28 January | own search saves | total, with 100-400 more from public files |
|---|---:|---:|
| 4,000 (5 cores) | 600 | about 122,600-122,900 |
| **16,000 (20 cores, today's pace)** | **1,250-1,400** | **about 121,800-122,250** |
| 32,000 (40 cores) | 1,700-1,900 | about 121,300-121,800 |
| 1,000,000 | 3,800-4,400 | about 118,800-119,700; first place today: 118,811 (far extrapolation) |

Continuing 151 a day in a straight line would give about 118,500. That is wrong, because the yield falls. The last row supports the main claim of `CONTRARIAN.md`: with this engine, compute alone hardly explains the leaders,
since a million core hours would at best draw level.

## Part 2: why small steps do not add up

**What survives [M].** Share of the new program's helpers (no starts, no targets) that the old one already had:

| | n | median kept | under 20 % kept |
|---|---:|---:|---:|
| own steps of 1 / 2 / 3 / 4+ | 84 / 28 / 18 / 4 | 18 / 13 / 13 / 9 % | 46 / 21 / 12 / 4 |
| public steps of 1 / 2 / 3 / 4+ | 182 / 51 / 16 / 2 | 77 / 64 / 59 / 27 % | 26 / 10 / 4 / 1 |
| hot runs that won / did not win (`brave-euler`, 63 runs, all mixed) | 11 / 52 | 13 / 18 % * | |
| two seeds, same puzzle | 45 pairs | 10 % | |

\* Corrected 25 Dec 12:30 UTC: without a win the engine stores its *last* copy, not its shortest. That is so in 39 of these 52 runs (1-5 instructions longer than the shortest).
In the 13 others the median kept is 32 %. So "losers replace as much as winners" is not shown; winners may even replace more. Most pairs in the "two seeds" row also contain a last copy. Wins and all start and end lengths are not affected.

* **Is a large step a repair or a new program?** A new program, but so is our small step. Older public history agrees (1,814 steps, 19 Nov to early Dec, values used fewer than 3 times): steps of 1 keep 79 %, steps of 4-5 keep 8 %, steps of 10+ keep 1 %.
* **Do small steps in a row stay in one family?** Ours do not. Of the 10 puzzles that gained 6 or more since 21 Dec, 9 have under 20 % of their old helpers left. Public steps often do (0224: 59, 70 and 75 % kept, 4 saved).
* **Do two improvements exclude each other?** Practically yes: they share about 10 %. In E24, combining two good programs beat both for 2 of 146 puzzles, and neither result fitted 48 registers.

**Is it really a fresh draw?** Mostly. (1) On 25 puzzles run from both starts, the rough start was 20.7 longer and its end 3.1 longer (se about 0.6): 15 % carried over. (2) The eight top long puzzles, three seeds in a row at 6000 s:
average start 185.6, 184.0, 182.4; average end 184.8, 183.6, 185.9. The start fell by 3.2, the end did not follow (8 puzzles, one-run spread 3.8). (3) At 2000 s only 5 puzzles allow this test: undecided.

| explanation | verdict | evidence; what would refute it |
|---|---|---|
| a) Rigidity | **holds, but the stated reason is too strong** | Q26 says a foreign value is no better connected than a random number. In our end programs 15 % of the foreign large values can be built in one step (random: 0 %). That is not enough to mix programs. Refuted if combining two programs regularly beat both |
| b) We never leave the public neighbourhood | **refuted for our hot runs** | 90 of 134 own wins started from a public program, but about 85 % of it was replaced. It fits the *public* steps, and those work on independent puzzles, where our redraw fails |
| c) Early small values fix the length, we hardly change them | **second half refuted, first half open** | Our wins keep only about 25 % of the helpers under 16 bits. Runs that kept more of them did not end shorter (correlation -0.08, 63 runs, but see * above) |
| d) Cooling too hot or too fast | **likely, small sample** | `shi=10` ended 3.8 below the average of three `shi=20` seeds, on 4 of 4 puzzles. It started from slightly shorter programs. 7 of its 8 instructions were new to the bank. Refuted if the follow-up seeds (87-94, running) end level with their pairs |
| e) Too little compute | **true, but expensive** | For the *average* run to end 5 below the bank: about 30 core h per mixed puzzle, 280 per independent one. Refuted if long runs beat 0.75 % per doubling |
| f) We learn only from winners | **true** | Only 64 of 1,637 hot runs have a stored end program. Most of the 52 stored losers are not the best program of their run (see *), and all are from mixed puzzles. So we know little about losers |
| g) *Own:* record of repeated draws | **best single explanation** | See above. Refuted if ends fell as fast as starts |
| h) *Own:* nothing works in between | **open** | Our runs replace 85 %, our drift walks 14-30 helpers (0 net wins in 848 runs). The public wins sit in between: median 38 new values for one instruction. Only 13 of 63 stored runs kept 56 % or more: 0 wins, 11 in the other 50 |

## Part 3: what could make a large step

**Said plainly: no approach is supported by our data as a 5+ step on many puzzles.** I propose two, not three. I dropped locking the bank's small values during a hot run and rewarding values with
many recipes: existing data show no link to length for either (correlations -0.08, see *, and -0.03).

**1. Hot search on a leash, independent puzzles first. Tested on 25 Dec: dropped, 0 wins in 12 runs.** *Mechanism:* full-length annealing with free moves everywhere, plus a price for every helper lost beyond a budget of 40-80; after a win the reference moves along.
*Why it avoids the obstacle:* 60-80 % of the program survives, so gains could add up, as in the public chains. *Similar, and why different:* drift (stays within 30 helpers), T4b (a fixed region, frozen border: 0 of 48),
E17 (free reheat, no control: 0 of 36). It is a neighbour of the relay runs, but steers distance directly instead of through temperature. *Test, 10 core hours:* 12 independent puzzles with a known
shorter public program, started from the bank of 21 Dec, 3000 s each. **Pass: 3 or more beat their start; 0-1 = dropped; 2 = undecided.** *Against it:* 0 wins in the 13 stored runs that kept 56 % or more (all on mixed puzzles, without a leash). *Chance [G], before the test:* about 1 in 5.
*Result [M]* (2000 s instead of 3000 s, 9.2 core hours with tuning, table in `PLAN.md`): the leash held (76 % of the helpers kept) and runs ended closer to the start, +1.08 (se 0.29) against +3.75 without a leash at `shi=10` and +1.83 at `shi=4` (same 12 puzzles; 0 and 1 wins).
Four runs ended exactly at the start's length, none below. So staying close makes a run less bad, not better than the program it started from. 0 of 12 rules out more than about 22 % wins per run, not a small rate; known room was only 1 instruction on 8 of the 12.

**2. A few very long, cooler runs instead of many seeds.** *Mechanism:* the only measured lever on the average. If 0.75 % per doubling holds, 30 core hours give 5 per mixed puzzle, so about 1,000 on all 209 for 6,300 core hours.
*Similar:* 6000 s runs; nobody has tested the law from bank starts beyond about 6000 local seconds. *Test, 10 core hours:* 3 mixed puzzles, 12,000 s, `shi=10`, read together with the 4 runs of `k14-long`, which is running anyway (8,000-11,000 s in local time, `shi=20`).
**Pass: the 7 ends average at most 0.3 above their starts** (the law predicts about -1, no gain from length about +2; standard error about 1). A pass would confirm the projection above rather than beat it. *Chance [G]:* about 1 in 2 that the law holds.

**What the data imply for the relay runs:** a relay pays only if the melt keeps far more than today's 15 %. But the 13 stored runs that kept 56 % or more won nothing, although about 3 wins would be expected at the rate of the other 50 (weak evidence, p about 0.06).
The independent runs of 25 Dec point the same way: 0 wins in the 20 that kept 56 % or more (12 with the leash, 8 without), 1 in the 12 at 30-55 %.
So every leg should log the kept share, and the end should be compared with fresh runs at equal total time. The 30-55 % range has few runs so far.

**Free of charge:** store the end program of *every* run. The 64 from `brave-euler` made most of part 2 possible.

**To rebuild:** `python3 experiments/meta_history.py` (needs all remote branches), then `meta_yield.py`, `meta_draws.py`, `meta_projection.py`. `meta_anatomy.py` and `meta_rigid.py` also need the starting values of the puzzles,
which are competition data and not in the repository.

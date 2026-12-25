# Coordination: who does what, what is already answered

Kept by the coordination session on `claude/nifty-feynman-8p5dgv`. Snapshot of **25 Dec 2026, about 16:53 UTC**; for anything newer,
the `PLAN.md` of the branch named is right. Read the latest version without switching branches:
`git fetch origin claude/nifty-feynman-8p5dgv && git show FETCH_HEAD:docs/COORDINATION.md`

What the user asks a session to do comes before anything in this file.

## Best bank

**123,540**, `data/best.csv` on `claude/nifty-feynman-8p5dgv`, merged over all branches, all programs replayed, 25 Dec 16:41 UTC. **Submissions: only the user, by hand; no session submits.**
Leaderboard on 25 Dec (read by the user): #1 118,811, unchanged since 23 Dec and possibly holding back a better score; #2 119,117. We are 4,792 and 4,486 behind; nothing submitted yet.
Merge per puzzle with `python -m tools.frontier merge` (it replays every program).

## Who does what

| branch | work | please leave to it |
|---|---|---|
| `adoring-maxwell-q6u3r8` | **Seed 174 (`shi=5`, 6000 s; 0795 0663 0173 0573): 2 wins, 4 instructions in 4 runs** (0173 163, 0795 163, the other two equal to the bank); with seed 180 the mark of 4 is already met, so the rest of low-limit 160-179 gets long runs. **Now seed 181** on 0915 0670 0012 0045 until about 18:25 UTC: 3+ instructions = next 0605 0351 0885 0606, 0 = they rest. Seed 168 (second `shi=5` seed on 0876 0179 0964 0088 after 141): **0 wins**, sets 0 to 2 above the bank; these four rest (9 instructions in 8 runs, all from the first seed). Seed 145 (`shi=10`, 2000 s, 12 puzzles of its ranking): 2 wins, 4 instructions, 1.7 core h each (0468 134, 0838 125) = undecided. **Ranking for the next win** (`experiments/next_win.py`): no gain over ratio shown so far (0.61 against 0.59 in 40 runs); decided when k14-k18 are in. No cooler start for structured puzzles (seed 95). `data/hot_ends_adoring.jsonl`: end programs of 306 runs | structured puzzles, refresh of public files |
| `beautiful-tesla-g27rjs` | `shi=5`, 6000 s: seed 162 on 0037 0345 0692 0917: sets 175 176 178 193, 1.25 shorter than seed 69 at `shi=10`, 0 instructions against the merged bank; seed 163 on 0698 0594 0819 0342: 0 wins, sets 203 196 195 192. **All 8 pairs: `shi=5` 0.75 shorter than 10 (se 0.37), never longer; the mark was 1.5, so not worse but not proven.** **Now: a different start instead of the bank program**, seed 178 (`shi=5`, 2000 s) until about 18:15 UTC: 12 stored programs as long as the bank with few shared helpers (0229 0666 0615 0148 0413 0441 0384 0764 0795 0054 0047 0088; `experiments/tie_starts.py`); 3+ instructions = a pass over all such programs, 0-1 = does not help. Every session: store end programs that only tie the bank; 1.5+ shorter and 2 standard errors over the 8 pairs = `shi=5` for long runs. **Seed 141 (`shi=5`, 6000 s): 3 wins, 9 instructions in 4 runs, 0.74 core h each** (0876 173, 0179 181, 0964 175; 0088 190), sets 4.75 shorter than seed 87 at `shi=10`. Seed 120 (`shi=10`): 0698 204, 0594 196, 0819 195, 0342 192, 0 wins. Collects the Kaggle notebooks, single tries only. In: `k10-ratio` (seed 33: 2 instructions in 27 runs, 127-159), `k11-ratio160` (37: **7 wins, 11 instructions in 16 runs**, 132-179 at 1.10-1.18), `k12-ratio127` (44: 2 in 16, 127-150). Reading: from ratio 1.10 up, 150-179 pays, below 150 hardly. `k13-fresh160` (45, 160-175 at 1.06-1.10, `shi=20`): 1 win, 3 instructions in 15 valid runs (0293 -> 171); it is the control for `k17` on 14 shared puzzles. Running: `k15-top8` (67, about 17:00). Starting: `k16` = list of k11 at `shi=10`, seed 123; `k17` = 160-179 at 1.05-1.10 at `shi=10`, seed 122. `k18` = list of k12 (127-150) at `shi=10`, seed 142; 3+ instructions = that range reopens, 0-1 = rests. `k19` = first `shi=5` run on 20 mixed puzzles of 148-169 (seed 175, 7600 s): 5+ instructions = all remaining mixed 130-179 get one. `k14-long` (53) is in: **0 wins in 4 runs of 36,500 s** at ratio 1.06-1.07, sets 2 to 5 above the bank; no runs of that length any more. All five slots full | |
| coordination (`nifty-feynman-8p5dgv`) | First `shi=5` run (2000 s, seed 176) on 12 mixed puzzles that have had none: 0140 0854 0291 0900 0680 0335 0645 0440 0998 0817 0324 0110, until about 17:35 UTC. Seeds 169-171 (`shi=5`, 2000 s) on 0375 0106 0725 0751: **0 wins in 12 runs**, 11 of them end exactly at the bank length (179 201 190 186), so another seed is not worth it. **`shi=5` against 10 at 2000 s, second test** (seeds 146-148 against 137-139 on 0345 0037 0692 0876): 0.83 shorter (se 0.37), with seed 140 24 pairs, about 1.1 shorter. **Three short runs against one long one at `shi=5`: a tie** (best of three 176 174 178 175, long 177 173 178 173; long 0.5 shorter); at `shi=10` the short ones were 1.0 shorter | |
| `elegant-euler-zhbik0` | **Now: seed 179**, first `shi=5` runs (2000 s) on mixed 127-143 with a low limit: 0843 0158 0415 0860 0194 0530 0407 0353 0969 0861 0587 0038, until about 18:20 UTC; 4+ instructions = next 24, 0-1 = rests. **Seeds 164 and 165: 0 wins in 8 runs, no difference to `shi=10` (0.125, se 0.35).** Before: `shi=5`, 6000 s on mixed 180-219: seed 164 on 0788 0944 0403 0208: **0 wins**, sets 200 191 202 202, 0.25 longer than seed 90 at `shi=10`; seed 165 on 0580 0640 0493 0826 (against 92) until about 16:40; 4+ instructions = the whole list at `shi=5`, 0-1 = only ratio 1.12+. **Coverage does not matter for structured puzzles**: seed 143 on 12 with 0 or 1 valid run, 0 wins, sets 0.75 above the bank (6.7 core h); the remaining nine are not run. Coverage audit in `data/hot_coverage.csv` (`tools/hot_coverage.py`; 1,601 valid runs): mixed 130-219 is covered; independent 130-200 is almost untouched (seed 161 of `gifted-mayer`) | |
| `gifted-mayer-d34bvk` | `shi=5`, 6000 s at the lower edge: seed 172 on 0198 0204 0592 0993 (against its seed 56 at `shi=20`) until about 16:00 UTC, now seed 173 on 0965 0287 0293 0349 (low value limit) until about 17:35 UTC; seed 172: 0 wins as predicted, sets 193 189 182 191, 2.5 shorter than seed 56; 4+ instructions = long runs down to ratio 1.06, 0-1 = the limit is above 1.07. **First runs on independent puzzles from today's bank: nothing** (seed 161, `shi=5`, 2000 s, 0902 0906 0664 0398 0004 0952 0585 0042 0108 0239 0685 0703): 0 of 12, sets 2.9 above the start, none reached it. Independent puzzles rest for this engine without a leash; ratios are not comparable between families. **`shi=5` is the setting for 2000 s runs on mixed puzzles** (seeds 140, 146-148 against 121, 137-139). End programs in `fresh/ends/gifted_mayer.jsonl`, report tool `experiments/pass_report.py` | |
| `meta-analysis` | free; its proposal 2 (three 12,000 s runs) waits for the user. **Leashed search: dropped** (25 Dec 14:22 UTC): 0 of 12 independent puzzles beat their start, sets 1.08 above it (76 % kept) against 1.83 at `shi=4` and 3.75 at `shi=10` without a leash; 4 ties; 9.2 core h. All independent runs of the day that kept 56 % or more: 0 wins in 20. `docs/META_ANALYSIS.md`: our winning runs replace about 85 % of the helpers, wins do not add up, and public steps on independent puzzles keep about 80 %. Tool: `tools/build_leash.py` | |
| `relay-runs` | **Step 1 done, no setting qualifies; step 2 waits for the user.** 8 mixed puzzles from old programs (known 1-4 shorter), 2000 s: `shi` 2.5 / 5 / 10 keep 81 / 78 / 76 % of the helpers, sets 0.63 / 1.13 / 1.25 above the start, **0 wins in 24 runs** (13.0 core h), 8 equal. The puzzle decides how much is replaced (0037 60-80 %, 0870 79-90 %), not the start temperature. `tools/build_relay.py` prints all copies; end programs in `relay/results.jsonl` | |
| `brave-euler-9dkm67` | **closed on 25 Dec 08:40 UTC at the user's request**, everything pushed. Its seed 88 run (`shi=5`) was lost in a container restart, no result; `gifted-mayer` runs it. Its standard step after merges with 10 or more new programs (`rb_cone.py --fmin 6 --fmax 7 --cf 1` on the changed ids, tools on its branch) is now done by coordination | cone rebuilds |
| `pensive-bohr-9tnqdc` | **closed 25 Dec 10:04 UTC**, all pushed (`docs/CLOSING_pensive-bohr.md`). `n=16 k=4` with `shi=10` (seed 94, 6000 s): final sets 0037 177, 0345 180, 0692 179, 0917 195 against 176 177 178 196 with `n=8` (seed 69), 1.0 longer on average: **`n=8 k=2` stays the setting**. Its 2 wins came from older starts and are behind today's bank | engine settings |
| `quirky-shannon-abs0vj` | **closed 25 Dec 09:52 UTC**, all pushed. Seed 92 (`shi=10`, 6000 s; 0580 204, 0640 186, 0493 210, 0826 184): 0 wins, but 5 over the bank in total against 23 for seed 52 at `shi=20`, i.e. 4.5 shorter on average | Q26-Q30 |
| `independent-puzzles` | **Now: seed 177** (`shi=5`, 6000 s) on the mixed low-limit puzzles 0622 0582 0148 0257, until about 18:00 UTC; read together with seed 173 over 8 runs: 4+ instructions = one run for the other low-limit mixed ones, 0-1 = the limit alone is not enough. `value_limit` is no guide on independent puzzles: it falls in three clusters that follow the length (1e12: 69-172, 1e15: 189-218, 1e17 and more: 224-264), and even the lowest has 2 wins in 54 valid runs of 1500 s or more. **Oracle test: 3 of 12, in between.** The helpers shared by the old and the known shorter program were frozen, the rest free (29-55 helpers, 7-20 pieces; `shi=20`, 2000 s, seed 125): 3 wins, all equal to today's bank, sets 0.67 above the start; 9 of 12 miss a length that was within reach, 7 of them flat over the last quarter. So even the right region is not enough, and a region chooser is not worth building. Before: `shi=10` 0 of 12, `shi=4` 1 of 12 from the programs of 21 December. **Independent puzzles are closed for hot runs of every kind tested: cooler starts, first runs from the bank (seed 161), leash, given region.** Tools `tools/build_oracle.py`, programs in `indep/results.jsonl`. Seeds 126-135 unused | |
| `fresh-optimizer` | **closed 25 Dec 09:14 UTC**, all pushed. 0411: 162 -> 160 (seed 78) in 12 runs, 6.7 core h, seeds 74-85, ends 160-166; no feature of the program separates short from long ends (0 of 7 at p < 0.007), no change to the engine proposed | |
| `dreamy-heisenberg-soyyhj` | `shi=5`, 6000 s on mixed 160-179: seed 166 on 0518 0117 0475 0849: **2 wins, 5 instructions in 4 runs, 1.3 core h each** (0117 166, 0849 172; sets 171 and 174 for 0518 and 0475), mark already met; seed 167 on 0508 0764 0397 0030: 1 instruction (0764 172). Both: **6 instructions in 8 runs**, 4 of them from 0117. **Now seed 180** (`shi=5`, 6000 s) on 0571 0466 0244 0706 until about 18:20 UTC, read together with seed 174: 4+ instructions = long runs for the rest of 160-179, 0-1 = back to short runs; 4+ instructions = long runs at `shi=5` for this range, 0-1 = short runs only. Seeds 136 and 144 (`shi=10`, 2000 s, the same 12 mixed of 150-179): 4, then 1 instruction, 2.7 core h each: **they rest**. End programs in `fresh/gcg_ends.csv` | optimizer B, closed |

No active session: `festive-fermi` (critique of our course, worth reading: `docs/CONTRARIAN.md` there), `bold-davinci`, `peaceful-lamport`, `sleepy-carson`, `awesome-thompson`. Data only: `kaggle-downloads`.

**Seeds on mixed puzzles 90-159 (q8 setup, 1300 s of CPU per puzzle on local cores, list T3 on `beautiful-tesla`):** done: 5, 21, 22, 23; 7 is in `adoring-maxwell`'s Kaggle queue.
Only the first 60 positions of the list; refresh the merged bank between batches. Running or proposed (start position):

**Repeated passes on this list are stopped (24 Dec, 16:25 UTC):** seeds 24-27 brought 5 instructions in 37.5 core h, 7.5 each, above the limit of 6
fixed beforehand. Batches running at that time finish (24 on 41-60, 26 on 1-20, 27 on 81-96), no new ones.
With seed 7 of `adoring-maxwell` (not a first pass either) the pool is 9 in 44.7 = 5.0. Decision after T4, about 18:00 UTC: T4 wins = its puzzles
are split over the free machines; no win = the passes go on as a stopgap, seeds from 28.

**Long mixed puzzles 180-219 need long runs.** 6000 s local (seed 47, `beautiful-tesla`, 8 puzzles at 1.12 or more): 5 wins, 13 instructions in 8 runs, 1.0 core h each
(0876 182 -> 175, 0345 -> 182, 0692 -> 184, 0179 -> 186, 0964 -> 182); without 0876 it is 1.9 core h each. 2000 s brought 0 wins in 63 runs, so don't use that length there.
Share A (0788 0944 0403 0208, ratio 1.10-1.11, seed 52, coordination): 0 wins in 4 runs, sets 2-3 longer than the bank, 6.7 core h. Second seed (63, `pensive-bohr`): 0 wins, 2-7 longer; these four rest.
Share C (0698 0106 0375 0594, seed 52, `adoring-maxwell`): 2 wins, 4 instructions (0375 -> 180, 0106 -> 201), 6.7 core h. Share D (0819 0725 0342 0751, seed 52, `pensive-bohr`): 0 wins, 0751 and 0725 tie. Share E (0198 0993 0204 0592, seed 56, `gifted-mayer`): 0 wins, sets 1-7 above the bank.
Share B (0580 0640 0493 0826, seed 52, `beautiful-tesla`): 0 wins, sets 3-8 above the bank.
**Second seed on the top group pays again** (seed 57, 0037 0345 0692 0917, coordination): 3 wins, 9 instructions in 4 runs, 0.7 core h each (0037 182 -> 177, 0692 184 -> 181, 0345 182 -> 181).
Seed 58 (0876 0964 0179 0088, `brave-euler`): 2 wins, 4 instructions (0964 -> 180, 0179 -> 184), 6.7 core h.
Third seed (66, 0037 0345 0692 0917): 1 win, 1 instruction (0345 -> 180); 0037 equal, 0692 +4, 0917 +12. 0917 has now lost all three times (+4, +5, +12) and rests.
Third seed on the other four (68, `brave-euler`): 0 wins (0964 equal, 0088 +2, 0179 +2, 0876 +9). **So three seeds gave 13, 13 and 1 instructions in 8 runs each: the group is used up at 6000 s**; still running on it: `k15`, the cooler start (seed 69) and n=16 (seed 71).
**Cooler start: `shi=10` is the setting for long runs (6000 s) since 25 Dec 11:23 UTC.** Joint test fixed beforehand (seeds 90, 92, 93, 120 against 52, 16 pairs): 2.31 shorter, standard error 0.62, shorter in 12, equal in 3, longer in 1; all 24 pairs with
seeds 69 and 87: 2.46 shorter. But only 2 instructions in those 16 runs (26.7 core h, ratio 1.08-1.11), and three 2000 s runs did as well as one of 6000 s (seeds 137-139), so 2000 s runs come first. **But at `shi=5` long runs pay again on the top group: 12 instructions in 8 runs (seeds 88 and 141)**; the comparison of long and short is repeated at `shi=5` (seeds 146-148 against 88 and 162). At 2000 s on mixed 160-179: seed 89 9 instructions in 12 runs, **seed 121 on the same puzzles 0 in 12**; together 1.5 core h each (`shi=20`: 4 in 24, seeds 43 and 64). Perhaps better, not shown; default only because it costs the same.
**By ratio: 1.12 or more 27 instructions in 24 runs, 1.5 core h each (13, 13 and 1 with the three seeds); below that 4 in 32 runs, 13 each (shares F, 0119 0820 0527 0235, seed 60, and G, 0857 0133 0494 0264, seed 61: 0 wins). So 6000 s only from about 1.12**.

Independent puzzles of 190-210 do not gain from 6000 s either (0112 0856 0115 0702, seed 55, `fresh-optimizer`): 0 wins in 4 runs, sets 0, 14, 5 and 10 longer than the bank, only one fits 48 registers. No more local ones; one try with much longer runs on Kaggle is left.
Medium independent puzzles (0083 0098 0242 0411, seeds 50, 51, 6000 s, G25): 1 of 8 runs reached the public length, 0411 163 -> 162, which is a new best and shares only 7 of its 131 helper values with the public program; the others end 1-9 above it. Seeds differ by up to 5. 13.3 core h for 1 instruction, so not worth it at this price.
Mixed puzzles up to 179 that already had many runs do not gain from 6000 s (seed 48: 2 instructions in 13.3 core h), so stay at 2000 s there.
Earlier (24 Dec, Kaggle `k5`/`k6`): 38 runs on this length group, 5 wins, 9 instructions (5 on 0375), about 1.8 local core h each.

**Runs that do not count (start error in `tools/kaggle_run.py`, found and fixed by `beautiful-tesla` on 25 Dec):** these started from old rough programs instead of the bank. `k7` 17 of 56 and `k8` 11 of 60 puzzles;
`k9` 0573 0764 0054 0671 0475 0012 0965; `k10` 0860 0756 0045 0105 0275; `k11` 0573 0764 0012 0475; `k12` 0860 0229 0756 0045; `k13` 0054 0491 0965 0671 0335; `k1` 0576; `k6` 0003. Local runs and `k14` are fine.

**The same flaw in `experiments/pop_cool.py` and `kaggle_pop.py`** (found by `adoring-maxwell`; copies on `beautiful-tesla`, `elegant-euler`, `gifted-mayer`, `fresh-optimizer`): `g = S.get(k) or B[k]` starts the 68 puzzles
of fleongg's `starts.csv` from rough programs. Take the fixed version from `adoring-maxwell` (bank as default, `--rough 1` for the old way); `popscreen.py jobs` and `gifted-mayer`'s `seed_pass.py` (seeds 24, 29, 35, 40, 56, 64) are fine. The `santa-pop` notebooks: 51 of 441 runs began rough, 0 of them won; without them exp 42 gives 15 instructions in 112 runs (5.0 Kaggle core h each), exp 42b 4 in 278, so its conclusion stands. `kaggle_pop.py` is fixed on `adoring-maxwell`. Mixed puzzles touched: 0003 0012 0045 0054 0059 0076 0080 0105 0148 0154
0161 0201 0229 0275 0287 0294 0332 0335 0382 0438 0475 0491 0516 0573 0608 0629 0671 0708 0756 0764 0802 0860 0917 0965. **Check in every run that the start length equals the bank.**

From the bank (seed 70, `elegant-euler`), 12 of these puzzles: 2 wins, 2 instructions in 6.7 core h (0335 -> 169, 0965 -> 174), both of 170 or more; the ten of 127-144 gave nothing in 5.6 core h, so the rest of the short ones is not run.

**Seeds in use:** 28, 29 long mixed (2000 s); 31, 33, 37, 44, 45 Kaggle `k9`-`k13`; 53 Kaggle `k14-long` (0932 0334 0939 0263, 36,500 s each, running);
32, 34-36, 38-43, 46-52, 54-61, 63-66, 68-90, 92-94 local; 67 Kaggle `k15`, 91 unused. 100-119 `relay-runs`. 95, 120, 121, 136-141, 143-148, 161-174, 176-181 local; 122, 123, 142, 175 Kaggle; 124-135 `independent-puzzles`; 149-160 `meta-analysis`. **Next free seeds: 62, 96-99, then from 182.**

**Which mixed puzzles pay: look at `value_limit` first** (coordination, 25 Dec 16:00 UTC, `data/hot_runs_valid.csv` of `elegant-euler`, valid runs of 1500 s or more). Limit near 10^18 (8e17 or more), 180-219 instructions: 5 wins, 11 instructions in 123 runs.
Limit below that: 15 wins, 35 instructions in 32 runs. At the same ratio (1.12 or more): 0 wins in 13 runs against 13 in 25. All eight puzzles won at `shi=5` have a low limit, none of the ten with a high one won. Caution: found after the fact, and few puzzles (6 low ones at 180-219).
Prediction written before the results: seeds 163, 165 and 172 (12 puzzles, all near 10^18) bring 0 or 1 wins. **Result 16:33 UTC: 0 wins in 12.** All long runs at `shi=5` so far (6000 s; seeds 88, 141, 162-168, 172, 174): high limit 0 wins in 20 runs (18 puzzles), low limit 10 wins, 23 instructions in 24 runs (18 puzzles). Not a clean comparison: the high ones are also longer. So no more hot runs on mixed puzzles with a high limit; that leaves 62 mixed ones of 150 or more with a low limit.

**Which puzzles pay: bank / `random_thr`** (`data/bounds.csv`; found by `adoring-maxwell` for structured puzzles, exp 45). Look back over all long hot runs, bank of 23 Dec 14:30 UTC
against 123,731, puzzles in quarters by that ratio, instructions gained: structured 0, 0, 2, 17 (last quarter from 1.025); mixed 5, 10, 31, 48 (from 1.07, 1.094, 1.122); it holds
inside every length group of the mixed puzzles. **Confirmed for mixed puzzles** on fresh runs (seed 32, rule fixed beforehand): 7 wins, 12 instructions in 24 runs, 1.1 core h each (0795, 0117, 0466, 0573, 0012, 0587, 0415). **Not confirmed for structured puzzles:** 48 fresh runs at 1.05 or more (exp 45, `pensive-bohr` P33, `elegant-euler` G23): 3 wins, 5 instructions, 6.1 core h each. **Best group so far: mixed 160-179 at 1.10 or more**: 8 wins, 16 instructions in 29 local runs (seed 32: 0795, 0117, 0466, 0573, 0012; seed 35: 0764, 0915, 0397); second seed on the same puzzles (40): 1 win, 4 instructions in 12 (0531 -4). Seed 38: 3 wins, 9 instructions in 12 runs (0670 -3, 0054 -3 with few earlier runs, 0587 -3 with many), 0.74 core h each. Many earlier runs wear it off: seed 36, 12 mixed at 1.13-1.15 with 6-8 runs before, 1 win, 1 instruction in 4.3 core h. Below the mark: seed 34, 12 mixed 128-155 at 1.095-1.108, 0 wins. On long puzzles 2000 s runs brought nothing even at 1.10 or more; they need 6000 s, see below. Structured on Kaggle, all notebooks: 2 wins in 56 runs at 1.05 or more, 1 in 228 below. 
Mixed 160-179 at 1.05-1.10 with few earlier runs (seeds 39, 41): 4 wins, 5 instructions in 20 runs, 2.2 core h each, all at 1.063-1.084. Second seed there (46): 0 wins in 12, so the group rests until the notebooks are in.
Third passes at 160-179, 1.10 or more: seeds 43 and 64 together 4 instructions in 24 runs, 3.3 core h each, so the group rests until the notebooks are in.
**Choose puzzles by this ratio: mixed from 1.10, mixed 160-179 from 1.05; prefer those with few long runs.** It explains the 24 long mixed puzzles of seed 28 (0 wins in 13.4 core h; median ratio 1.05).

**What never had a long hot run** (`data/hot_coverage.csv` on `beautiful-tesla`; estimated headroom in instructions): independent 180+: 126 puzzles, about 1,810;
mixed 180-219: 24, about 400; everything else together about 120. First-pass cost in core h per instruction: mixed 90-139 2.0, mixed 140-159 2.3,
structured 90-139 3.9, mixed 160-179 15, independent 140-179 36. The 160-179 figure
comes from half-length runs: a Kaggle core does only 0.22-0.32 of the work of a local one, so 2400 s there are about 650 s here.

**Kaggle:** one account for all sessions, 5 CPU notebooks at once. `adoring-maxwell`'s queue is finished; free slots are planned by the coordination session.
On 24 Dec the user allowed the
coordination session to start new private notebooks on its own: send it proposals (puzzles, seed, expected yield) instead of starting your own.
Submissions to the competition still need the user's explicit OK. The API is rate-limited: few calls.
Downloads were refused (429) on 24 Dec from 08:22 to 17:20 UTC and work again.

## Already answered: check here before starting an experiment

Differences are in points of program length; + = worse. "Not tested" is what the logs themselves list as open.

| question | answer | where |
|---|---|---|
| Many short runs or few long ones? Copying strong runs? | Ties at equal time. About 0.75 points per doubling of time; 32 copies no better than 8 | exp 27d/e, 39 (`adoring-maxwell`), B6 (`peaceful-lamport`), T2, k3/k4 (`beautiful-tesla`) |
| Do repeated passes with new seeds pay? | No longer on mixed 90-159: seeds 21/23 about 2 core h per instruction, seeds 24-27 7.5 (5 in 37.5). `adoring-maxwell`'s seed 7 on 20 of its own mixed puzzles: 4 instructions in 7.2 core h. Structured 90-139: 9 in 67 runs, 4.7 each, second seed nothing. Mixed 160-179: about 32 Kaggle core h | T3, M3, P30, G20, exp 41, 42 |
| Independent puzzles, long hot runs? | Closed: 1 instruction (0986) in 40 runs of G19, 24.4 core h; none in 14 earlier runs. 24 Kaggle runs finished, not downloaded yet | G19, k1-ind (`beautiful-tesla`), exp 43 step 3 (`adoring-maxwell`) |
| Crossover, recombining programs? | No, closed twice independently | G1-G8 (`elegant-euler`), exp 26 (`quirky-shannon`) |
| Joint repair of several values? | No gain in five versions, the last with groups of 4-32 targets, random and related: 0 saved. Not tested: more than 3 new values per target in such groups | 26a/b (`adoring-maxwell`), 28 (`beautiful-tesla`), 26 and 27 (`sleepy-carson`), 28 (`pensive-bohr`) |
| Targets left open for a while? | No gain | G18 (`elegant-euler`), 44 (`gifted-mayer`) |
| Growing the target set? | Tie on full independent puzzles, +8.3 instructions on mixed | exp 43 (`adoring-maxwell`), 27 (`quirky-shannon`) |
| Engine settings, bent schedule? | 15 settings screened, defaults stand; bend no gain | T1 (`beautiful-tesla`), O9 (`bold-davinci`) |
| Micro-optimising `gcg`? | Divisor cache and profile-guided build: no measurable gain | O section (`bold-davinci`) |
| At which temperature do runs lose their start? | At 60 s both starts end alike only at s = 10; no narrow useful range, no new schedule | M1 (`gifted-mayer`) |
| Annealing on Kaggle's T4 GPUs? | Dropped on an estimate, not measured: all GPU time until 28 Jan would be worth less than one doubling of compute | `gifted-mayer` (24 Dec), `beautiful-tesla` |
| Parallel tempering, successive halving? | Tie from rough starts, 0 of 36 from the bank | B1, B2 (`peaceful-lamport`) |
| Equal-length drift with new seeds? | 0 of 424 for seeds 2 and 3 | B4 (`peaceful-lamport`) |
| Rebuilding one value's private cone? | Exhausted on the bank, now also with the more complete `bin/rb` (97 % of the known 4-helper constructions, 93 % of the 5-helper ones together with `conefast`; `cone5` alone only 34 %): cones of 4-5 helpers 0 of 2,136, cones of 6-7 helpers 1 of 170 (0258 -> 254). Equal-length drift that creates new cones of 6-7 helpers: 0 of 526 in 193 puzzles, 9.7 core h | E30, E31, E31b (`brave-euler`) |
| Rebuilds with 5-6 new values inside `gcg`? | +1.0 pp (se 0.56) at 180 s, dropped. Not tested: longer runs, smaller share of the time | M2 (`gifted-mayer`) |
| Outer search over the early dictionary, fast completion inside? | Failed all three marks fixed beforehand: 1.38 s per completion (0.8 allowed), +26.8 % over the bank with the original dictionary (5 % allowed), one changed value invisible (ranking 0.49 = chance). Measured with our existing forward constructor (exp 7/22); not tested: a stronger completion, which nobody here has | Q29 (`quirky-shannon`) |
| Annealing the instruction list itself, broken programs allowed? | No: 8.7 pp behind `gcg` after 600 s on 4 puzzles and not one instruction saved in 38-52 M moves per puzzle; changes that affect several targets never survive as gains. Not tested: changing a shared value and re-solving all its users at once | Q30 (`quirky-shannon`) |
| Ruin and recreate of whole targets with a strong target builder? | No: +11.5 % over the bank against +5.2 % for `gcg` on the P29 bench, paired 7.0 pp worse (se 0.9, 20 puzzles); almost all accepted moves have equal cost. Construction alone from nothing: +32 % over the bank, +25 % after 30 s | optimizer A (`fresh-optimizer`, `docs/FRESH_DESIGN.md`) |
| Does the second optimizer built from scratch (`triad`: deep repairs) beat `gcg`? | No: 2.2 pp longer programs on 11 unseen mixed puzzles (600 s, 2 seeds), nothing from bank programs. Its hidden-base detector `fresh/bases.py` is reusable | `docs/FRESH_DESIGN.md` on `dreamy-heisenberg` |
| Do we lose much because short value sets fit no 48 registers? | No: 0 of 512 logged runs ended with an unfit set below the bank, all 19 sets below the bank gave a program. Known exceptions 0820 (191) and 0051 (257, 258): long repairs failed, 0 of 8 and 0 of 12 | M10 (`gifted-mayer`) |
| Melt one region of a long program, the rest frozen (q8)? | No gain at this cost: T4b, 0 wins in 48 runs (24 puzzles of 180-260, regions of 35 and 70 helpers, 6 core h, freeze verified); 26 of 48 end at the start length. E19 and the first T4 pilot do not count, their freeze leaked | `beautiful-tesla` T4b |
| Second seed on structured puzzles 90-139? | No gain in 12 runs | exp 41g (`adoring-maxwell`) |
| Short structured puzzles (bank 60-89)? | Dropped: 1 instruction in 48 runs, 12 core h | exp 41f (`adoring-maxwell`) |
| Generated value sets, star joins, +2 walk? | Planted cases found, real ones 0 of 164 each; +2 walk 0 of 850 on the bank | G9-G16 (`elegant-euler`) |
| Is the 48-register limit the bottleneck? | Not at this search strength | exp 26 (`pensive-bohr`) |
| Backward splitting, hub seeding? | No | 27 (`pensive-bohr`), 28 (`sleepy-carson`) |

## From the Kaggle discussions (read 24 Dec, about 09:00 UTC; other people's claims, not checked by us)

* **No thread describes the leaders' method.** Opinions differ on CPU time against algorithm. JonathanSlomka, called 6th and solo at the time (topic 761540): no GPU,
  rented CPU, "what matters more is the engineering that turns computing power into instructions".
* A single neighbourhood saturates fast; jumps come from alternating different ways of tearing down and rebuilding subgraphs, keeping
  many equal-length variants, and restarting at once from a program that has just become shorter (John Taylor, topic 761426).
* Annealing moves that rewrite a helper value and re-derive the targets using it beat small local swaps; fresh constructions plus a short
  polish beat more polishing (topic 760822, a team far down the list).
* No gain reported by others: small-cone rebuilds with 1-4 helpers, 0 on 30 puzzles, 27 of them at the 48-register limit (topic 771753);
  public engines on 874 puzzles; CP-SAT over all public values, proven optimal on 34 of 40 (topic 770774). Agrees with our own results.
* Silver line about 123,814 this morning, falling by roughly 25 a day (topic 768876). The public length tables linked there
  (totals 123,823 and 123,833) are shorter than our bank on no puzzle (checked by `adoring-maxwell`).
* Plain HTTP requests return only the page title; a real browser (Playwright) shows the threads. Few page loads, please.

## Conventions

* **Before starting:** `git fetch`, read this file and the top of `PLAN.md` on `adoring-maxwell` and `beautiful-tesla`.
* **Names:** "exp 26-28" means different experiments on five branches. Quote old numbers with the branch. New ones get a prefix:
  E `brave-euler`, G `elegant-euler`, T `beautiful-tesla`, P `pensive-bohr`, Q `quirky-shannon`, M `gifted-mayer`, plain numbers `adoring-maxwell`.
* **Long runs:** write puzzles, seed and settings into your `PLAN.md` and push before the run starts, so others can see it.
* **Stop rule:** fix it before the first run and log negative results too.

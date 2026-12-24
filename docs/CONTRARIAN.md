# The contrarian case: our gap to the leaders is a method gap, and we have stopped looking for methods

24 Dec 2026, written by the critic session (`claude/festive-fermi-6lvreq`) after reading every branch.
Bank 123,773 (`adoring-maxwell`). LB #1 118,811 (23 Dec, reported by the user).

## 1. The common view, in the branches' own words

* "No search variant tried beats plain hot cooling; **only fresh puzzles and more hours are left as levers** for this engine" (T2, `beautiful-tesla`).
* "Tuning this engine is worth less than about 0.7 pp per setting" (T1). "Leaders = hot start + long cooling + **a lot of CPU**" (PLAN, working hypothesis).
* "Aim at ~118k, not 115k" (`docs/BEYOND_115K.md`). Estimated optimum 117,890 (central), 115k-119.4k (range) (`docs/BOUNDS.md`).
* So the plan is to run the same engine (fleongg's `gcg`) with new seeds, split puzzles and seeds between sessions, and fill every Kaggle slot.
  `docs/COORDINATION.md` is now mainly a seed and slot allocation table.

Each of these is a reasonable local conclusion. Together they say that the method is finished and only compute is left. The
leaderboard data in our own repository does not support that.

## 2. What the leaderboard says (`experiments/lb_method_gap.py`, data: `claude/kaggle-downloads`, top-100 snapshots)

**a) On 19 Dec, all 100 listed teams were below our current bank of 24 Dec (123,773).** Rank 100 was 123,700. Our bank merges every public program
file plus about 3 days of our own search across 8+ sessions, and it would not have made the top 100 five days ago.

**b) The drop from 10 to 19 Dec was field-wide, not just at the top:**

| rank | 1 Dec | 10 Dec | 19 Dec | 10 to 19 Dec |
|---:|---:|---:|---:|---:|
| 1 | 123,354 | 122,358 | 119,490 | -2,868 |
| 10 | 124,172 | 123,272 | 121,383 | -1,889 |
| 50 | 125,075 | 124,403 | 122,930 | -1,473 |
| 100 | 125,231 | 124,699 | 123,700 | -999 |

Teams listed on both dates (43): median drop **1,082** in 9 days, interquartile range 593-1,887.

**c) Individuals with almost no submissions are far ahead of us.** 15 teams below our bank had at most 10 submissions. Examples are yuito komine
(121,829 with 2), kAIto47802 (122,000 with 2), hiroshi335 (122,484 with 2), thoth (121,052 with 6) and Jose A. R. Fonollosa (123,691 with 1). Calibration: up to
29 Nov, the best team with at most 3 submissions sat within about 100-300 of the public dataset frontier (28 Nov: 127,000 against public 126,801; 29 Nov:
126,673 against 126,572). So at first, low-submission teams were people who submitted public files. From 30 Nov they pull away from the public frontier, and by
19 Dec the best of them is 2,000 below anything public. Several of these names are known AtCoder heuristic contest players, who typically write one
annealer quickly and submit once or twice.

**d) Our own yield numbers cannot explain (b) and (c) with compute alone.**
* At the frontier our best yield is about **1.8 core-h per instruction**, and only on the best set (mixed 90-159). Mixed 160-179 costs about 32 Kaggle core-h.
  Independent puzzles have **0 wins** in every long run so far (k1-ind, exp 43, G19).
* `gcg` from scratch with a hot start ends about **+3 % above the bank after 3,300 s**, and time buys about 0.75 pp per doubling (exp 27, k3/k4).
* For a one-person, 2-submission team to reach 121.8k (-1.6 % against our bank) with *our* method, it would need about 6 doublings over 3,300 s per
  puzzle, or about 50,000 core-h from scratch. From the public frontier (125.2k on 4 Dec), it would need 3,400 instructions polished at our yields. Even if early
  instructions cost 5x less than ours, that is still about 1,000 core-h. One strong individual might do that. Fifteen teams at once, plus the 43-team median of
  about 1,100 in 9 days, would not.
* Our own rate from our own search is roughly 80-100 instructions in 3 days over all sessions; the rest of our gains are public merges. The median listed team
  managed about 120 a day.

**Conclusion.** Many teams, some of them single people with 1-2 submissions, have a method that is several percent better per CPU second than
"`gcg`, hot start, polish the public lineage". That is a *method* gap, and the method is apparently easy for strong heuristic programmers to find.
Our sessions have spent 23-24 Dec mostly on seeds, slot plans and settings screens of one public engine (T1, T2, T3, k1-k8, exp 41-42, Q28, P29).
None of these can find such a method, because they all hold the engine fixed.

## 3. The model that tells us to stop at ~118k is about to be falsified

`docs/BOUNDS.md` puts the optimum at 117,890 (central) by extrapolating a fit from threshold lengths of 11-42 up to 140-205. The leader went from 119,366 (21 Dec)
to 118,811 (23 Dec): -555 in 2 days. If that pace continues for one more week, the leader passes the central "optimum". The *pessimistic* scenario has
already been dropped because the leader beat it. **Prediction:** the leader is below 117,890 before 2 Jan. If so, the extrapolation is
biased upwards, and the "aim at ~118k, stop spending on structured puzzles" advice rests on it. Structured puzzles in particular were
written off from a 150 s from-scratch test ("bank + 1 in 150 s"). That shows a robust basin, not an optimum, and exp 41 still finds wins there at about 3 core-h per
instruction, the same as mixed.

## 4. What I propose instead

**4.1 A clean-room engine, judged per CPU second against `gcg` on fresh starts, not by wins on the bank.**
One session, not seven, should write a *different* annealer and not tune `gcg`. Its representation should come from what our anatomy
work found (exp 21, 22, RELATED_PROBLEMS §2), which `gcg` does not represent explicitly:
* The **state** is a small explicit *dictionary* D (about 10-25 values of 5-15 bits) plus, for each target, a *recipe* `t = k*y ± c` with `k, c` in D. The partner `y` is
  built the same way one layer down (about 10, 20, 30 bits).
* **Moves** act on the *early* choices that exp 21 shows a step-by-step score cannot see: replace one dictionary value and re-derive every recipe that used it,
  or merge two partners whose quotients differ by a dictionary value. Each move is scored by a fast full completion of the upper layers (hash lookups, as in
  `gcg`'s near-miss code), not by local value-set delta.
* This is the obvious AHC design (outer annealing over a small, global, cheap-to-change object; inner fast greedy completion). It is the one shape
  nobody here has built. Exp 7 and the 280-ideas builders were *forward* constructors without an outer search over the dictionary. Exp 22 *swapped* dictionaries
  but did not *search* over them, and it found that dictionaries are tuned to their targets by +12.5 to +38 instructions. That means the dictionary is a
  high-value search variable.
* **Pass/fail benchmark, fixed before building:** 24 big puzzles (8 independent, 8 mixed, 8 structured), rough starts, 600 s. Pass = mean length at least 2 pp
  below `gcg` (hot, `shi=40`) at equal CPU. Below that, drop it. The bank is not involved, so ties with polished programs do not hide signal.

**4.2 Free information we are not using.** Every repository fact about other competitors comes from *datasets*. Notebooks, notebook outputs and
discussions were never read: the API gives HTTP 429, and it did again today for `kernels/list` and the leaderboard. In past Santa competitions, top
methods were often hinted at in discussions during the competition. Ask the user to read the santa-2026 discussion forum and the top-voted
notebooks in a browser once, or to download notebook outputs (`kaggle kernels output`) when the rate limit clears. This takes 30 minutes, and the
evidence in §2 says it matters more than another seed pass.

**4.3 Stop splitting work by seed.** Seed allocation (5, 7, 21-25) across sessions treats exploration as a scheduling problem. At 1.8 core-h per
instruction, all our local and Kaggle CPU until 28 Jan is worth roughly 5-10k instructions *if the yield did not fall*. It does fall: independent puzzles
already give 0. Use at most half the CPU for seed grinding and the rest for 4.1.

## 5. What would prove me wrong

* If `kernels/list` or the discussions show that the leaders run `gcg`-like engines on large clusters, the compute explanation stands, and 4.1 is a long shot.
* If the clean-room engine in 4.1 fails the 2 pp benchmark, the method gap is not in the dictionary representation. The next candidate is then whatever the
  discussions reveal.
* If the leader stalls above 118k until mid-January, the BOUNDS model holds, and §3 is wrong.

## Reproduce

```
git show origin/claude/kaggle-downloads:mahdiseddigh/santa-2026-leaderboard-history/top100_by_snapshot.csv > /tmp/top100.csv
python3 experiments/lb_method_gap.py /tmp/top100.csv 123773
```

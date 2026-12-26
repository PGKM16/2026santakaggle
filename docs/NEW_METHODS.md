# New search methods: attempts and results

Session `claude/new-methods`, 26-28 Dec 2026. Examiner: `experiments/exam.py`, log `experiments/exam_log.jsonl`. "Over" = instructions above the bank
(0732 106, 0767 99). Reference, not an attempt: the public engine from a neutral start.

| # | method | idea | result (over the bank) | why it failed / next |
|---|---|---|---|---|
| ref | `ref_gcg` | public slow-cooling engine, 55 s | 0732 +1 +3, 0767 +1 +1 | - |
| 1 | `collapse` | anneal only shared values, private helpers computed exactly, open values allowed at a price | 40 s, 1 seed: +49 at best on 0767 | an open value gives no direction; two-step helpers are rare above 2^25; 10,000 moves per s |
| 2 | `backbeam` | backward beam: resolve the largest needed value, price each needed value by its best relation | development runs of 5-8 s, 1 seed: about 129-138 on 0767 | wider beam does not help, the price estimate is the limit |
| 3 | `pricebeam` | the beam repeated, values of the current program cost 1, a random part loses that | 12 s: 131-132 on 0767, 140 on 0732 | 0.4 s per rebuild, no progress after the first ones |
| 4 | `engine_sp` (`tools/build_sp.py`) | engine blind spot removed: helpers used only as w+w or w*w | 55 s: 0732 +1 +1 +2 +2, 0767 +1 four times; 14 s pairs on 0732 0144 0801: -0.86 (se 0.45) | a real gap on planted squares, but not the reason for bank+1. **300 s, 4 seeds: 0732 +1 +1 +1 +3, 0767 +1 four times: no signal** |
| 5 | flooding (plan=9) | restarts, helpers of earlier ends randomly forbidden | 76 s with other jobs running: 0767 102 103, 0732 112 117 | forbidding about 10 helpers usually costs several: the puzzles have a backbone |
| 6 | pool merging (plan=10) | 60 % restarts, then coolings that draw 90 % of the adds from earlier ends | 81 s: 0767 100 100, 0732 111 110 | merges only return their parents |
| 7 | backbone | helpers common to quick ends become extra targets, short coolings of the rest | 0767, 39 of 72 helpers fixed: 100 in 32 of 32 runs of 2 s (free runs of 14 s: 100-103); 0732, 22 fixed, 5 s: 107-114. The backbone came from 72 earlier runs of 14 s, so this is not a fair 300 s examination | much faster, but the same wall: never below bank+1 |
| 8 | near-square hints | t = w*w + small remainder, seen from the targets alone: w and w*w required | 55 s, 4 seeds, 6 mixed training puzzles, mean difference to runs without: -3.5 -2.75 +0.75 (+1.75) +4 -0.75 +0.25; 0767: 101-104 | about 0 on average, closed |
| 9 | `crystal` | rounds of quick independent coolings, helpers found by several runs are held in the next round | hard requirement: worse, and no program above about 40 required values. Held only while hot, compact start, 100 s of CPU per result, 6 mixed training puzzles, 2 seeds: on average about 3 longer than one plain 100 s run (better on 1 of 6 puzzles) | closed: ten-second runs agree on too many wrong helpers |
| 10 | `voteforce` | values h with x = h*a+c for several x of the program (a, c known) are voted for, one is forced in, the program repaired by a 1.5 s cooling | 5 training puzzles, 150 s, 2 seeds, mean length: forced 111.2, same coolings without forcing 111.7, plain 112.1 (within noise). Given a true missing helper (12 s, 8 seeds, diagnosis only) runs are shorter on 4 of 6 puzzles, up to 2.6 | **examiner, 300 s, 2 seeds: 0732 +1 +2, 0767 +1 +1; without forcing (`reheat`): 0732 +1 +1, 0767 +1 +1. No signal, closed** |
| 11 | learned preference (`ga`, `gb` in the engine patch) | helpers used as factors in products are more often right than those held by sums only (from other puzzles; leave-one-out AUC 0.71 structured, 0.83 mixed, `experiments/prior_check.py`): sum-only values are added less often | 25 s, 10 training puzzles, 2 seeds, mean difference to the plain engine: +2.8 (se 0.85) at 0.4, +3.5 (1.1) at 0.15, +5.3 (1.1) at 0.05 | clearly worse: values held only by sums are needed on the way, closed |
| 12 | learned weight (`lb`, `experiments/cand_model.py`) | logistic model on 18 relation features of every possible addition to a hot set (snapshots of 3 runs on 15 mixed training puzzles; label: helper of the bank program), additions weighted with exp(lb*score) | leave-one-puzzle-out AUC 0.90 on additions, but mostly from small numbers: about 0.65-0.80 above 2^14 (first 6 puzzles). Live test running | in development |

Attempts 2, 3, 5 and 6 were development runs outside the examiner log. The hold-outs 0144 and 0801 were used for the pairs of attempt 4, not for tuning; 0144 also served in the settings scan of attempts 2 and 3.

**Second blind spot of the engine: t = w*w + c with a deep helper w.** `experiments/plant_battery.py` (10 structure types, helpers of 5 steps, 8 s): planted 32-33 instructions,
engine with the self-pair fix 40-56 in 6 of 6 cases. Products, sums, differences of products and shared hubs are mostly found at or below the planted length (exceptions: 1 of 6 products, 3 of 6 products + c).
Deep squares occur in many bank programs of the training puzzles. A near-square target (remainder small against the root) is a hint computed from the targets alone.
On 0767 the two near-squares do not help (required as extra targets: 101-103); on mixed training puzzles the mean effect is about 0 (attempt 8).

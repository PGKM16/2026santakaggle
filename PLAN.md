# Santa 2026 — plan

Deadline 28 Jan 2027. No fixed milestones: build, measure, keep what wins.

## Where the competition stands (21 Dec)

| | total |
|---|---:|
| LB #1 (wata) | **119,366** |
| LB #2 / #3 / #4 | 119,482 / 120,300 / 120,498 |
| best published lengths (liuzewen123, no programs) | 124,053 |
| **our bank** = merge of all public programs (`data/best.csv`, 22 Dec) | **124,132** |

The public frontier is a local optimum ~4,800 instructions (3.9%) above #1. Public teams polish it at ~1 instr/hour;
that cannot close the gap. We need a **different basin**, not more polishing.

## What the puzzles look like (`data/puzzles.csv`)

* 1,000 puzzles, all 48 registers. **850 "big" puzzles** (28–32 targets of ~1e14–1e17, 1–6 small starts ~1e2) hold
  **119,612 of 124,156** instructions. The gap to #1 ≈ 5.6 instructions per big puzzle.
* In big puzzles: **61% of instructions are shared scaffold** (feed ≥ 2 targets), 39% private chains (1–7 per target,
  mostly 1–3). Targets are made by + (43%), − (39%), × (18%). Packing: 8.3 target-bits / instruction; a counting bound
  (≈ log2(4·48²) per instruction) is ≈ 13, so there is room in principle.

## Where the research stands (22 Dec) — read this first

Two sessions worked in parallel on 21–22 Dec (main: exp 1–21, 22c; research: exp 22, 22b, 23–25 and the survey
below); their branches were merged here. The Strategy section further down is the original plan and is out of date.
Bank: `data/best.csv` = **124,132** (merge of all public programs, 22 Dec). Nothing we built has beaten a best program yet.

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

**Recommended next steps**
1. ~~**Joint repair inside slow cooling:**~~ (exp 28: never fires at ≤ 3 new values per target) use `bin/mitm enum` + the CP-SAT minimum-union selection
   (`experiments/joint_decode.py`: `enum`, `select`) as a near-miss move in the slow-cooling annealer: rip out the
   cones of k targets, re-solve them jointly, accept by temperature. Not tried yet by anyone we know of.
2. Run exp 25 (long waypoint test) — script ready.
3. Late-phase anatomy (open question below).
4. Spend Kaggle CPU only once one of these beats a best program on our own cores.

**Open research question (late-phase anatomy):** how are the partners built so cheaply? What are they made from, how
often do two partners share a value and how many levels down, and do two targets with a shared partner differ by a
dictionary value?

**Tools** (build with `make`): `bin/mitm` (exact min tree size over a pool; modes default / `pairs` / `enum CAP SLACK
WB`), `bin/rank` (exp 21 score), `bin/hidden` (Pollard-rho divisor census), `bin/swap` (exp 22 rebuild), `bin/elf`
(core engine: resched / recomplete / aco / grow), `src/melt.patch` (applies to public triwalk). Python: `santa/core.py`
(replay = exact referee, recipes_of, needed_recipes, write_submission), `santa/schedule.py` (48-register scheduler).
Data (not committed, download from Kaggle): `data/puzzles.csv`, families in
`data/raw/santa-2026-dag-lns-programs/families.csv`. Run logs go to `runs/` (not committed).

## P29: test bench for engine moves (24 Dec, branch pensive-bohr, for `gifted-mayer`)

Asked by the coordination session (approved by the user). Experiment numbers on this branch: 26–28 stay as they are
(quoted elsewhere); new ones are P29, P30, ...

**Purpose.** Decide whether a new engine move (from `gifted-mayer`) is a real gain: same puzzles, starts, seeds, time and thread count every time,
paired against the plain engine, with a known noise level.

**Puzzles** (`data/bench.csv`, frozen reference length `ref` = bank 123,773 of 24 Dec): 24 big puzzles, none of the hard 8
(0012 0054 0076 0148 0154 0275 0294 0332), all with a rough start in fleongg's `starts.csv`. Families from `data/bounds.csv` (`beautiful-tesla`).
* independent (7, all that have a fleongg start): 0576 0829 0098 0381 0207 0129 0982
* mixed (13): 0059 0382 0608 0080 0105 0161 0629 0802 0671 0438 0335 0965 0003
* structured (4): 0116 0769 0039 0757

**Starts** (`data/bench_starts.csv`, built by `experiments/bench_starts.py`): the first valid program of fleongg's `starts.csv`
(Apache 2.0), +7 to +20 % over `ref`. *Tried and dropped:* 5 more independent puzzles (bank 196–253) with bank-free Horner starts
(`rough()` of `bounds/hidden_share.py`). The engine refuses sets beyond its limits (512 values, 65,536 derivation triples; the many
small Horner digits make the triple count explode): chunks of 4 targets were never polished (starts +77 to +166 %), chunks of 2
stop polishing near 240 instructions (0285: 370 vs ref 196). A usable bank-free constructor for big independent puzzles does not exist here.

**Protocol.** `experiments/gc_arms.py` (from `gifted-mayer`, extended: `--bench`, `--startfile`, `--seeds`, `--base`, a binary per arm with
`bin=`, adds per run). Base settings `deep=1 h=1 M=200 shi=10 slo=0.1 shr=0.03`, rb 0.5, 600 s, 1 thread per run, 4 runs at once,
seeds 1 2 3. Run name `bench600`; the plain-engine arm is `base` and is stored once:

    python experiments/gc_arms.py data/raw/fleongg bench600 600 "base=" --bench data/bench.csv --startfile data/bench_starts.csv --starts 1 --seeds 1,2,3 --base "deep=1 h=1 M=200 shi=10 slo=0.1 shr=0.03"
    python experiments/bench_report.py bench600

A new arm: same command with `"base=;base2=;NAME=bin=PATH key=value"` (base is skipped, already stored; base2 = plain engine again,
checks the machine speed via adds). The engine is not deterministic (it is time-driven): the same seed gives different results.

**Measures.** Main: final value-set size (every run, ignores registers), as % of `ref`, paired with base. Program length only where
both arms have a 48-register program. Per family and start source. Adds per run.

**Stop rule for a move (set before any move is measured).** Gain = mean paired set difference < 0 by more than 2 se over the 72 pairs,
and program length not worse by more than 1 se. Otherwise drop. A move that wins only on one family is reported as such and
re-tested on 24 more puzzles of that family before it counts.

**Screened puzzles.** A move screened on bench puzzles (`gifted-mayer`'s M2 screen used 0003 0129 0207 0381 0438) starts with an
advantage there: the decision uses `bench_report.py NAME --exclude <screened ids>`; the full report is given for reference.

**Other engines** (e.g. the clean-room engine of `festive-fermi`, docs/CONTRARIAN.md 4.1): arm `x=cmd=PATH k=v`, called as
`PATH --puzzles data/puzzles.csv --id ID --start START.json --secs S --seed N --out OUT.json [--k v]`, one thread, output = best program
(JSON list). No set size for those: judge by program length. Its pass mark (coordination): at least 2 pp below plain gcg at equal CPU time.

**Baseline result (24 Dec, 72 runs, 600 s each, `bench600` arm `base`).** From starts +7 to +20 % over ref:
final set +7.66 % over ref, program +5.23 % (where one exists). Noise: within-puzzle SD over seeds 1.94 pp (set),
1.74 pp (prog) -> smallest detectable paired difference over 72 pairs ~0.9 pp for both (2.8 sd / sqrt n, no shared noise).
Adds per run 38.7 M. By family:

| family | n | set % over ref | SD over seeds | prog % over ref | runs without 48-reg program |
|---|---|---|---|---|---|
| independent | 7 | +9.50 | 1.80 | +5.42 | 12 (0381 0207 0129 0982: all seeds) |
| mixed | 13 | +7.85 | 2.08 | +6.22 | 0 |
| structured | 4 | +3.86 | 1.70 | +1.86 | 0 |

The 72 base runs are kept in `data/bench600_base.jsonl`: in a fresh checkout run `cat data/bench600_base.jsonl >> runs/gc_runs.jsonl`
before adding an arm, so base is not rerun. No run reached ref (bank is the product of far longer runs). On 0381 and 0207 the set grows past the start (215-220 vs 202,
234 vs 223): with shi=10 the engine keeps more values than it can place in 48 registers; those two are in the M2 screen anyway. A family
test alone (n = 4 to 13 puzzles) can only see ~1.5-2.5 pp. A move must therefore gain about 1 pp of a ~6-8 pp gap to pass.

**Cheap first filter** (agreed with `gifted-mayer`): the G4/G7 task on `elegant-euler` (a known improvement with one needed value
missing, 3 of 26 solved). Only the 600 s bench decides.

## P30: bank runs, seed 26, on beautiful-tesla's mixed list T3 (started 14:27 UTC, 24 Dec)

Proposed by the coordination session (seeds: beautiful-tesla 25, gifted-mayer 24, elegant-euler 27). List `data/mixed_t3.json`
(96 mixed puzzles with bank 90-159, from `claude/beautiful-tesla-g27rjs`), positions 41-60 first, then 1-40, stop at 60.
Engine `bin/gcpop` = fleongg's slow-cooling engine (Apache 2.0, Kaggle dataset fleongg/santa-2026-slow-cooling-engine-and-programs)
patched by `tools/build_drift.py` (from beautiful-tesla): `python3 tools/build_drift.py data/raw/slow-cooling/engine gcpop`.
Queue `runs/kjobs/seed26.json`; one batch = `python3 experiments/popscreen.py jobs runs/kjobs/seed26.json 20` (4 processes,
1300 s each, q8 = shi 20 slo 0.08 plan 7 seg 24 n 8 k 2, hot start from the bank, wins replayed into data/best.csv), ~1 h 50 min.
Refresh the bank (merge the other branches) between batches. Bench jobs take priority.
Go-ahead: the user delegated approval to the coordination session (their own message there, 14:26 UTC, checked in its transcript).
Batch 1 (positions 41-60, 14:27-16:15 UTC, 7.2 core-h): 1 win, 1 instruction: 0629 139 -> 138. Bank after merge 123,753.
Batch 2 (positions 1-20, 16:16-18:05 UTC, 7.2 core-h): 1 win, 3 instructions: 0413 139 -> 136. Batch 3 cancelled by the coordination session
(pooled seeds 24-27: 7.5 core-h per instruction, above the limit of 6). Seed 26 total: 4 instructions in 14.4 core-h (3.6 each).
P31 (from 18:05 UTC): seed 29, 2000 s, q8, on 13 mixed puzzles 180-219 with one Kaggle run (coordination share): `runs/seed29.sh`.
P31 result (18:05-20:18 UTC, 13 x 2000 s = 7.2 core-h): **no win**. 6 ties (0345 0692 0826 0119 0932 0725), 6 longer by 1-5
(0876 +2, 0793 +5, 0403 +2, 0208 +1, 0373 +2, 0993 +1, 0251 +2). Machine free for the bench.
P32 (from 20:19 UTC): seed 36, 1300 s, q8, 12 mixed 90-159 with bank/random_thr 1.13-1.15 and 6-8 earlier runs each (coordination share; yes if 2+ instructions): `runs/seed36.sh`. Bank at start 123,724.
P32 result (20:19-21:24 UTC, 12 x 1300 s = 4.3 core-h): 1 win, 1 instruction (0838 128 -> 127) -> below the yes mark of 2. 2 ties (0860 0194),
9 longer by 1-6 (0062 +6). Bank 123,723.
P33 (from 21:26 UTC): 12 of adoring-maxwell's exp 45 (structured, bank/random_thr >= 1.05, no full-length local run), same flags: q8, 2300 s, seed 3, from the bank:
0884 0220 0337 0743 0967 0549 0463 0462 0081 0429 0642 0758. `runs/s45.sh`. Bank at start 123,720.
P33 result (21:26-23:21 UTC, 12 x 2300 s = 7.7 core-h): **no win**. 4 ties (0743 0884 0337 0549), 8 longer by 1-2. Bank 123,720.
M7 seed 2 for `gifted-mayer` (23:25-01:10 UTC, run `m7a`, 13 mixed bench puzzles, 600 s, container restart at the end, 0003 rerun): set vs base
b10 -0.78 pp (se 0.86, 9/1/3), b40 -0.81 (se 0.86, 7/1/5); prog b10 -1.44 (se 0.74), b40 -0.92 (se 0.72). Adds: base 34.2 M, b10 30.9 M, b40 25.3 M. gifted-mayer pools with seed 1.
M7 step (b) (from 01:11 UTC, run `m7b`, gifted-mayer's 12 off-bench mixed puzzles `data/m7b_starts.csv`, 600 s, base vs b10, seeds 1-2 here, 3-4 at gifted-mayer).
**Runs although step (a) missed its 1.0 pp mark** (pooled 26 pairs: b10 -0.61 pp, se 0.63; b40 -0.62, se 0.59): the coordination session went past that rule
knowingly, since (a) could not see 0.6 pp reliably. Rule of (b), fixed before: over seeds 1-4, b10 at least 1.0 pp shorter in programs with t >= 2 = default for
mixed puzzles; otherwise dropped for good. Raw records -> `data/m7b_seed12.jsonl`.
M7 step (b) seeds 1-2 result (01:11-03:10 UTC, 48 runs, 8 core-h): b10 vs base, set -0.32 pp (se 0.55), prog -0.05 pp (se 0.50), n 24. gifted-mayer pools seeds 3-4.
P34 (from 03:10 UTC): share D, long mixed 0819 0725 0342 0751, seed 52, 6000 s, q8: `runs/seed52.sh`. Bank at start 123,653.
P34 result (03:10-04:51 UTC, 4 x 6000 s = 6.7 core-h): **no win**. 0751 186 and 0725 190 tie, 0342 +4, 0819 +2. Bank 123,653.
P35 (from 04:52 UTC): second seed on 0788 0944 0403 0208 (ratio 1.10-1.11), seed 63, 6000 s, q8; fixed before: 0 wins = these four rest. `runs/seed63.sh`.
P35 result (4 x 6000 s = 6.7 core-h): 0 wins. 0788 203 (bank 200), 0403 205 (203), 0208 203 (201), 0944 196 (189). By the fixed reading these four rest. Bank 123,643.

P36 (from 06:34 UTC): population size at 6000 s. n=16 k=4 (seg=24 shi=20 slo=0.08 shr=0.03), seed 71, on 0876 0964 0179 0088 from nifty-feynman's starts (175/180/184/189, checked). Control: brave-euler n=8 k=2 seed 68 from the same starts. Fixed before: mean final set at least 2 shorter = second round on the other four; within 2 = n=8 stays; 2 longer = dropped. `runs/seed71.sh`; popscreen jobs now take a per-job `cfg` override.

P36 result (4 x 6000 s = 6.7 core-h): 1 win, 0964 180->179. Final sets against the starts: 0876 178 (175, +3), 0964 179 (180, -1), 0179 186 (184, +2), 0088 189 (189, 0); mean +1.0. Comparison with the n=8 seed-68 control is with the coordination session. Bank 123,621.

P36 reading (coordination session): against brave-euler's n=8 seed 68 from the same starts, n=16 ended 2.25 shorter on average (0964 179/180, 0088 189/191, 0179 186/186, 0876 178/184), so n=16 gets a second round.

P37 (from 08:22 UTC): second round of n=16 k=4, now with the cooler start shi=10 (else q8), seed 94, 6000 s, on 0037 0345 0692 0917 from this bank unmerged (177/181/181/192, checked; same starts as beautiful-tesla's seed 69). Control seed 69 (n=8 k=2 shi=10): 176/177/178/196. Fixed before: mean 2+ shorter = n=16 standard for long runs; within 2 = n=8 stays; 2+ longer = dropped. Merge nifty-feynman only after the run. `runs/seed94.sh`.

P37 result (4 x 6000 s = 6.7 core-h): 2 wins, 0345 181->180, 0692 181->179. Final sets against seed 69 (n=8 shi=10, same starts): 0037 177/176 (+1), 0345 180/177 (+3), 0692 179/178 (+1), 0917 195/196 (-1); n=16 mean 1.0 longer. By the fixed reading: within 2, n=8 stays standard. (P36 had 2.25 shorter, mostly 0876; over both rounds the difference is about 0.6 shorter, no effect visible.) Bank after merging all branches: 123,579. Session closed, see docs/CLOSING_pensive-bohr.md.

Driver `runs/seed26.sh` (3 batches, bank merged from all branches before each: 123,760 at start), log `runs/seed26.log`. Smoke test (20 s, 0621): runs.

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
Not found in what we read: (1) near-miss moves that repair several targets jointly, (2) thousands of annealing replicas on a GPU,
(3) both together. Slower cooling alone is not enough: 4x time buys ~1.3 pp and 640 s still sits at +7.7 %.
Exp 23's melt is a crude version of slow cooling without near-miss moves.
**115k** is 7.4 % below our bank and 3.7 % below #1: no evidence for or against it yet.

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
| 25 | 22 Dec | `experiments/waypoints_long.py`: long waypoint test, 3 separately built starts per puzzle (pairwise overlap ≤ 10 %), slow-cooling runs from each; a waypoint = non-target value found from ≥ 2 different starts and absent from all starts | **Script written, not run yet.** Needs the slow-cooling engine directory (`ENGINE_DIR`, fleongg `gcg.cpp`, not committed). |
| 26 | 23 Dec | `experiments/register_cap.py` + `src/nreg.patch` (register count as a compile-time `NREG` in fleongg `gcg.cpp`): is the 48-register cap binding? Anatomy first: 263 of 850 big best programs peak at 48 live registers, none recomputes a value, none has a dead instruction. Test: same engine, starts, seeds and time, 48 vs 64 registers; 8 big puzzles at the cap + 8 peaking ≤ 36, 2 seeds, 30 s, 4 threads | **Not binding at this search strength.** From rough starts: 64 − 48 = +0.12 (se 0.64) at the cap, −0.12 (se 0.29) below it, although 64-register runs did use up to 64 registers. Reheating the best programs: no 64-register run beat a best program; −0.70 (se 0.40, 5 pairs) at the cap, +0.25 (se 0.25) below it. (3 cap puzzles gave no 48-register result at all in reheat mode, cause not checked.) So register pebbling / recomputation is not where the gap to #1 is. Context (same session): mapping to related problems: multiple constant multiplication and shortest linear programs are the closest relatives, none has a solver that scales here; addition sequences (Bos–Coster) are dominated (target reused as an operand in only 7 % of target recipes; best programs: 40 % big ± small, 31 % big ± big, 18 % with ×). |
| 27 | 23 Dec | `experiments/backward_split.py`: backward splitting (from the shortest-linear-program literature) as a constructor of starts. Pending values are split backwards: q = a op w (a built or pending, w new pending, shared by construction), q = k·m + r, and q = a op (b op c) via a hashed table of pairs of built values; softmax choice, cost = bits / BPO. First checked fleongg `gcg.cpp`: its joint near-miss rebuild (2–3 targets sharing a helper or numerically close, splits d1 op d2, A·B ± R, d1 ± k·w, Horner) already is backward splitting as an annealing move, so only the constructor was new | **Negative.** From scratch: +55–70 % over the best program (scored_0001 336 vs 214, 0475 295 vs 173, 0178 158 vs 96, 0012 265 vs 166), vs ~+16 % for fleongg's rough starts. Hybrid (keep the rough start's values < 2^cut, rebuild the rest backwards), 8 big puzzles: worse than the rough start itself at every cut (cut 16: +40–70 %; cut 32, ~75 % of the values kept: +0–14 %, e.g. 0012 211 vs 178, 0039 118 vs 115, 0059 138 = 138). Backward splitting only finds hits in the values already built, so it reduces ~log2(|Y|²) bits per instruction; the large layer needs forward-designed partners. Annealing from these starts was not run: exp 23 shows worse starts end worse. |
| 28 | 24 Dec | `experiments/joint_repair.py` + `src/jenum.cpp` (`bin/jenum`: every tree with ≤ 3 new values per target over a pool, cost ≤ min + slack): joint repair as a move between slow-cooling segments (PLAN next step 1). Move: remove k leaf targets and every value used only by them (F), enumerate trees per target over the rest, add each target's original cone as an option, CP-SAT picks the set with the fewest distinct new values, reschedule, referee. `bin/mitm enum` at depth 4 was unusable as a move (9 GB, > 4 min per call) | **Never fires.** fleongg rough starts (4 puzzles × 5 tries × k = 4, 8, 16, 32) and programs cooled 30 s by `gcg` (exp 26 outputs, 8 puzzles × 6 tries × k = 4, 8, 16), with random target groups and again with related groups (largest cone overlap with a random seed target): chosen = F in every case, 0 saved. Not covered: > 3 new values per target (depth 4–6). Reason: a target's exclusive cone is 3–5 values deep (F ≈ 13–23 for k = 4), and from the remaining pool almost no target has a tree with ≤ 3 new values (often 0–30 trees for 4 targets), so the selection always falls back to the original cones. Deeper enumeration is the GPU depth-5 exact repair the public already ran (0 gain), and gcg's own deep joint rebuild already covers 2–3 targets. The full cooling A/B test was not run: the move never changes a cooled state, so it would equal the control. Scheduling is a second problem: `santa/schedule.py` fails on ~80 % of rebuilt best programs at the 48-register wall. |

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

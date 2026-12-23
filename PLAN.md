# Santa 2026 — plan

Task, rules, formats and dates: `docs/COMPETITION.md`. Deadline 28 Jan 2027. No fixed milestones: build, measure, keep what wins. Before building something new, check `docs/ideas_280/README.md` (280 ideas another competitor tested, compared with ours).

## Where the competition stands (21 Dec)

| | total |
|---|---:|
| LB #1 (wata) | **119,366** |
| LB #2 / #3 / #4 | 119,482 / 120,300 / 120,498 |
| best published lengths (liuzewen123, no programs) | 124,053 |
| **our bank** = all public programs + our own improvements (`data/best.csv`, 23 Dec) | **123,898** |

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
Bank: `data/best.csv` = **123,905** (all public programs up to 22 Dec evening, plus our own). Our own wins, all from rough starts with hot (shi=40)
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
| E18 | 22 Dec | Drift at constant length (`tools/build_drift.py ENGINE_DIR gcw`, plan=5): short coolings from the current program, keep every result that is not longer and fits 48 registers, placement warm-started from the current schedule (warm=2), overflow allowed as a soft energy. Same 12 puzzles as E17, 120 s, blocks of 0.4 ms at rhs 0.2 and 2 ms at rhs 1; a third setting (10 ms, rhs 4) stopped after 4 puzzles | **Registers solved, search not.** 0 of 24 runs improve (0 of 4 for the third setting). The warm start cuts placement from ~80 % of the time to a few % on roomy puzzles, and 5,500-73,000 equal programs per run are accepted, also on register-full puzzles (6 s smoke tests with large blocks: 0-8). But the walk is never more than 14-30 helpers from its start, no more than after 6 s: a **closed pocket**. Not one shorter set was seen, even ignoring registers. The same is reported in the 280-ideas notebook (#143) and by the research session's regwalk. Next: E19, regional melting (running) |
| O1 | 22 Dec | Cooling window, 40 s, 24 puzzles, 5 arms, vs shi=40 slo=0.01 | shi=10 slo=0.1: **-1.50 pp (se 0.53)**; 5 / 0.1: -1.17 (0.63); 10 / 0.01: -0.81 (0.62); 40 / 0.1: +0.22 (0.53). The hot end is the waste, cutting only the cold end does nothing |
| O2 | 22 Dec | Confirmation, 160 s, new seed and starts, 17 puzzles (planned 24, stopped early) + two candidates from a 20 s screen of 41 puzzles: rebuild moves mostly below s = 1.5 (screen -0.89, se 0.36), fewer helpers of 20-60 % of the target's bit length (screen -0.60, se 0.34; the engine's programs hold too many of these) | Window 10 / 0.1: **-1.42 pp (se 0.83)**, same size as O1. **The two screen winners did not replicate:** adding them gave -1.28 (0.93) and -0.42 (0.94) vs today, i.e. nothing on top of the window. Dropped |
| O3 | 22 Dec | `experiments/predictability.py`: when does a run show how it will end? 8 puzzles, 36 runs of 60 s, shi=10 slo=0.1 | Correlation with the final length: s = 4.0: -0.04, 2.5: 0.25, 1.0: 0.46, 0.4: 0.64, 0.25: 0.79. Cold runs (fleongg's traces, shi=1) are predictable much earlier: 0.64 at 30 % of the run |
| O4 | 23 Dec | Lower starts, 160 s, 24 puzzles, vs shi=10 slo=0.1 | shi=4 slo=0.1: -1.11 pp (se 0.74); 4 / 0.03: -0.71 (0.67); 2 / 0.1: -0.49 (0.76). A flat optimum around 2-10. **New best: scored_0756 138 -> 137** (shi=2, 160 s, rough start) |
| O5 | 22 Dec | Race (start 8 runs, keep the best 2 at 30 %) replayed on fleongg's cold traces | Quality of best of 8 for the price of 3.8 runs: 2x cheaper than plain best-of-n. **For hot runs it should lose** (order statistics with the O3 correlations; not run): the outcome is only visible after ~80 % of the time |
| O6 | 23 Dec | shi=4 slo=0.1 vs today's 40 / 0.01 at 600 s, 20 puzzles, rough start | **No proven difference.** Sets -1.20 pp (se 0.83), 11 better / 2 equal / 7 worse; programs +0.11 pp (se 0.50), 8 / 6 / 6. The first 6 puzzles alone said +1.27 pp (se 1.08): too few to read. No new best |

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

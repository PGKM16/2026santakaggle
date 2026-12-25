# Santa 2026 — plan

Deadline 28 Jan 2027. No fixed milestones: build, measure, keep what wins.

## Where the competition stands (21 Dec)

| | total |
|---|---:|
| LB #1 (wata) | **119,366** |
| LB #2 / #3 / #4 | 119,482 / 120,300 / 120,498 |
| best published lengths (liuzewen123, no programs) | 124,053 |
| **our bank** (`data/best.csv`, 23 Dec) | **123,855** |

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
1. **Joint repair inside slow cooling:** use `bin/mitm enum` + the CP-SAT minimum-union selection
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

## Counting view (23 Dec) — why every number-theory shortcut came out at 0

The puzzle is a multi-target addition-chain problem with `*` and `/` (Pippenger 1980: n targets of b bits need about
b + nb/log2(nb) additions). It obeys a counting law: a target of b bits needs b bits of instruction choices.

* A chain op on a private value (private ∘ register) chooses among ≤ 4·48 options: ≤ 7.6 bits.
* A fresh op (register ∘ register) chooses among ≤ 2·48²: ≤ 12.2 bits, but each extra fresh branch needs a merge op
  that only chooses the operator (~2 bits).
* So a target built privately costs ≥ b / ~8.5 ops: 47-bit independent targets need ≥ 5.5 ops. Our bank pays 6.6 on
  independent puzzles, incl. scaffold. Only values used by several targets can beat this.

Every shortcut tried so far (near-factorisations t = q·d + r, shared divisors, CRT / residues, lattice / LLL relations,
difference chains between targets, smooth numbers) moves the same bits from one value to another and pays for them in
the same coin. That is why exp 8, 13, 18–20 found real structure but no saving. Exp Q26 adds that solutions are rigid:
large values connect only to their own partners, so recombination and "union + exact selection" cannot work (exp 15, Q26).

**Consequence for the course.** No formula will close the 4.5k gap. What is left is search throughput on whole programs
(the leaders' 124k → 119.5k in 9 days points the same way). In order of expected value:
1. **(Done, Q28 and other branches: tie with longer runs.) Many independent slow-cooling replicas, keep the best.** This needs no new idea, only cores (Kaggle CPU / GPU sessions).
   Measure first how the best-of-k length falls with k at fixed time per replica on ~10 puzzles: if best-of-16 is clearly
   below best-of-4, scale it out.
2. Joint near-miss repair inside the annealer (handoff step 1 above). This is the only untested move that keeps the
   targets attached while it changes the scaffold, which rigidity says is the only kind of move that can work.
3. Not worth more time: recombination / crossover (exp 15, Q26), curriculum (Q27), number-theory value generators (8, 13, 18–20).

## Q30 design (24 Dec): a register-level program annealer ("STOKE" shape), written from the rules

Approved by the user ("Approve new optimizer", relayed by the coordination session, checked in its transcript). Limit: one day
from 24 Dec ~14:40 UTC, own cores only. Code: `src/regsa.cpp` (new, no gcg code).

**State.** The program itself: exactly L instructions `[op, i, j, d]` over the 48 real registers, plus the starts. No value set, no DAG,
no scheduler: the register limit is the representation, never a repair step.

**Cost.** Replay the program; an instruction whose result is invalid (empty register, out of range, inexact division,
non-positive) is *dead*: it leaves its destination unchanged. A backward liveness pass marks the instructions in the cone of
the target hits (first hit of each target). Cost = (#live instructions in those cones) + λ · Σ over missing targets of dist(t).
Dead and unused instructions cost nothing, because they are deleted at output. So L is only a capacity; the effective length moves freely.
dist(t) for a missing target, checked against the register file at the end and at K checkpoints: 1 if t = a ∘ b for two registers
(hash lookups, 48 per register), else 1 + min over registers a of bits(|t − a|) / 12 (a graded "how many ops of residual are left").

**Moves** (position k chosen with a bias to the tail): change one operand register; change the operator; change the destination;
swap two adjacent instructions; *revive* a dead/unused instruction as a random op on live registers; *aim*: pick a missing target t
and a position k where some pair of the register file gives t in one op, write that instruction into a register that is dead after k.
Each move replays only from k to the end (values downstream change), then recomputes liveness: O(L) per move, expected
1e5 moves/s or more on one core (L ≈ 150).

**Infeasible / unfinished states** are normal states, priced by λ·dist. Output: whenever all targets are hit, prune dead and unused
instructions, check with the referee, keep the shortest. Annealing: temperature from hot to cold over the run, λ fixed (tuned once on
one puzzle, not on the test puzzles).

**How it differs.** gcg anneals a *value set* and repairs it with near-miss rebuilds of 1-5 values, then schedules registers;
here the object is the instruction list, values are never chosen directly, a change propagates through everything downstream, and
invalid / unfinished programs are allowed and priced. Not an outer dictionary search (Q29), not a forward constructor (exp 7), no
recombination (Q26, G1-G8), the target set is fixed (Q27, exp 43), no joint repair, and open targets are priced continuously
rather than held open by rule (G18, 44). **Main risk:** rigidity (Q26) predicts that most changes break consumers downstream, so
acceptance may be tiny; that is what the early check measures.

**Early check, fixed before the code runs.** 4 big puzzles outside pensive-bohr's bench and outside Q26-Q29 (two independent, two
mixed/shared), same rough start (fleongg starts.csv) for both engines, 600 s, one thread each, plain gcg (`anneal.cfg`) as reference.
Continue to the bench (pass mark: ≥ 2 pp shorter than gcg at equal CPU, P29) only if regsa ends **within +5 pp of gcg** on average and
is not still flat at the end of the run; otherwise stop and log. **Result: failed (+8.7 pp, flat), see Q30 in the log.**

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
| Q26 | 23 Dec | `experiments/crossover.py`: optimal recombination of diverse local optima (partition crossover, the mechanism behind the best TSP solvers, GPX / EAX). 4 slow-cooling runs per puzzle from fleongg's rough starts (40 s, `bin/gcg`), then CP-SAT picks the fewest values from the union of two parents' value sets (every target built, every chosen value with a recipe inside the set, acyclic) | **Exactly 0 on every pair.** 5 puzzles (0174, 0382, 0148, 0516, 0965), 3–6 pairs each, parent overlap 0.47–0.63; every best-pair child equals its better parent and CP-SAT **proves** it optimal. The union of all runs also gives nothing (CP-SAT timed out at 30 s at or above the best parent). Run stopped after 4 of 8 puzzles of the main batch, the signal was unambiguous. **Local optima are rigid**: a large value has a recipe only with its own partners; a foreign value from another optimum is no more connected than a random number (probability ~ pairs/limit ≈ 2^13/2^50). Programs cannot be mixed, only grown. |
| Q27 | 23 Dec | `experiments/curriculum.py`: homotopy over the target set. Anneal with a random 30 % of the targets, then 55 %, 80 %, 100 %, each stage warm-started from the previous result plus the rough start's cones of the new targets (time 15/20/25/40 % of the budget). Baseline: all targets from the rough start, same total time and seeds (60 s, 3 seeds, 8 puzzles) | **Worse: +2.24 % of length (se 1.04, n 5).** Also the merge step often does not fit into 48 registers (12 of 24 chains lost by the last stage; 0965, 0054, 0098 lost all). Annealing around a few targets builds a scaffold tuned to those targets (exp 22), which then has to be undone. |
| Q28 | 24 Dec | `experiments/replicas.py`: replica scaling at the short end. 10 puzzles, rough starts, arm A 16 runs × 40 s, arm B 4 runs × 160 s (equal compute); best-of-k = exact expected minimum over k-subsets | **Tie, and the same law as on the other branches.** Mean excess over the bank (8 complete puzzles): best-of-1/2/4/8/16 = +6.22 / +5.60 / +5.08 / +4.61 / +4.14 %, i.e. about 0.5 pp per doubling of the number of runs, flattening; 4 × 160 s: +3.95 %. A − B +0.19 pp (se 0.26). 0 puzzles below the bank. 0129 and 0207 lost most results (engine returned invalid or no programs) and are excluded. Agrees with exp 27d/e, 39 (`adoring-maxwell`), B6, T2, k3/k4: at equal compute, more runs and longer runs are the same. |
| Q29 | 24 Dec | Feasibility test for the dictionary engine (docs/CONTRARIAN.md 4.1 on `festive-fermi`: outer annealing over the early dictionary, inner fast completion of all targets). `src/dictfeas.cpp` + `experiments/dict_feasibility.py`. Completer = the Grow constructor of exp 7 / 22 (no reference fallback, a stuck target charged 7). Puzzles outside P29's bench: 0685, 0060 (independent), 0504, 0843 (mixed), 0716, 0361 (shared). Arms per puzzle: ctrl = the bank program's dictionary (values before its first target); c1 / c3 = 1 or 3 leaf values of it replaced by random one-op values of the same bit length; rnd = a random size-matched dictionary. **Pass marks, fixed before the run:** (1) speed: mean completion ≤ 0.8 s on one core (≥ 3,000 outer steps in 600 s on 4 cores); (2) gap: ctrl completion ≤ +5 % over the bank (mean); (3) ranking: on ≥ 5 of 6 puzzles mean(c1) > mean(ctrl) and a single ctrl completion beats a single c1 completion with probability ≥ 0.65, and c3, rnd are on average worse than c1. Any mark missed → stop, no build. | **All three marks fail; stopped, no build.** (1) Speed 1.38 s per completion (0.48–2.08). (2) Gap with the original dictionary **+26.8 %** over the bank (+25 to +47 % on 5 puzzles; 0060 +0.9 % only because its bank is weak there). (3) Ranking: one changed value is invisible, c1 − ctrl +0.1 instructions, P(ctrl beats c1 in one completion) 0.49 = coin flip, 0 of 6 puzzles pass; three changed values are not worse either (c3 − ctrl −1.7). Only a whole random dictionary is clearly worse (+8.4 on average, up to +43). Completion noise (sd 2–13) is larger than any single-value effect. So an outer search over the dictionary with this completer has nothing to follow; it would need a completer about 25 % stronger and still sub-second, which is the whole problem again. Log: `runs/q29.log` (not committed). |
| Q30 | 24 Dec | `src/regsa.cpp` + `experiments/regsa_check.py`: own annealer over the instruction list itself (design in the "Q30 design" section above), written from the rules, no gcg code. Early check fixed before the run: 4 puzzles outside P29's bench (0573, 0764, 0294 mixed, 0586 multiplicative; no independent puzzle outside the bench has a rough start, so none was used), same rough start, 600 s, one thread each, against plain gcg; gate = within +5 pp of gcg and still improving | **Gate failed, stopped; no bench run.** regsa − gcg **+8.7 pp** (+2.8 to +16.9). Worse: regsa saved **0 instructions on every puzzle** in 38–52 M moves (64–86 k moves/s); gcg saved 5–15 on each. Settings (on 0174 only, before the check): λ ≤ 2 or a hot start collapses the program (all targets lost, never recovered); λ ≥ 2.5 with T ≤ 0.3 freezes it at the start length. **Why** (diagnostic, 0174, fixed T, 120 s, `DIAG=1`): moves on live instructions are accepted 21–25 % of the time, but at T ≤ 0.1 **0 of about 7–8 M** of them improve the cost; the accepted ones are value-preserving reshuffles (an operand pointing at a register with the same value, swaps of independent instructions). At T = 0.3, 28 improving moves out of 4.8 M were recoveries after accepted worsening, and the best never fell below the start. So at instruction level a single change never shortens a program: shortening needs a coordinated change of several instructions, which is the rigidity of Q26 at a finer grain. Possible follow-up, not run (stop rule): "change-and-compensate" (change one shared value, then re-solve each consumer to keep *its* value), proposed by the coordination session; its closest closed relative is joint repair (0 gain). |
| Q31 | 24 Dec | Production pass for the coordination session (the user left the coordination to it until ~19:30 UTC; checked in its transcript): long mixed puzzles of bank 180+ that never had a hot run, `data/long_mixed.json` from `beautiful-tesla`, **even positions** (12 puzzles: 0262 0369 0088 0198 0111 0815 0328 0870 0254 0374 0428 0476; `brave-euler` has the odd ones). Seed 28, 2000 s each, 4 processes of one thread, q8 (`experiments/popscreen.py jobs runs/kjobs/mine.json 12`, `shr=0.03`), engine `bin/gcpop` from `tools/build_drift.py` (fleongg's gcg, Apache 2.0), hot start from the bank (123,736, merged with `beautiful-tesla`). 6.7 core-h. | **0 wins of 12.** Every run ended at or above the bank: 2 ties (0369, 0870), 10 worse by 1–6 (total +27 instructions, mean +1.2 %). Bank unchanged at 123,736. Seed 28 does not beat hot starts on these puzzles in 2000 s. |
| Q32 | 25 Dec | Cooler start on long mixed puzzles, for the coordination session (user approved "Approve both machines" in its transcript, 25 Dec 08:09 UTC, runs until 26 Dec 08:55 UTC). 0580 0640 0493 0826, seed 92, **shi=10** (else q8, shr), 6000 s, 4 processes, hot start from `nifty-feynman`'s bank (123,603; start lengths 203/184/208/184 checked). Control seed 52 at shi=20: final sets over the bank 0580 +8, 0640 +3, 0493 +8, 0826 +4, 0 wins. Reading fixed beforehand, pooled with `dreamy-heisenberg`'s four (seed 93): 4+ instructions in 8 runs = cooler start goes through the whole 180-219 list; 0-1 = only the top group. 6.7 core-h. | **0 wins.** Final sets over the bank: 0580 204 (+1), 0640 186 (+2), 0493 210 (+2), 0826 184 (tie): +5 in total against +23 for the shi=20 control (seed 52), so the cooler start ends much closer, but did not pass the bank here. Pool with `dreamy-heisenberg`'s four for the fixed rule. Bank unchanged at 123,603. 6.7 core-h. |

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

## Closing note, quirky-shannon (25 Dec)

This session is being retired.

**Closed, all negative:**
- Q26 crossover of value sets: 0 gain, CP-SAT proved each pair optimal.
- Q27 curriculum: +2.2 % worse.
- Q28 replicas: more short runs vs fewer long ones tie.
- Q29 dictionary engine: every pass mark failed.
- Q30 instruction-level annealing: +8.7 pp vs gcg, 0 instructions saved.
- Q31 seed 28 on 12 low-ratio long puzzles: 0 wins.
- Q32 shi=10 on 0580 0640 0493 0826: 0 wins, but +5 vs +23 for the control.

**Open:**
- Change-and-compensate moves for regsa: not built, and the coordination session advises against them.
- The Q32 decision rule, pooled with `dreamy-heisenberg`'s seed 93.
- The counting view (section above) bounds what number-theory shortcuts can give.

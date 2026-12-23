# Can we get below 115k? Theory, other fields, and planted-solution tests

22 Dec 2026 (evening). Follows `docs/BOUNDS.md`. Bank 124,129; leader 119,366.

## Short answer

**Probably not with the puzzles as they are, and no route I can see would get there by end of January.** 115k needs about
9,100 instructions saved. Today's measurements say where they could come from:

| source | instructions in bank | estimated room | evidence |
|---|---:|---:|---|
| structured (426 big + 47 small) | 44,322 | **~0-650** | from-scratch engine reaches bank + 1 in 150 s on 4 of 4; engine always finds planted random programs (9 of 9) |
| independent (215 big) | 42,549 | ~2,600 (central) | ratio to threshold uniform, 1.19 (sd 0.02) |
| mixed (209 big) | 33,870 | ~3,000 (central) | as independent, less certain |
| small and tiny (150) | 4,541 | ~50 | 16 proven optimal, small ones converge |
| **total** | 124,129 | **~6,200 -> ~118k** | |

To reach 115k, independent and mixed would need about 6,000 more (17 % of their length instead of 8 %), at ~1.03 times the
first-moment threshold. Below I give two new reasons why that threshold is optimistic for real targets, not pessimistic.
The only result that points the other way is one planted puzzle (section 3). There the engine missed a known 145 by 13-26
instructions, but 9 of 10 other plants were found or beaten, so this is not a general search gap.

## 1. What changed since `BOUNDS.md`

1. **Short programs make clustered targets; real targets are spread out.** Programs sampled at threshold length have 11-40
   pairs of targets closer than D/n^2; real puzzles have ~1, as uniform targets do. The expected count of solutions is driven by
   such clustered target sets. Counting only spread-out targets raises the threshold by 2.5-5 instructions per big puzzle
   (`bounds/spread_gap.py`).
2. **Even spread-out plants are easier than real puzzles.** In planted programs, targets are mostly B +- B of two large helper
   values (~105 helpers at >= 1e8 for 1e11 targets). That gives the target set additive relations. Our bank programs have ~60-70
   large helpers and build most targets as B - s, a private large partner minus a small dictionary value. On planted
   puzzles at length 155 the engine found 149-152 in 4 minutes; on real puzzles of the same size it found 172-176 (bank 160-162).
   So real targets lack the additive structure that most short programs produce, and their true optimum is above the
   first-moment threshold by more than the small-instance calibration shows.
3. **Structured puzzles are converged.** From a rough start the engine reaches bank + 1 in 150 s on 4 of 4 real structured
   puzzles, and on 9 planted puzzles built like structured ones (random programs, targets anywhere in [1e6, limit]) it always
   reaches the plant or beats it (by 0-18). Even if the hidden generator is a short program, the engine finds programs that short.
   The "hidden mechanism" route has nothing left to give.

## 2. Ideas from other fields, and how they apply here

| field | idea | here | verdict |
|---|---|---|---|
| addition chains (Yao 1976, Pippenger 1980) | computing many numbers together costs (counting bound) x (1 + o(1)); reached by sharing sub-pieces ("windowing") | our counting theorem is the analogue; the constructive side is asymptotic and gives nothing at n = 30, 50 bits | explains the bound, no algorithm |
| multiple constant multiplication (Hcub, Voronenko & Pueschel 2007; exact ILP) | grow an adder graph greedily with a distance estimate; ILP for small cases | exp 21: early (dictionary) choices are invisible to step-by-step scores; ILP only for tiny programs | no |
| random constraint problems, statistical physics (clustering, overlap gap property: Gamarnik 2021) | between existence and algorithmic thresholds, near-optimal solutions form far-apart clusters; local and "stable" algorithms stall above the optimum | signature present: independent runs share 2-11 % of values (exp 28), many near-equal solutions with low overlap (exp 25); more time gives log gains | explains why compute alone stalls; real puzzles sit around 1.12-1.19 x threshold for good local search |
| planted / quiet instances (Krzakala & Zdeborova) | plant a known solution to measure an algorithm's gap | built here (`bounds/planted.py`); plants are only "quiet" if they look like real puzzles, and ours mostly do not (point 2) | best tool for tuning engines on unlimited fresh instances; see 4 |
| population annealing / parallel tempering (Machta; Wang, Machta & Katzgraber 2015) | many replicas, resampling or exchange; about as good as PT and much better than plain annealing for spin-glass ground states; scales to many cores | gcg already has PT (`plan=3`) and successive halving (`plan=1`) | **tested 22-23 Dec, no gain**: a tie with one hot run from rough starts (B1), 0 of 36 known improvements from the bank (B2) |
| subset-sum representation technique (Howgrave-Graham & Joux; Becker, Coron & Joux) | meet in the middle on several decompositions at once, filtered modulo a number | our MITM tests (exp 1, 12, 16, E3) are the single-decomposition version and gave 0 | only worth it as part of a new constructor |

## 3. The planted test in detail (`bounds/planted.py`, `bounds/control.py`, results in `bounds/results/planted.jsonl`)

Same pipeline everywhere: rough start (targets enter 8 at a time, annealed in between), then fleongg's engine, hot start
(shi = 12), one seed.

| instances | engine time | result vs known length |
|---|---:|---|
| structured-like plants, Lp = 85 / 100 / 115 (8 instances) | 150 s | 84, 85, 84 / 95, 94, 97 / 97, 112: always <= plant |
| real structured, 30 targets (0041, 0077, 0171, 0329) | 150 s | bank + 1 on all four |
| spread plants, 1e11, Lp = 140 (3) | 240 s | 116, 118, 108 |
| spread plants, 1e11, Lp = 145 (3) | 240 s | **171 and 158** (same plant, two runs), 125, 150 |
| spread plants, 1e11, Lp = 150 (2) | 240 s | 150, 141 |
| spread plants, 1e11, Lp = 155 (2) | 240 s | 152, 149 |
| real independent, 1e11, 30 targets (0096, 0389, 0544, 0013) | 240 s | 172, 173, 176, 172 (bank 160, 162, 160, 162) |

Reading: planted puzzles are mostly *easier* than real ones, often far below the plant (108 for a plant of 140). The reason
is that 85-90 % of the instructions in sampled programs are + and -: their ~150 values are small integer combinations of the
~10-25 products in them, so their targets lie on a low-dimensional lattice the engine exploits. Real targets have no such
relations (LLL found none, exp 8). Most short programs therefore make "lattice" target sets, and the first-moment threshold
counts them. For real targets the optimum sits further above that threshold than the small-instance calibration says,
which makes 115k less likely, not more. Only one plant in ten (145_000) behaved like a real puzzle, and there the engine
missed by 9-18 %; one instance is not enough to claim a general search gap. Making plants that really look like real
puzzles is unsolved, and would be the way to measure the search gap properly.

## 4. What I would do

1. **Aim at ~118k, not 115k.** Put CPU into the 424 independent and mixed puzzles, ordered by relative `headroom` in
   `data/bounds.csv`. Checked afterwards (B3): headroom predicts where the 22 Dec public wins happened, also within one
   instructions-per-target class (class 5: 12 % of the low-headroom half improved, 34 % of the high half).
2. ~~Test parallel tempering / population annealing in gcg~~ done (B1, B2 in `PLAN.md`): no gain from rough starts or from the
   bank. Like every restart-style search since E17, it leaves the good region and does not come back. The wins now come from
   targeted moves near the best program (equal-length drift, cone rebuilds: E20-E26), at about 1 instruction per 5 core hours.
3. **Tune engines on synthetic puzzles, not only on real ones.** Uniform random targets from the right decades
   behave like real independent puzzles. There are unlimited such puzzles, so there is no overfitting, and their scores
   can be read against the threshold.
4. **Stop spending on structured puzzles.**
5. The open question that could still change this: is the gap on real independent puzzles in the search or in the puzzles?
   Our plants cannot answer it, because they are easier than real puzzles. A plant that looks real would need a mostly multiplicative program
   whose targets carry no lattice relation; if the engine misses such plants by > 10 %, a new algorithm could still pay.

   **Test B5 (23 Dec, `bounds/hidden_share.py`, results in `bounds/results/hidden_share.jsonl`).** Realistic plants built from real
   puzzles: for 8 real independent puzzles (28-32 targets), variant P adds 8 targets that are intermediate values of the bank program
   (so they cost 0 extra instructions: the optimum of P is at most the bank length), variant C adds 8 uniform random targets with the
   same spacing. Each variant: rough start (bank-free Horner chains) + 600 s engine, seed 1. The share (P-R)/(C-R) is 0 if the engine
   gets the hidden targets for free and 1 if it pays for them like random ones.

   | puzzle | bank | R | P | C | share (set) |
   |---|---|---|---|---|---|
   | 0042 | 154 | 159 | 185 | 198 | 0.67 |
   | 0139 | 163 | 184 | 191 | 216 | 0.22 |
   | 0322 | 161 | 173 | 191 | 211 | 0.47 |
   | 0633 | 152 | 169 | 174 | 197 | 0.18 |
   | 0724 | 151 | 156 | 183 | 197 | 0.66 |
   | 0836 | 171 | 181 | 194 | 214 | 0.39 |
   | 0875 | 151 | 158 | 183 | 197 | 0.64 |
   | 0968 | 148 | 159 | 177 | 197 | 0.47 |

   (lengths are the engine's best before register placement; 0139 R and 0836 C did not place into 48 registers.)

   **Mean share 0.46 (se 0.06).** The engine pays about half the price of a random target for a target the bank program already
   computes. On P it ends 23-31 above the known upper bound of the optimum (about +15 %), while on the real puzzles R it ends +7 (+4.5 %).
   So a short run from a rough start does not find hidden shared structure that a long-optimised program contains. This says the
   search, not only the puzzle, explains part of a short run's gap. It does not show that the **bank** is far from optimal: the bank
   programs had orders of magnitude more compute, and B2/B4 show that from the bank the engine finds almost nothing more. The test that
   would settle the question for the bank is the same plant built on top of a bank program and run with bank-scale compute, which we cannot afford.


6. **Population cooling (B6, 23 Dec).** On 8 puzzles exp 39 did not use, with the same rough start and time, population cooling and the best of four
   plain hot coolings tie (+0.41 pp, se 0.45). The wins of exps 39-40 come from spending about 40 core minutes of hot cooling per
   puzzle on puzzles with a bank up to 140, not from the population mechanism.

## Sources

- Yao, On the evaluation of powers (1976) and Pippenger, On the evaluation of powers and monomials, SIAM J. Comput. 9 (1980): https://core.ac.uk/download/70974097.pdf
- Voronenko & Pueschel, Multiplierless multiple constant multiplication, ACM TALG (2007): https://spiral.ece.cmu.edu/mcm/gen.html ; ILP: https://arxiv.org/abs/2210.02742
- Gamarnik, The overlap gap property (PNAS 2021): https://arxiv.org/abs/2109.14409 ; Gamarnik, Moore & Zdeborova (2022): https://arxiv.org/abs/2210.08312
- Wang, Machta & Katzgraber, population annealing vs simulated annealing vs parallel tempering (2015): https://arxiv.org/abs/1412.2104 ; theory: https://arxiv.org/abs/1508.05647

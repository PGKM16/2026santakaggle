# The "280 ideas" notebook, compared with our own experiments

**Read this before you build something new**: someone may have measured it already.

* `santa-2026-280-ideas-one-by-one.ipynb` — unchanged copy of the public Kaggle notebook (discussion 771227), given to us by the team owner on 22 Dec.
  Author and licence are not stated in the file: internal reference only, do not republish.
* `INDEX.md` — all 280 ideas, one line each, by family. Start here.
* `python -m tools.idea 195b 212` prints ideas in full; `python -m tools.idea -s "register"` searches all of them.

**How far to trust it.** One competitor's own log. Their audit (#201) found that only ~18 of ~130 rejections came from a sound test, so read "did not work" as
"did not work the way it was run". "Worked" mostly means better than their own earlier programs, not than the best known ones. Their measurements of real
improvements (#195b, #212, #198, #199) are the most useful part. Our numbers: `PLAN.md`, experiment log (plain numbers and E-numbers).

## 1. What a real improvement looks like

| question | they found | we found | together |
|---|---|---|---|
| How many helpers change? | smallest change proven for 169 pairs: median 27 (14 out, 13 in); full difference 59 (#195b) | full difference: median 37 helpers replaced in the 146 newest wins (E16); 72 % of values over a month (exp 5) | full differences overstate it about 2x; the needed block is ~13 new helpers |
| One piece or many? | one connected block in 146 of 169 (#212, #228) | about 11 groups in the full difference (E16) | the many groups are mostly churn; the needed part is one block |
| How deep? | 98 % of new helpers within 3 instructions of old ones (#198) | – | depth is not the problem, choosing them together is |
| How many targets are touched? | changed values sit upstream of 27 of ~30 targets (#177) | 61 % of instructions feed >= 2 targets (`PLAN.md`) | think in shared helpers, not in groups of 3-6 targets |
| How high is the hump in between? | swap steps: median 3 (58 of 169 solved, #199); four of five within 3 (#221); add/remove steps: 4 | research session, add/strip steps on the full difference: median 8, an upper bound (`src/barrier.cpp`, its branch) | a detour of ~3-8 extra instructions; no impassable wall |

## 2. Where both sides agree: do not repeat

| approach | they | we |
|---|---|---|
| Swap one value, or replace two by one, in a best program | 0 of 1,000 programs (#171, sound; #R6) | 0 saved, bank is swap-optimal (E1) |
| Add a pair of linked helpers | 54 of 54 planted pairs made it longer (#232) | from the bank 0 saved; helps only from scratch on small puzzles (E2) |
| Rebuild a few targets or values jointly | 0 of 24 known gains (#175) | no gain in slow cooling (26a); joint decoding ties, never beats (16) |
| Better private routes to single targets | explains almost none of the gap (#58, sound) | never (1, 3) |
| Recombine existing programs with an exact solver | nothing on polished programs (#108, #119, #231) | nothing: union proven optimal on 0992 (15), crossover by cooling worse than one parent (28) |
| Number theory on the targets | real patterns, no use (#213, #60, #100) | real patterns, cost more than they save (18, 20) |
| Walk at constant length | stays near the start (#143, #223) | 5,500-73,000 equal programs per run, never more than ~30 helpers away, 0 of 12 known gains (E18) |
| A score that says which helper to add next | right helper ranks ~4,300 of 5,300 (#R21); many learned rankers | early choices invisible to step scores (21); no state feature predicts improvability (E5) |

## 3. Where we differ or go further

| topic | they | we |
|---|---|---|
| Room left | counting floor ~52-67 % of today's length, loose (#27) | with instruction order divided out (E14): independent 21 % below the bank, mixed 9 %, multiplicative 2.6 %, shared none |
| Slow cooling with spares (fleongg's engine) | not tested | best public engine; from rough starts 1-3 % above the bank (E9, 27d), but 0 of 36 on known improvements from the bank program (E17) |
| 48 registers | fit check after the search; 6 % of heated states fit (#143); 64-register search costs more than it saves (#182); a register price inside the walk stayed untested on polished programs (#57, #182) | 132 of 162 new wins sit in register-full puzzles (29). Tiny steps with a warm-started schedule stay within 48 registers all the time (E18), so registers no longer block the walk |
| Rebuilding a whole block | exact solver works with 2 spare values, 0 of 8 with 4-5 (#196); beam rebuild 0 of 24 (#181) | **melting one block with slow cooling, rest frozen: running (E19).** We found no idea in the notebook that does this |

## 4. Useful parts we can borrow

* **Smallest-change benchmark** (#195b): CP-SAT on all values of the old and new program, fewest changes that still save one. Gives the exact block a method must find.
* **Reach check first** (#177, #255): before any new move gets machine time, test whether it can express the known improvements. That rule kills most ideas in minutes.
* **Hits per CPU hour** as the yardstick: their walker 2.5-3.8 on 24 one-instruction cases (#202), public wins on polished programs ~0.035 (#162).
* **Join search** (#210, #214, #216): two short chains plus one joining instruction; found a shorter window blind on an older program. Too narrow for most real
  gains (10-23 of 118 fit, #228, #255).
* **Macro steps** (#135b, #136): commit one helper and several targets together when building from scratch; 3 instructions better than their wide beam. Only for new starting programs.

# Santa 2026 – The Elf Calculator: competition reference

Read this instead of the Kaggle pages. Condensed from the official Overview, Data and Rules pages as read on
22 Dec 2026 (https://www.kaggle.com/competitions/santa-2026). Sections marked *ours* are our own notes.

## Task

Write the shortest possible arithmetic programs for 1,000 independent puzzles. Each puzzle gives a few small starting
numbers and a list of target numbers; every target must appear in a register at least once.

**Score = total number of instructions over all 1,000 programs. Lower is better.** No public/private leaderboard split.
There is no partial credit: one invalid program rejects the whole submission.

## Calculator rules

* 48 registers, 0–47. The starting values fill registers 0, 1, 2, … in listed order; the rest are undefined.
* Instruction `[op, i, j, d]`: `R[d] = R[i] op R[j]`, `op` one of `+ - * /`. Both sources are read before the write, so
  `d` may equal `i` or `j`, and `i` may equal `j` (`["/",0,0,4]` makes 1). Starting registers may be overwritten.
* Every result, also intermediate ones, must be an integer from 1 to the puzzle's `value_limit`:
  subtraction needs first > second, division must be exact. Reading an undefined register is illegal.
* A target counts once its value has been in any register, including at the start, even if overwritten later.
* Every instruction costs 1, including useless ones.

| limit | value |
|---|---|
| instructions per program | 4,096 |
| bytes per program cell | 131,072 |
| `value_limit` | at most 10^18, set per puzzle |

## Worked example (official toy puzzle, not scored)

Start `[3]`, targets `[1, 2, 5, 8]`, value_limit 9:

| # | instruction | result | covered |
|---|---|---|---|
| 1 | `["/", 0, 0, 1]` | 3 / 3 = 1 | 1 |
| 2 | `["-", 0, 1, 2]` | 3 − 1 = 2 | 1, 2 |
| 3 | `["+", 0, 2, 3]` | 3 + 2 = 5 | 1, 2, 5 |
| 4 | `["+", 0, 3, 4]` | 3 + 5 = 8 | all |

## Files

`puzzles.csv` (1,000 scored, `scored_0001`–`scored_1000`), columns `id, starting_values, targets, value_limit, registers`;
lists are JSON arrays, targets are in increasing order, `registers` is always 48.

`practice_puzzles.csv` (200 unscored, `practice_0001`–`practice_0200`) has the same columns plus `family` (independent,
shared, multiplicative, mixed, tiny), `design_tier` (hard, medium, easy) and `lower_bound` = number of targets that are not
already starting values (a loose bound). Same generator families, different proportions, more tiny ones.

`sample_submission.csv`: a valid baseline (at most 2,873 instructions per puzzle).

The files are not in this branch (see `data/README.md`). In our cloud sessions the Kaggle list, notebook and leaderboard
API calls returned 429, while competition data and single dataset downloads worked (*ours*).

## Example puzzles

| id | family | start | targets | value_limit |
|---|---|---|---|---:|
| practice_0098 | tiny | 4, 5, 7 | 2 | 7 |
| practice_0038 | independent | 21, 229, 287, 322 | 147246, 384456, 498994, 509305, 516935, 857303, 874926, 952513 | 1,300,656 |
| practice_0159 | shared | 5, 9, 11, 13, 14 | 562697, 590825, 590998, 591049, 620846, 7683000, 28563436 | 73,981,522 |
| practice_0170 | multiplicative | 5, 14 | 291, 321, 416, 663, 839, 1110, 1395, 1439, 2548, 19390, 25381 | 97,000 |
| practice_0146 | mixed | 2, 3, 8, 14, 16 | 47459, 449767, 573558, 598688, 636179, 971257, 3812386, 122493650 | 471,813,484 |

Two scored ones with our current program: `scored_0365`, start `[11]`, targets `[4, 7]`, limit 12, 4 instructions
`[["/",0,0,1],["+",1,1,2],["+",2,2,3],["-",0,3,4]]`. `scored_0001` is a typical big puzzle: start `[631, 889, 1205, 1563]`,
32 targets from 100855253734114 to 956254897051440, limit 1445817928925762.

*Ours:* scored puzzles have 1–8 starting values. 850 of the 1,000 are "big" (28–32 targets around 1e14–1e17) and hold about
96 % of all instructions, so the score is decided there. The scored file does not state the family.

## Submission

UTF-8 CSV with exactly the columns `id,program`, all 1,000 ids once, any order. `program` is a JSON array; use a CSV writer
for the quotes:

```
id,program
example_0001,"[[""/"",0,0,1],[""-"",0,1,2],[""+"",0,2,3],[""+"",0,3,4]]"
```

At most **100 submissions per day**, 2 final submissions. *Ours:* `data/best.csv` has this format; the exact referee is
`santa/core.py` (`replay`, `is_valid`). Agents never submit to Kaggle without the user's explicit OK.

## Dates (11:59 PM UTC) and prizes

| date | event |
|---|---|
| 18 Nov 2026 | start |
| **21 Jan 2027** | last day to accept the rules / enter, and to merge teams |
| **28 Jan 2027** | final submission |

Prizes: $12,000 / $10,000 / $10,000 / $8,000 for places 1–4. **Rudolph Prize, $10,000:** the team that holds first place
longest between 18 Nov and 28 Jan. Winners must publish a detailed write-up within 14 days after the end.

## Rules that affect how we work

* One Kaggle account per person; teams of at most 5.
* **No private sharing of code or data outside the team.** Sharing is fine when public to all participants on Kaggle.
* **Competition data may not be given to anyone not taking part.** Keep this repository private.
* External data and tools are allowed if publicly available at no cost, or reasonably accessible to everyone.
* Winning code and submission must be released under CC BY 4.0 or Apache 2.0 and be reproducible. So record the author and
  licence of any public code or program we reuse.

This is a summary, not the legal text. Check the Rules page before anything that depends on exact wording.

## Computing power we have (from the team owner, 22 Dec)

| resource | amount | good for |
|---|---|---|
| Kaggle notebooks with T4 GPU | about 30 hours a week | massively parallel exact lookups (e.g. exhaustive depth 4, all-target tests) |
| Kaggle notebooks, CPU only | no weekly limit | sweeps with a finished search program |
| each cloud session | 4 cores, about 96 core hours a day, shared by whatever runs in it | building and testing |

Session length, cores per notebook and how many run at once are Kaggle settings: check them on Kaggle before planning a sweep.
Owner's view: in a search space this large only a much more efficient algorithm explains the leaders' lead, so algorithm first, machines second.

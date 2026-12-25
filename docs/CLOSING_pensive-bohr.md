# Closing note: session pensive-bohr (branch claude/pensive-bohr-9tnqdc), 25 Dec

Bank at close: 123,579 (1000/1000 valid, merged from all claude/* branches at 10:05 UTC). Nothing was submitted to Kaggle.
Logs, driver scripts and the raw bench records are in `logs/pensive-bohr/`.

## The bench (P29) and how to call it

- `data/bench.csv`: 24 fixed puzzles (7 independent, 13 mixed, 4 structured), ids like `scored_0576`.
- `data/bench_starts.csv`: one fixed start program per puzzle.
- `experiments/gc_arms.py`: paired runs. Same start, seed and seconds for every arm.
  Each arm can be a gcg setting string, its own binary (`name=bin=path k=v ...`), or a foreign engine (`name=cmd=path ...`, interface in the docstring).
  It resumes from `runs/gc_runs.jsonl`, and any program shorter than the bank is merged.
- `experiments/bench_report.py NAME [BASE] [--exclude ids]`: paired difference in % of ref, set size and program length, with se.
  It reads only bench puzzles.

Baseline call (72 runs of 600 s, about 5 h on 4 cores):

    python experiments/gc_arms.py data/raw/fleongg bench600 600 "base=" --bench data/bench.csv --startfile data/bench_starts.csv --starts 1 --seeds 1,2,3 --base "deep=1 h=1 M=200 shi=10 slo=0.1 shr=0.03"
    python experiments/bench_report.py bench600

Baseline records: `data/bench600_base.jsonl`.
Noise: within-puzzle SD 1.9 pp on set size and 1.7 pp on length, so the minimum detectable effect is about 0.9 pp with 3 seeds.
The puzzles 0381, 0207, 0129 and 0982 never placed a 48-register program.

## Bank-run driver

`python3 experiments/popscreen.py jobs QUEUE.json N` runs N jobs (4 workers, gcpop q8) from the bank program.
Queue entries look like `{id, secs, local, seed, cfg}`; `cfg` overrides n, kf, seg, shi or slo, for example `{"n":16,"shi":10}`.
Wins go into data/best.csv; records go to runs/popjobs.jsonl.
The drivers `logs/pensive-bohr/seed*.sh` merge all branches first. `seed94.sh` does not, for a paired comparison.

## Closed

- Optimizer A on the bench: 7 pp behind gcg.
- M7 hidden bases (gifted-mayer). Step (a) pooled: −0.6 pp. Step (b) here: −0.32 pp set, −0.05 pp length. It missed the rule fixed beforehand and is dropped.
- Population size n=16 k=4 for 6000 s runs.
  - P36: 2.25 shorter than n=8.
  - P37 (with shi=10): 1.0 longer.
  - Within the 2-instruction margin fixed beforehand, so n=8 stays.
- Puzzles resting after long runs without wins:
  - 0788, 0944, 0403, 0208 (two seeds);
  - 0819, 0725, 0342, 0751;
  - the P31 mixed set (180–219);
  - the P33 structured set.

## Open

- Long runs (6000 s) on the 8 long mixed puzzles at ratio 1.10 and above still win.
  - P36 and P37 gave 3 instructions in 8 runs.
  - The cooler start shi=10 looks better there (beautiful-tesla, seed 69). It is worth a paired test against shi=20.
- Optimizer B was never run on the bench; the bench is ready for it.

"""Write a gcg job file. python3 tools/gc_jobs.py OUT SECS SEED {starts|bank} id [id...]"""
import csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import read_submission
import json
csv.field_size_limit(1 << 30)
ST = "data/raw/santa-2026-slow-cooling-engine-and-programs/starts.csv"

def starts():
    d = {}
    for r in csv.DictReader(open(ST)):
        d.setdefault(r["id"], []).append(json.loads(r["program"]))
    return d

def write(path, jobs):
    """jobs: (id, secs, seed, program)"""
    with open(path, "w") as f:
        for i, s, seed, pr in jobs:
            f.write(f"J {i} {s} {seed} {len(pr)}\n" + "".join(f"{o} {a} {b} {d}\n" for o, a, b, d in pr))

if __name__ == "__main__":
    out, secs, seed, kind, *ids = sys.argv[1:]
    src = starts() if kind == "starts" else {k: [v] for k, v in read_submission("data/best.csv").items()}
    write(out, [(i, secs, int(seed), src[i][int(seed) % len(src[i])]) for i in ids if i in src])

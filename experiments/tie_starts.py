"""Programs as long as the bank but built differently, from the end programs all sessions stored: starts for hot runs in another basin.
  python3 experiments/tie_starts.py DIR [SLACK=0]   DIR = files with end programs (jsonl / csv); writes runs/tie_starts.json: [{id, len, bank, share, ratio, family, prog}], least shared helpers first."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from popscreen import progs
from santa.core import apply_op, load_puzzles, read_submission, replay
csv.field_size_limit(10**9)
def helpers(p, prog):
    r = list(p.starts) + [None] * p.registers; v = set()
    for o, i, j, d in prog: r[d] = apply_op(o, r[i], r[j]); v.add(r[d])
    return v - set(p.targets) - set(p.starts)
def main(d, slack=0):
    P = load_puzzles("data/puzzles.csv"); B = read_submission("data/best.csv"); C = {}
    def add(k, q):
        try: replay(P[k], q)
        except (ValueError, TypeError): return
        C.setdefault(k, {})[json.dumps(q)] = q
    for f in [*sorted((Path(d) / "hist").glob("*.csv"))]:  # older or public submission files
        try: q = read_submission(f)
        except Exception as e: print("skipped", f.name, e); continue
        for k, p in q.items():
            if k in B and len(p) <= len(B[k]) + slack: add(k, p)
    for f in [*[x for x in Path(d).iterdir() if x.is_file()], Path("runs/popjobs.jsonl")]:
        if f.suffix == ".csv":
            for x in csv.DictReader(open(f)): add(x["id"], json.loads(x["program"] or "[]"))
        else:
            for l in open(f):
                x = json.loads(l)
                for q in ([x["p"]] if x.get("p") else progs(x["out"]) if x.get("out") else [x["prog"]] if isinstance(x.get("prog"), list) else []): add(x.get("k") or x["id"], q)
    R = {x["id"]: x for x in csv.DictReader(open("data/bounds.csv"))}; O = []
    for k, qs in C.items():
        hb = helpers(P[k], B[k])
        for q in qs.values():
            if len(q) < len(B[k]): print("SHORTER THAN THE BANK", k, len(q), len(B[k]))
            if len(q) <= len(B[k]) + slack:
                h = helpers(P[k], q); O.append(dict(id=k, len=len(q), bank=len(B[k]), share=round(len(h & hb) / max(1, len(hb)), 3), ratio=round(len(B[k]) / float(R[k]["random_thr"]), 3), family=R[k]["family"], prog=q))
    O.sort(key=lambda x: x["share"]); json.dump(O, open("runs/tie_starts.json", "w")); print(sum(map(len, C.values())), "valid end programs on", len(C), "puzzles;", len(O), "kept")
    return O
if __name__ == "__main__":
    seen = set()
    for x in main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0):
        if x["id"] not in seen and x["share"] < .7: seen.add(x["id"]); print(x["id"][-4:], x["len"], x["bank"], x["share"], x["ratio"], x["family"])

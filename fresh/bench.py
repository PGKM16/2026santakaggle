"""bench.py bench.csv secs seed tag [ENV=VAL ...] : run fo from the bench starts (runs/bstart/ID.dag), 4 at once,
validate every program with the referee, append rows to runs/fresh_bench.csv"""
import sys, os, csv, subprocess, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from santa.core import load_puzzles, replay
bench, secs, seed, tag = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
extra = dict(kv.split("=", 1) for kv in sys.argv[5:])
P = load_puzzles(f"{ROOT}/data/puzzles.csv")
rows = list(csv.DictReader(open(bench)))
os.makedirs(f"{ROOT}/runs/fb", exist_ok=True)
def one(r):
    pid = r["id"]; out = f"{ROOT}/runs/fb/{tag}_{pid}_{seed}.txt"; log = out + ".log"
    env = dict(os.environ, DAG=f"{ROOT}/runs/bstart/{pid}.dag", **extra)
    t = time.time()
    with open(log, "w") as lf:
        subprocess.run([f"{ROOT}/fresh/fo", f"{ROOT}/runs/in/{pid}.txt", out, secs, seed], env=env, stdout=subprocess.DEVNULL, stderr=lf)
    try:
        prog = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in open(out) if l.strip()]
        n = replay(P[pid], prog)
    except Exception as e:
        n = -1
    return pid, r["family"], int(r["ref"]), n, round(time.time() - t)
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, rows))
new = not os.path.exists(f"{ROOT}/runs/fresh_bench.csv")
with open(f"{ROOT}/runs/fresh_bench.csv", "a", newline="") as f:
    w = csv.writer(f)
    if new: w.writerow(["tag", "seed", "secs", "id", "family", "ref", "len", "wall"])
    for pid, fam, ref, n, wall in res: w.writerow([tag, seed, secs, pid, fam, ref, n, wall])
ok = [(n - ref) / ref for _, _, ref, n, _ in res if n > 0]
print(f"{tag} seed {seed}: {len(ok)}/{len(res)} valid, mean +{100*sum(ok)/len(ok):.2f}% over ref")

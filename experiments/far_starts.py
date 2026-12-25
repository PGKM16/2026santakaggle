"""Stored programs at most SLACK longer than the bank that share few helpers with it: starts for hot runs in another basin.
Reads every version of data/best.csv in git, data/raw/*.csv and end programs in DIR (jsonl / csv, copied from the branches; idea and loader: tie_starts.py of beautiful-tesla).
  python3 experiments/far_starts.py DIR [SLACK=3] -> runs/far_starts.json, least shared first"""
import csv, io, json, subprocess, sys, collections
from pathlib import Path
sys.path.insert(0, '.')
from santa.core import apply_op, load_puzzles, read_submission, replay
csv.field_size_limit(10 ** 9)
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); C = collections.defaultdict(set)
def add(k, q):
    if k in B and q and len(q) <= len(B[k]) + SL: C[k].add(json.dumps([list(o) for o in q]))
def helpers(p, prog):
    r = list(p.starts) + [None] * p.registers; v = set()
    for o, i, j, d in prog: r[d] = apply_op(o, r[i], r[j]); v.add(r[d])
    return v - set(p.targets) - set(p.starts)
if __name__ == '__main__':
    D = Path(sys.argv[1]); SL = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    blobs = {l.split()[3] for l in subprocess.run('git log --all --format= --raw --no-abbrev -- data/best.csv', shell=True, capture_output=True, text=True).stdout.splitlines() if l.startswith(':')} - {'0' * 40}
    T = Path('runs/_far.csv'); n = 0
    for b in sorted(blobs):
        T.write_bytes(subprocess.run(['git', 'cat-file', 'blob', b], capture_output=True).stdout)
        try: q = read_submission(T)
        except Exception: continue
        n += 1
        for k, p in q.items(): add(k, p)
    for f in Path('data/raw').rglob('*.csv'):
        try: q = read_submission(f)
        except Exception: continue
        n += 1
        for k, p in q.items(): add(k, p)
    print(n, 'submission files read')
    for f in [x for x in D.iterdir() if x.is_file()]:
        for x in (csv.DictReader(open(f)) if f.suffix == '.csv' else map(json.loads, filter(str.strip, open(f)))):
            q = x.get('p') or x.get('prog') or x.get('program')
            if isinstance(q, str): q = json.loads(q or '[]')
            if isinstance(q, list): add(x.get('k') or x.get('id'), q)
    R = {x['id']: x for x in csv.DictReader(open('runs/bounds.csv'))}; O = []
    for k, qs in C.items():
        hb = helpers(P[k], B[k])
        for s in qs:
            q = json.loads(s)
            try: replay(P[k], q); h = helpers(P[k], q)
            except (ValueError, TypeError, IndexError): continue
            if len(q) < len(B[k]): print('SHORTER THAN THE BANK', k, len(q), len(B[k]))
            O.append(dict(id=k, len=len(q), bank=len(B[k]), share=round(len(h & hb) / max(1, len(hb)), 3), ratio=round(len(B[k]) / float(R[k]['random_thr']), 3) if R[k]['random_thr'] else 0, family=R[k]['family'], limit=float(P[k].value_limit) if hasattr(P[k], 'value_limit') else 0, prog=q))
    O.sort(key=lambda x: x['share']); json.dump(O, open('runs/far_starts.json', 'w')); print(len(O), 'programs on', len({x['id'] for x in O}), 'puzzles')

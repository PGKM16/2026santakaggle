"""How high is the wall between our old programs and the known shorter ones? (src/barrier.cpp)
usage: python experiments/barrier.py OLD.csv NEW.csv [--n 40] [--width 20] [--first 1] [--jobs 4]
--first 1: path to the first state shorter than OLD; 0: all the way to NEW"""
import argparse, collections, random, subprocess, sys, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
q = argparse.ArgumentParser(); q.add_argument('old'); q.add_argument('new'); q.add_argument('--n', type=int, default=40); q.add_argument('--width', type=int, default=20); q.add_argument('--first', type=int, default=1); q.add_argument('--jobs', type=int, default=4); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); O = read_submission(a.old); B = read_submission(a.new)
ids = [k for k in P if len(B[k]) < len(O[k]) and len(P[k].targets) >= 28]; random.Random(7).shuffle(ids); ids = ids[:a.n]
V = lambda k, g: [v for v in needed_recipes(P[k], recipes_of(P[k], g)) if v not in set(P[k].starts)]; f = lambda v: f'{len(v)} ' + ' '.join(map(str, v))
pr = []
for j in range(a.jobs):
    x = subprocess.Popen(['bin/barrier', str(a.width), str(a.first)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); pr.append((x, '\n'.join(f'{k} {P[k].limit} {f(list(P[k].starts))} {f(list(P[k].targets))} {f(V(k, O[k]))} {f(V(k, B[k]))}' for k in ids[j::a.jobs]) + '\n'))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(a.jobs) as ex: out = ''.join(ex.map(lambda t: t[0].communicate(t[1])[0], pr))
print(out); h = [int(l.split()[-1]) for l in out.splitlines() if 'barrier' in l]; r = [int(l.split()[6]) for l in out.splitlines() if 'barrier' in l]
ok = [x for x in h if x >= 0]; print('puzzles', len(h), 'no path found', h.count(-1), 'barrier: median', st.median(ok), sorted(collections.Counter(ok).items()), 'replaced median', st.median(r))

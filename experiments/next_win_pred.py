"""Forecast fixed on 25 Dec about 11:50 UTC, before the runs below reported (exp 53b): chance to win of the next hot run (shi=10, 2000 s) for every mixed and independent
puzzle of 125-219, model ratio + mean distance of earlier final sets (next_win.py). Writes data/next_win_pred.csv; do not rerun later, the forecast would then know the results."""
import csv, sys
sys.path[:0] = ['experiments', '.']
from next_win import *
from santa.core import read_submission
B = read_submission('data/best.csv'); now = H(25.12); F = ['ratio', 'gapmean', 'nogap', 'indep']; Q = [r for r in R if r['fam'] != 'structured' and r['end'] <= now]; w = fit(Q, F + CTRL); L = collections.defaultdict(list)
for n in ('k14-long', 'k15-top8', 'k16-cool160', 'k17-cool105', 'k18-cool127'):
    for j in json.loads(show(TES, f'kaggle_runs/{n}/jobs.json')): L[j['id']].append(n)
for n, s in (('s144', '0621 0673 0935 0518 0117 0047 0475 0662 0979 0706 0441 0964'), ('s140', '0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670'), ('s141', '0876 0964 0179 0088'), ('s145', '0105 0468 0903 0384 0838 0666 0782 0481 0157 0934 0644 0920')):
    for i in s.split(): L['scored_' + i].append(n)
T = []
for k, b in B.items():
    d = BD[k]; n = len(b)
    if d['family'] == 'structured' or not d['random_thr'] or not 125 <= n < 220: continue
    q = n / float(d['random_thr']); f = feats(k, n, now, q, 2000, 10, d['family']); T.append([k, d['family'], n, round(q, 3), '' if f['nogap'] else round(f['gapmean'], 2), round(1 / (1 + np.exp(-score(w, F, f))), 4), ' '.join(L[k])])
T.sort(key=lambda t: -t[5])
with open('data/next_win_pred.csv', 'w', newline='') as f: c = csv.writer(f, lineterminator='\n'); c.writerow('id family bank ratio mean_gap p_win running'.split()); c.writerows(T)
for n in ('k14-long', 'k15-top8', 'k16-cool160', 'k17-cool105', 'k18-cool127', 's144', 's140', 's141', 's145'): v = [t for t in T if n in t[6].split()]; print(n, len(v), 'expected wins', round(sum(t[5] for t in v), 1), '| best', *[t[0][-4:] for t in v[:4]])

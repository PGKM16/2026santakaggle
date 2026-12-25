"""What predicts that the NEXT hot run of a puzzle wins? (exp 53) Fit on runs started before 25 Dec 00:00 UTC, check on later ones; ratio alone is the baseline.
  git fetch origin '+refs/heads/claude/*:refs/remotes/origin/claude/*'; python3 experiments/next_win.py
Only what was known when a run started is used: earlier runs count once they have ended (Kaggle: assumed 6 h after the start)."""
import collections, csv, io, json, re, subprocess, sys
import numpy as np
csv.field_size_limit(10 ** 9); O = 'origin/claude/'; ELE, META, TES, GIF, DH = 'elegant-euler-zhbik0', 'meta-analysis', 'beautiful-tesla-g27rjs', 'gifted-mayer-d34bvk', 'dreamy-heisenberg-soyyhj'
show = lambda b, f: subprocess.run(['git', 'show', f'{O}{b}:{f}'], capture_output=True, text=True, check=True).stdout
rows = lambda b, f: list(csv.DictReader(io.StringIO(show(b, f)))); jl = lambda b, f: [json.loads(l) for l in show(b, f).splitlines() if l.strip()]
H = lambda t: int(t) * 24 + round((t - int(t)) * 100, 2)   # day.hour -> hours
BD = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}
# final sets by puzzle and seed (local) or puzzle and notebook
SET = {}
for b, f in ((ELE, 'data/hot_ends_elegant.jsonl'), ('brave-euler-9dkm67', 'runs/popjobs.jsonl'), ('quirky-shannon-abs0vj', 'runs/popjobs.jsonl'), ('pensive-bohr-9tnqdc', 'logs/pensive-bohr/popjobs_summary.jsonl'), ('nifty-feynman-8p5dgv', 'logs/coordination/seed90.jsonl'),
             ('fresh-optimizer', 'fresh/r0411_popjobs.jsonl'), (ELE, 'experiments/indep_log.jsonl'), (ELE, 'experiments/mixed_seed27_log.jsonl'), (ELE, 'experiments/ratio_seed32_log.jsonl')):
    for r in jl(b, f):
        if r.get('set'): SET[r['k'], str(r['seed'])] = int(r['set'])
for r in jl(GIF, 'fresh/ends/gifted_mayer.jsonl'): SET[r['k'], str(r['seed'])] = r['len']
for r in rows(DH, 'fresh/gcg_ends.csv'): SET[r['id'], r['seed']] = int(r['set'])
for r in rows(TES, 'kaggle_runs/results.csv'):
    if r['shortest_set'] not in ('', '0'): SET[r['id'], r['run']] = int(r['shortest_set']); SET.setdefault((r['id'], r['seed']), int(r['shortest_set']))
for r in csv.DictReader(open('data/hot_runs_adoring.csv')):
    if r['status'] == 'done' and r['value_set']: SET[r['id'], ('K' if r['where'][0] == 'k' else '') + r['seed']] = int(r['value_set'])
IMP = collections.defaultdict(list)
for r in rows(META, 'data/improvements.csv'): IMP[r['puzzle']].append(H(int(r['time_utc'][8:10]) + (int(r['time_utc'][11:13]) + int(r['time_utc'][14:]) / 60) / 100))
R = []
for r in rows(ELE, 'data/hot_runs_valid.csv'):
    if r['valid'] != '1' or not r['ratio_then']: continue
    g = r['group']; m = re.search(r's(\d+)', g); sd = g if (r['puzzle'], g) in SET else ('K' if g.startswith('exp42') else '') + m[1] if m else g
    R.append(dict(k=r['puzzle'], fam=r['family'], g=g, t=H(float(r['start_time'])), kag=r['where'] == 'kaggle', ls=int(r['local_secs']), wall=int(r['secs']) / 3600, shi=int(r['shi']), n=int(r['bank_then']), q=float(r['ratio_then']), y=int(r['saved']), set=SET.get((r['puzzle'], sd))))
def later(k, g, t, secs, shi, start, st): R.append(dict(k=k, fam=BD[k]['family'], g=g, t=t, kag=False, ls=secs, wall=secs / 3600, shi=shi, n=start, q=start / float(BD[k]['random_thr']), y=max(0, start - st), set=st))
for r in rows(DH, 'fresh/gcg_ends.csv'):
    if r['seed'] == '136': later(r['id'], 's136', H(25.095), 2000, 10, int(r['start']), int(r['set']))
for l in open('data/hot_ends_adoring.jsonl'):
    d = json.loads(l)
    if d['seed'] == 95: later(d['k'], 'exp52-s95', H(25.0965), 2300, 10, d['start'], d['set'])
R.sort(key=lambda r: r['t']); by = collections.defaultdict(list)
for r in R: by[r['k']].append(r); r['end'] = r['t'] + (6 if r['kag'] else r['wall'])
def feats(k, n, t, q, ls, shi, fam):
    p = [x for x in by[k] if x['end'] <= t]; s = [x['set'] - n for x in p if x['set']]; imp = [i for i in IMP[k] if i <= t]; last = max(imp) if imp else None
    since = [x for x in p if last is None or x['end'] > last + .5]   # runs that ended after the last improvement: all of them failed
    hrs = sum(x['ls'] for x in since) / 3600
    return dict(ratio=(q - 1.1) / .03, length=(n - 150) / 25, secs=np.log2(ls / 2000), cool=float(shi <= 10), indep=float(fam == 'independent'), struct=float(fam == 'structured'),
                gap=min(5, max(-1, min(s))) if s else 0., gapmean=min(8, float(np.mean(s))) if s else 0., nogap=float(not s), runs=np.log1p(len(p)), failed=np.log1p(len(since)), failed_h=np.log1p(hrs), won=float(any(x['y'] for x in p)))
for r in R: r['f'] = feats(r['k'], r['n'], r['t'], r['q'], r['ls'], r['shi'], r['fam'])
def fit(Q, F, lam=2.):
    X = np.array([[1.] + [r['f'][f] for f in F] for r in Q]); y = np.array([r['y'] > 0 for r in Q], float); w = np.zeros(X.shape[1]); L = np.eye(len(w)) * lam; L[0, 0] = 0
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w)); w -= np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + L, X.T @ (p - y) + L @ w)
    return w
score = lambda w, F, f: w[0] + sum(a * f[x] for a, x in zip(w[1:], F))
def auc(Q, s, grp=False):   # share of (winner, loser) pairs in the right order; grp: only pairs from the same group of runs
    a = b = 0.
    G = collections.defaultdict(list)
    for r, x in zip(Q, s): G[r['g'] if grp else 0].append((x, r['y'] > 0))
    for v in G.values():
        W = np.array([x for x, y in v if y]); Z = np.array([x for x, y in v if not y])
        if len(W) and len(Z): D = W[:, None] - Z[None]; a += (D > 0).sum() + .5 * (D == 0).sum(); b += D.size
    return a / b if b else np.nan
MODELS = {'ratio': ['ratio'], 'ratio+length': ['ratio', 'length'], 'ratio+gap': ['ratio', 'gap', 'nogap'], 'ratio+gapmean': ['ratio', 'gapmean', 'nogap'], 'ratio+runs': ['ratio', 'runs'], 'ratio+failed runs': ['ratio', 'failed'], 'ratio+failed hours': ['ratio', 'failed_h'], 'ratio+won before': ['ratio', 'won'],
          'all': ['ratio', 'length', 'gap', 'nogap', 'runs', 'failed_h', 'won', 'indep']}
CTRL = ['secs', 'cool']   # run settings are fitted along, but a ranking of puzzles does not use them
if __name__ == '__main__':
    fams = ('mixed', 'independent'); C = H(25.0); A = [r for r in R if r['fam'] in fams and r['t'] < C]; Z = [r for r in R if r['fam'] in fams and r['t'] >= C]
    for nm, Q in (('fit', A), ('check', Z)): print(nm, len(Q), 'runs,', sum(r['y'] > 0 for r in Q), 'wins,', sum(r['y'] for r in Q), 'instructions, final set of an earlier run known for', sum(not r['f']['nogap'] for r in Q), ', own set known', sum(bool(r['set']) for r in Q))
    rng = np.random.default_rng(1); ks = sorted({r['k'] for r in Z}); base = None
    boot = [rng.choice(len(ks), len(ks)) for _ in range(1000)]; ix = collections.defaultdict(list)
    for i, r in enumerate(Z): ix[r['k']].append(i)
    print(f"{'model':20s} pairs in order: fit | check (within groups) | gain over ratio within groups [95 %] | instructions in the top third of each group of runs")
    for nm, F in MODELS.items():
        w = fit(A, F + CTRL); s = np.array([score(w, F, r['f']) for r in Z]); sa = [score(w, F, r['f']) for r in A]
        if nm == 'ratio': base = s
        G = collections.defaultdict(list)
        for i, r in enumerate(Z): G[r['g']].append(i)
        top = lambda s: sum(Z[i]['y'] for v in G.values() if len(v) >= 6 for i in sorted(v, key=lambda i: -s[i])[:round(len(v) / 3)])
        d = []
        for b in boot:
            I = [i for j in b for i in ix[ks[j]]]; Q = [Z[i] for i in I]; d.append(auc(Q, s[I], 1) - auc(Q, base[I], 1))
        print(f"{nm:20s} {auc(A, sa):.3f} ({auc(A, sa, 1):.3f}) | {auc(Z, s):.3f} ({auc(Z, s, 1):.3f}) | {auc(Z, s, 1) - auc(Z, base, 1):+.3f} [{np.nanpercentile(d, 2.5):+.3f} {np.nanpercentile(d, 97.5):+.3f}] | {top(s)} of {sum(Z[i]['y'] for v in G.values() if len(v) >= 6 for i in v)}   " + ' '.join(f'{a}={x:.2f}' for a, x in zip(['1'] + F + CTRL, w)))
    print('\nRolling: fit on everything that had ended, predict the next 6 h; pairs within groups, pooled over all windows from 24 Dec 00:00 UTC')
    Q = [r for r in R if r['fam'] in fams]; T = [H(24.0) + 6 * i for i in range(7)]; res = {}; U = [r for r in Q if r['t'] >= T[0]]; kk = sorted({r['k'] for r in U}); ix = collections.defaultdict(list)
    for i, r in enumerate(U): ix[r['k']].append(i)
    boot = [rng.choice(len(kk), len(kk)) for _ in range(1000)]
    for nm, F in MODELS.items():
        s = np.zeros(len(U)); per = []
        for t in T:
            w = fit([r for r in Q if r['end'] <= t], F + CTRL); I = [i for i, r in enumerate(U) if t <= r['t'] < t + 6]
            for i in I: s[i] = score(w, F, U[i]['f'])
            per.append(auc([U[i] for i in I], s[I], 1) if I else np.nan)
        res[nm] = s; d = []
        for b in boot: I = [i for j in b for i in ix[kk[j]]]; V = [U[i] for i in I]; d.append(auc(V, s[I], 1) - auc(V, res['ratio'][I], 1))
        print(f"{nm:20s} {auc(U, s, 1):.3f}  over ratio {auc(U, s, 1) - auc(U, res['ratio'], 1):+.3f} [{np.percentile(d, 2.5):+.3f} {np.percentile(d, 97.5):+.3f}]   by window " + ' '.join(f'{x:.2f}' for x in per))

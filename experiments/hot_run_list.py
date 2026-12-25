"""List of all long hot runs of this branch (exp 39-43) -> data/hot_runs_adoring.csv, for the coverage table of the other sessions.
Reads the untracked logs in runs/; status of the open Kaggle notebooks and of the local batch is given by hand below.
usage: python experiments/hot_run_list.py"""
import csv, json, re
from pathlib import Path
csv.field_size_limit(1 << 30)
QUEUED = set(); PENSIVE = set(Path('runs/ratio_pensive.txt').read_text().strip().split(',')); MINE = {'0895', '0547', '0297', '0825', '0205', '0077'}
R = []
R45 = Path('runs/ratio.txt').read_text().strip().split(',')   # exp 45, 2300 s seed 3; the first 24 are done or running
rough = {r['id'] for r in csv.DictReader(open('data/raw/slow-cooling/starts.csv'))}
def add(k, secs, seed, where, status, exp, arm, res='', ends=''):
    R.append([k, secs, seed, where, status, exp, arm, 'rough' if k in rough and seed not in (59, 86, 95, 145, 168, 174, 181, 189, 193, 199, 209) else 'bank', '' if res is None else res, min(ends) if ends else ''])
def exp(d):
    s, a, x = d['secs'], d['arm'], d['seed']
    return {900: '41f', 1300: '41h'}.get(s) or ('41g' if s == 2300 and x == 4 else '41b-e' if s == 2300 else '39' if a != 'q8' else None)
n = 0
for l in open('runs/pop.jsonl'):
    d = json.loads(l)
    if d['secs'] < 900: continue
    e = exp(d)
    if e is None: n += 1; e = '40' if n <= 16 else '41'
    if d['secs'] == 2300 and d['seed'] == 3 and d['k'][7:] in R45: e = '45'
    if d['seed'] in (43, 49, 52, 54, 59, 86, 95, 145, 168, 174, 181, 189, 193, 199, 209): e = {43: '46', 49: '47', 52: '48', 54: '49', 59: "50", 86: "51", 95: "52", 145: "53", 168: "54", 174: "55", 181: "56", 189: "57", 193: "58", 199: "59", 209: "60"}[d['seed']]
    add(d['k'], d['secs'], d['seed'], 'local', 'done', e, d['arm'], d['len'], d['ends'])
have = {r[0] for r in R if r[5] == '41h'}
for i in (Path('runs/bm2.txt').read_text().strip() + ',' + Path('runs/bm1.txt').read_text().strip()).split(','):
    if 'scored_' + i not in have: add('scored_' + i, 1300, 7, 'local', 'dropped', '41h', 'q8')
for j, i in enumerate(R45):
    if not any(r[0] == 'scored_' + i and r[5] == '45' for r in R): add('scored_' + i, 2300, 3, 'local' if i in MINE else 'pensive-bohr' if i in PENSIVE else 'elegant-euler', 'dropped' if i in MINE else 'done', '45', 'q8')
for sd, ex, sec in ((43, '46', 2300), (49, '47', 2300), (52, '48', 6000), (54, '49', 2300), (59, "50", 6000), (86, "51", 6000), (95, "52", 2300), (145, "53", 2000), (168, "54", 6000), (174, "55", 6000), (181, "56", 6000), (189, "57", 2000), (193, "58", 2000), (199, "59", 6000), (209, "60", 2000)):
    for i in Path(f'runs/s{sd}.txt').read_text().strip().split(','):
        if not any(r[0] == 'scored_' + i and r[2] == sd for r in R): add('scored_' + i, sec, sd, 'local', 'running', ex, 'q8')
for l in open('runs/grow_full.jsonl'):
    d = json.loads(l); add(d['k'], d['secs'], d['seed'], 'local', 'done', '43', d['arm'], d['len'], [d['set']] if d['set'] else '')
    R[-1][7] = 'chain'   # grow_full.py starts from a plain chain of the targets, not from a program
for nb in ['a-1', 'a-2', 'a-3', 'b-1', 'bs-1', 'bs-2', 'bs-3', 'bs-4']:
    c = json.loads(re.search(r'json\.loads\("""(.*?)"""\)', Path(f'runs/kaggle/santa-pop-{nb}/run.py').read_text(), re.S)[1].replace('\\\\', '\\'))
    f = Path(f'runs/kaggle/pop-{nb}.jsonl'); D = {d['k']: d for d in map(json.loads, f.open())} if f.exists() else {}
    for k in c['starts']:
        d = D.get(k); st = 'done' if d else 'missing' if D else 'queued' if nb in QUEUED else 'running'
        add(k, c['secs'], c['seed'], 'kaggle:santa-pop-' + nb, st, '42' if nb[0] == 'a' else '42b', 'q8', d and d['len'], d and d['ends'])
with open('data/hot_runs_adoring.csv', 'w', newline='') as g:
    w = csv.writer(g, lineterminator='\n'); w.writerow('id,secs,seed,where,status,exp,arm,start,program,value_set'.split(',')); w.writerows(R)

"""Overnight sweep: equal-length drift (bin/gcp from tools/build_drift.py, cfg of experiments/drift_cone.py) from the CURRENT bank
program, independent + mixed puzzles in order of relative headroom (data/bounds.csv). Shorter referee-valid programs go to
runs/drift_found.jsonl and are merged into data/best.csv; every run is logged in runs/drift_sweep.jsonl (skipped on restart).
usage: python3 -m bounds.drift_sweep SECS SEED [--jobs 4] [--cfg "..."]"""
import argparse,csv,json,re,subprocess,threading,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from santa.core import load_puzzles,read_submission,write_submission,is_valid
q=argparse.ArgumentParser();q.add_argument('secs',type=int);q.add_argument('seed',type=int);q.add_argument('--jobs',type=int,default=4);q.add_argument('--top',type=int,default=None,help='only the TOP puzzles by relative headroom (default: all for seed 1, 212 for later seeds)')
q.add_argument('--cfg',default='plan=5 rhs=0.2 bt=0.0004 shr=0 warm=2 to=1');a=q.parse_args()
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');R={r['id']:r for r in csv.DictReader(open('data/bounds.csv'))}
ids=sorted((k for k in P if len(P[k].targets)>=26 and R[k]['family'] in('independent','mixed')),key=lambda k:-float(R[k]['headroom'])/len(B[k]))
ids=ids[:a.top if a.top is not None else (len(ids) if a.seed==1 else 212)]
LOG=Path('runs/drift_sweep.jsonl');done=set();lock=threading.Lock();T=Path('runs/drift_tmp');T.mkdir(exist_ok=True)
if LOG.exists():
    for l in LOG.open(): r=json.loads(l); done.add((r['k'],r['secs'],r['seed'],r['cfg']))
def job(k):
    if (k,a.secs,a.seed,a.cfg) in done: return
    g=B[k];t=T/f'{k}_{a.seed}'
    Path(f'{t}.cfg').write_text(f'c deep=1 h=1 M=200 shi=40 slo=0.01 {a.cfg}\n');Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {a.seed} {len(g)}\n'+''.join('%s %d %d %d\n'%tuple(x) for x in g))
    Path(f'{t}.out').unlink(missing_ok=True)
    o=subprocess.run(['bin/gcp','--puzzles','data/puzzles.csv','--best','data/best.csv','--jobs',f'{t}.jobs','--threads','1','--secs',str(a.secs),'--cyc',str(a.secs),'--repair','1','--rb','0.5','--cfg',f'{t}.cfg','--out',f'{t}.out'],capture_output=True,text=True).stdout
    L=Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else [];prog=None
    if L and L[0].startswith('R '): prog=[[x[0],*map(int,x[1:])] for x in map(str.split,L[1:1+int(L[0].split()[3])])]
    if prog is not None and not is_valid(P[k],prog): prog=None
    m=re.search(r'DRIFT blocks (\d+) same (\d+) tie (\d+)',o)
    r=dict(k=k,secs=a.secs,seed=a.seed,cfg=a.cfg,old=len(g),len=len(prog) if prog else len(g),blocks=int(m[1]) if m else None,ties=int(m[3]) if m else None)
    with lock:
        LOG.open('a').write(json.dumps(r)+'\n')
        if prog and len(prog)<len(B[k]):
            Bn=read_submission('data/best.csv')
            if len(prog)<len(Bn[k]):
                print(f'** NEW BEST {k} {len(Bn[k])} -> {len(prog)}',flush=True); Bn[k]=prog; write_submission('data/best.csv',P,Bn)
                Path('runs/drift_found.jsonl').open('a').write(json.dumps({**r,'prog':prog})+'\n')
    for x in('cfg','jobs','out','out.raw'): Path(f'{t}.{x}').unlink(missing_ok=True)
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(job,ids))

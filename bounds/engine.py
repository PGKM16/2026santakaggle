"""Run fleongg's slow-cooling engine (bin/gcg) on arbitrary puzzles, hot start, from a naive base-16 program
(or starts={id: program}; the engine rejects very long starts, so big puzzles need one).
run(puzzles: list[Puzzle], secs, seeds) -> list of dict(id, seed, set=<size of value set, NO register limit>, len=<48-register program or None>)"""
import csv,json,os,re,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import Puzzle,is_valid
def naive(p):
    """Base-16 Horner scheme: digits 1..15 and 16 in registers, two instructions per hex digit."""
    s=len(p.starts); d=lambda k: s+k-1; acc=s+16; prog=[['/',0,0,d(1)]]      # starts stay in 0..s-1
    if p.limit<16: return naive_small(p)
    for k in range(2,17): prog.append(['+',d(k-1),d(1),d(k)])
    have=set(p.starts)|set(range(1,17))
    for t in p.targets:
        if t in have: continue
        h=[int(c,16) for c in '%x'%t]; cur=d(h[0])
        for x in h[1:]:
            prog.append(['*',cur,d(16),acc]); cur=acc
            if x: prog.append(['+',acc,d(x),acc])
        have.add(t)
    return prog
def naive_small(p):
    s=len(p.starts); prog=[['/',0,0,s],['/',0,0,s+1]]
    for _ in range(max(p.targets)-1): prog.append(['+',s+1,s,s+1])
    return prog
def run(ps,secs,seeds=(1,),shi=12,jobs=4,starts=None):
    d=tempfile.mkdtemp(dir='runs'); pz=f'{d}/p.csv'; bf=f'{d}/b.csv'
    with open(pz,'w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','starting_values','targets','value_limit','registers'])
        for p in ps: w.writerow([p.id,json.dumps(list(p.starts)),json.dumps(sorted(p.targets)),p.limit,p.registers])
    N={p.id:(starts or {}).get(p.id) or naive(p) for p in ps}
    for p in ps: assert is_valid(p,N[p.id]),p
    with open(bf,'w',newline='') as f:
        w=csv.writer(f);w.writerow(['id','program']);[w.writerow([k,json.dumps(v)]) for k,v in N.items()]
    open(f'{d}/c.cfg','w').write(f'x deep=1 h=1 M=200 shi={shi} slo=0.01 shr=0.03\n')
    def one(a):
        p,s=a; t=f'{d}/{p.id}_{s}'; g=N[p.id]
        open(t+'.jobs','w').write(f'J {p.id} {secs} {s} {len(g)}\n'+''.join('%s %d %d %d\n'%tuple(x) for x in g))
        o=subprocess.run(['bin/gcg','--puzzles',pz,'--best',bf,'--jobs',t+'.jobs','--threads','1','--secs',str(secs),'--cyc',str(secs),'--repair',str(max(1,secs//20)),'--rb','0.5','--cfg',f'{d}/c.cfg','--out',t+'.out'],capture_output=True,text=True)
        m=re.search(r'start (\d+) end (\d+) .*?ends (\d+)',o.stdout); prog=None
        if os.path.exists(t+'.out'):
            L=open(t+'.out').read().split('\n')
            if L[0].startswith('R '): prog=[[x[0],*map(int,x[1:])] for x in map(str.split,L[1:1+int(L[0].split()[3])])]
            if prog and not is_valid(p,prog): prog=None
        return dict(id=p.id,seed=s,set=int(m[3]) if m else None,len=len(prog) if prog else None,prog=prog,out=o.stdout[-300:] if not m else '')
    with X(jobs) as ex: return list(ex.map(one,[(p,s) for s in seeds for p in ps]))

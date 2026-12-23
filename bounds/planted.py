"""Planted-solution benchmark: is the gap between our programs and the threshold in the search or in the puzzles?

make(): sample a random 48-register program of length Lp whose n target nodes land in the target decade (sequential Monte
Carlo, bin/firstmoment48_dump). Its target values form a puzzle with a KNOWN solution of length Lp. Above the threshold
(expected number of solutions >> 1) such planted puzzles look like real ones ("quiet planting"), so the engine's result on
them shows how far the engine stays from a solution that is known to exist.
rough(): start for the engine without any knowledge of the plant: targets enter in chunks of 8 (naive base-16 chains,
annealed after each chunk), so the value set never exceeds the engine's 512 slots.
usage: python3 -m bounds.planted DIGITS N Lp1,Lp2,.. REPS SECS  -> runs/planted.jsonl
       python3 -m bounds.planted struct Lp1,Lp2,.. REPS SECS          (structured-like plants)
       STRAT=2 python3 -m bounds.planted ...   plants whose targets are spread out like real ones (no two closer than D/n^2)"""
import sys,os,json,subprocess,random,dataclasses,math
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import *
from santa.schedule import schedule
from bounds.engine import naive,run
OPS={0:'+',1:'-',2:'*',3:'/',4:'+',5:'*'}
def make(starts,limit,digits,n,Lp,seed,lo=None,hi=None):
    if lo is None: lo=10**(digits-1);hi=min(10*lo,limit+1)
    out=subprocess.run(['bin/firstmoment48_dump',str(Lp),str(n),str(len(starts)),'48','1','1','6000',str(seed),str(limit),str(lo),str(hi),*map(str,starts)],
                       capture_output=True,text=True,env={**os.environ,'OMP_NUM_THREADS':'1','STRAT':os.environ.get('STRAT','0')}).stdout.splitlines()
    rng=random.Random(seed)
    for l in rng.sample(out[1:],len(out)-1):
        val={-i-1:v for i,v in enumerate(starts)};rec={};T=[]
        for t,z in enumerate(l.split()[1:],1):
            x,y,tg,op,v=map(int,z.split(','));val[t]=v
            if op==6: rec[v]=('/',starts[0],starts[0])
            else:
                a,b=val[x],val[y if op<4 else x]
                if op in(1,3) and a<b: a,b=b,a
                rec[v]=(OPS[op],a,b)
            if tg: T.append(v)
        p=Puzzle(f'plant_{digits}_{Lp}_{seed}',tuple(starts),tuple(sorted(T)),limit,48)
        prog=schedule(p,rec,tries=64,seed=seed)
        if prog and len(prog)==Lp and is_valid(p,prog): return p,prog
    return None,None
def rough(p,secs=8,chunk=8):
    prog=[]
    T=sorted(p.targets)
    for i in range(0,len(T),chunk):
        q=dataclasses.replace(p,targets=tuple(T[:i+chunk]),id=p.id)
        rec=recipes_of(q,prog) if prog else {}
        for v,r in recipes_of(dataclasses.replace(q,targets=tuple(T[i:i+chunk])),naive(dataclasses.replace(q,targets=tuple(T[i:i+chunk])))).items(): rec.setdefault(v,r)
        rec=needed_recipes(q,rec); prog=schedule(q,rec,tries=32) 
        o=run([q],secs,(1,),shi=12,jobs=1,starts={q.id:prog})[0]
        if o['len']:
            prog=o['prog']
    return prog
def struct_main(Ls,reps,secs,n=30):
    """Structured-like plants: targets anywhere in [1e6, limit], starts and limit of real structured puzzles."""
    from bounds.families import classify
    P=load_puzzles('data/puzzles.csv')
    tmpl=[p for p in P.values() if classify(p.starts,p.targets)[0]=='structured' and len(p.targets)==n and 13.5<math.log10(p.limit)<15.5]
    jobs=[(tmpl[r%len(tmpl)],Lp,2000*Lp+r) for Lp in Ls for r in range(reps)]
    def go(j):
        t,Lp,s=j; p,pl=make(t.starts,t.limit,0,n,Lp,s,lo=10**6,hi=t.limit+1)
        if not p: return dict(Lp=Lp,seed=s,fail=1)
        st=rough(p); o=run([p],secs,(1,),shi=12,jobs=1,starts={p.id:st})[0]
        return dict(kind='struct',id=p.id,Lp=Lp,seed=s,template=t.id,rough=len(st),engine=o['len'],set=o['set'],secs=secs,starts=list(p.starts),targets=list(p.targets),limit=p.limit,plant=pl)
    with X(4) as ex, open('runs/planted.jsonl','a') as f:
        for r in ex.map(go,jobs):
            print(json.dumps(r),file=f,flush=True); print({k:r.get(k) for k in('id','Lp','rough','engine','set','fail')},flush=True)
if __name__=='__main__' and sys.argv[1]=='struct': struct_main([int(x) for x in sys.argv[2].split(',')],int(sys.argv[3]),int(sys.argv[4]))
elif __name__=='__main__':
    dg,n,Ls,reps,secs=int(sys.argv[1]),int(sys.argv[2]),[int(x) for x in sys.argv[3].split(',')],int(sys.argv[4]),int(sys.argv[5])
    P=load_puzzles('data/puzzles.csv')
    tmpl=[p for p in P.values() if len(p.targets)==n and len({len(str(t)) for t in p.targets})==1 and len(str(p.targets[0]))==dg and len(p.starts)==3]
    jobs=[(tmpl[r%len(tmpl)],Lp,1000*Lp+r) for Lp in Ls for r in range(reps)]
    def go(j):
        t,Lp,s=j; p,pl=make(t.starts,t.limit,dg,n,Lp,s)
        if not p: return dict(Lp=Lp,seed=s,fail=1)
        st=rough(p); o=run([p],secs,(1,),shi=12,jobs=1,starts={p.id:st})[0]
        return dict(kind='spread' if os.environ.get('STRAT')=='2' else 'decade',id=p.id,Lp=Lp,seed=s,template=t.id,rough=len(st),engine=o['len'],set=o['set'],secs=secs,starts=list(p.starts),targets=list(p.targets),limit=p.limit,plant=pl)
    with X(4) as ex, open('runs/planted.jsonl','a') as f:
        for r in ex.map(go,jobs):
            print(json.dumps(r),file=f,flush=True); print({k:r.get(k) for k in('id','Lp','rough','engine','set','fail')},flush=True)

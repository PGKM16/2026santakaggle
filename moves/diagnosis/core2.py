import sys,subprocess,re,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D='runs/moves/'
def sets(k): return [list(map(int,l.split())) for l in open(D+k+'.sets')]
def vals(k):
    V={}
    for l in subprocess.run(['bin/diag',D+'cuts.csv',k,D+k+'.sets','anat','v'],capture_output=True,text=True).stdout.splitlines():
        if l.startswith('VAL'): _,q,n,v=l.split();V.setdefault(int(q),{})[int(v)]=int(n)
    return V
def pop(k,q,core,secs,seed,shi=20,n=8,seg=24,fresh=1,sf=None):
    f=D+f'c_{k}_{q}_{len(core)}_{secs}_{seed}_{fresh}_{abs(hash(tuple(core)))%10**8}.txt'
    Path(f).write_text(' '.join(map(str,core)))
    o=subprocess.run(['bin/diag',D+'cuts.csv',k,sf or D+k+'.sets','pop',str(q),f if core else '-',str(secs),str(seed),str(shi),str(n),str(seg),str(fresh)],capture_output=True,text=True).stdout
    return sorted([list(map(int,l.split()[2:])) for l in o.splitlines() if l.startswith('FSET')],key=len)
if __name__=='__main__':
    J=[]
    for k,Q in (('scored_0281_10',(0,8)),('scored_0318_10',(0,9))):
        V=vals(k);S=sets(k)
        for q in Q:
            core=[v for v in S[q] if V[q].get(v,0)>=9]
            for secs in (8,24,60): 
                for s in (1,2): J.append((k,q,core,secs,s,len(S[q]),set(V[q])))
        for secs in (24,60): J+= [(k,0,[],secs,s,0,set()) for s in (1,2)]
    def f(j):
        k,q,core,secs,s,n,H=j;E=pop(k,q,core,secs,s);R=H-set(core)
        return f"{k} parent {n} core {len(core)} secs {secs} seed {s} ends {[len(e) for e in E]} non-core helpers found again {[len(R&set(e)) for e in E][:8]} of {len(R)}"
    with ThreadPoolExecutor(4) as e:
        for r in e.map(f,J): print(r,flush=True)

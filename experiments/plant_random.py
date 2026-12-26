import random,sys,subprocess,tempfile,os,collections
sys.path[:0]=['.','experiments']; from exam import parse
from concurrent.futures import ThreadPoolExecutor
def gen(seed,n):
    r=random.Random(seed); L=10**13
    while True:
        S=[r.randrange(5,60) for _ in range(3)]; V=list(dict.fromkeys(S)); k=len(V); R=[]; used=set()
        while len(R)<n:
            o=r.choice('++--***/'); pool=V[-14:] if r.random()<.7 else V; a,b=r.choice(pool),r.choice(V)
            if r.random()<.08: b=a
            c=a+b if o=='+' else a-b if o=='-' else a*b if o=='*' else (a//b if b and a%b==0 else 0)
            if not 1<c<=L or c in V: continue
            V.append(c); R.append((c,o,a,b))
        # targets: values nobody uses, plus nothing else; cone = all
        u=set(); 
        for c,o,a,b in R: u|={a,b}
        T=[c for c,*_ in R if c not in u]
        if max(T)>10**8 and len(T)>=3: return list(dict.fromkeys(S)),sorted(T),R,L
def go(j):
    seed,n,exe,secs=j; S,T,R,L=gen(seed,n)
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p','w').write(f"{L} 48\n{len(S)} {' '.join(map(str,S))}\n{len(T)} {' '.join(map(str,T))}\n")
        o=parse(subprocess.run([sys.executable,os.path.abspath('methods/ref_gcg.py'),d+'/p','1',str(secs+1),'rest=1'],cwd=d,capture_output=True,text=True,env={**os.environ,'GCG':os.path.abspath(exe)}).stdout)
        return seed,n,len(T),len(o[-1]) if o else None
if __name__=='__main__':
    n=int(sys.argv[1]); secs=float(sys.argv[2]); a,b=map(int,sys.argv[3].split('-')); J=[(s,n,e,secs) for s in range(a,b+1) for e in sys.argv[4:]]; W=collections.defaultdict(list)
    with ThreadPoolExecutor(4) as ex:
        for j,r in zip(J,ex.map(go,J)): W[j[0]].append(r[3]); nt=r[2]
    for s,v in W.items(): print(s,'planted',n,'found',v)
    print('worse than planted',[sum((v[i] or 999)>n for v in W.values()) for i in range(len(sys.argv)-4)],'sum',[sum(v[i] or 999 for v in W.values()) for i in range(len(sys.argv)-4)])

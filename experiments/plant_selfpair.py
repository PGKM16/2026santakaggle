# planted: targets = w_i*w_i or w_i+w_i with w_i needing several steps; engine vs planted length
import random,sys,subprocess,tempfile,os
sys.path[:0]=['.','experiments']; from exam import parse
from concurrent.futures import ThreadPoolExecutor
def gen(seed,op,n=3):
    r=random.Random(seed); S=[r.randrange(100,900) for _ in range(3)]; V=list(S); T=[]; ops=0
    for t in range(n):
        x=r.choice(S)
        for _ in range(3): x=x*r.choice(S)+r.choice(S) if _<1 else x+r.choice(S)*1 if _==1 else x*r.choice(S); 
        ops+=5-1
        T.append(x*x if op=='*' else x+x); ops+=1
    return S,sorted(T),ops
def go(j):
    seed,op,exe=j; S,T,n=gen(seed,op); L=max(T)*2
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p','w').write(f"{L} 48\n{len(S)} {' '.join(map(str,S))}\n{len(T)} {' '.join(map(str,T))}\n")
        o=parse(subprocess.run([sys.executable,os.path.abspath('methods/ref_gcg.py'),d+'/p','1','11','rest=1'],cwd=d,capture_output=True,text=True,env={**os.environ,'GCG':os.path.abspath(exe)}).stdout)
        return seed,op,exe,n,len(o[-1]) if o else None
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(go,[(s,o,e) for e in sys.argv[1:] for o in '*+' for s in range(1,7)]): print(*r)

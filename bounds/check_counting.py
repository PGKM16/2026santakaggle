"""Brute-force check of counting.Counter: enumerate labelled DAGs for tiny n, a, s (each node picks one of c4 recipes)."""
from itertools import product, combinations
from math import factorial
from bounds.counting import Counter
def recipes(avail):
    r=[("1",)]
    for x in avail: r+=[("d",x),("s",x)]
    for x,y in combinations(avail,2): r+=[(o,x,y) for o in "+-*/"]
    return r
def brute(n,a,s):
    N=n+a; nodes=list(range(N)); S=[f"s{i}" for i in range(s)]; cnt=0
    # NB the constant 1 = x/x has no operand in this count
    opts=[recipes([x for x in nodes if x!=v]+S) for v in nodes]
    for ch in product(*opts):
        used={x for r in ch for x in r[1:]}
        if any(v not in used for v in range(n,N)): continue
        done=set(); 
        while True:
            new={v for v in nodes if v not in done and all(x in done or isinstance(x,str) for x in ch[v][1:])}
            if not new: break
            done|=new
        cnt+=len(done)==N
    return cnt
for n,a,s in [(1,0,1),(1,1,1),(2,0,1),(2,1,1),(1,2,1),(1,1,2),(2,1,2),(3,0,2)]:
    C=Counter(s); x=C.log2_structures(n,a)
    b=brute(n,a,s)/factorial(a); print(n,a,s,"brute",b,"formula %.4f"%2**x)

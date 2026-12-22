"""Puzzle families re-derived from the data. The public label file confuses mixed and shared puzzles.
independent: all targets uniform in one decade. mixed: floor(n/2)..ceil(n/2) targets uniform in one decade, rest structured.
structured (shared / multiplicative): outputs of a hidden program; targets spread over many decades.
self-test: python3 -m bounds.families practice_puzzles.csv families.csv   (both in branch claude/kaggle-downloads)"""
import math,collections,csv,json,sys
def features(T):
    c=collections.Counter(len(str(t))-1 for t in T); n=len(T); return c,n
def classify(starts,T):
    c,n=features(T)
    if n<=4: return 'tiny',None,0
    if len(c)==1: return 'independent',next(iter(c)),n
    best=None
    for d in (5,8,11,14,17):
        m=c[d]
        if m>=n//2:
            # log-likelihood of the decade's targets: uniform (mixed) vs log-uniform (structured spread)
            u=[t/10**d for t in T if len(str(t))-1==d]; ll=sum(math.log(x*math.log(10)/9) for x in u)
            nb=sum(c[e] for e in (d-1,d+1))/2
            s=ll+(m-nb)*0.5
            if best is None or s>best[0]: best=(s,d,m)
    if best and best[0]>0: return 'mixed',best[1],best[2]
    return 'structured',None,0
if __name__=='__main__':
    A=sys.argv[1]
    cm=collections.Counter()
    for r in csv.DictReader(open(A)):
        T=json.loads(r['targets']);f=classify(json.loads(r['starting_values']),T);cm[r['family'],len(T)>=26,f[0]]+=1
        if r['family']=='mixed' and len(T)>=26 and f[0]!='mixed': print('miss',r['id'],sorted(collections.Counter(len(str(t))-1 for t in T).items()))
        if r['family'] in('shared','multiplicative') and f[0]=='mixed': print('false',r['id'],r['family'],sorted(collections.Counter(len(str(t))-1 for t in T).items()))
        if r['family']=='mixed' and len(T)>=26: cm['ind-count minus n/2',f[2]-len(T)//2]+=1
    for k,v in sorted(cm.items(),key=str): print(k,v)
    from santa.core import load_puzzles,read_submission
    P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
    old={r['id']:r['fam'] for r in csv.DictReader(open(sys.argv[2]))}
    t=collections.defaultdict(lambda:[0,0,0])
    for k,p in P.items():
        a=t[classify(p.starts,p.targets)[0],len(p.targets)>=26,old[k]];a[0]+=1;a[1]+=len(B[k]);a[2]+=len(p.targets)
    for k,a in sorted(t.items()): print('scored',k,a,'L/n %.2f'%(a[1]/a[2]))

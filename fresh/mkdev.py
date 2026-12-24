import csv,json,sys,random,collections as C
csv.field_size_limit(1<<30); S,F=sys.argv[1:3]
bench={r['id'] for r in csv.DictReader(open(S+'/bench.csv'))}
P={r['id']:(json.loads(r['starting_values']),json.loads(r['targets']),int(r['value_limit'])) for r in csv.DictReader(open(S+'/puzzles.csv'))}
def ok(i,g):
    s,t,L=P[i]; r=dict(enumerate(s)); seen=set(s)
    try:
        for o,a,b,d in g:
            x,y=r[a],r[b]
            v=x+y if o=='+' else x-y if o=='-' else x*y if o=='*' else (x//y if x%y==0 else 0)
            if not 0<v<=L or not 0<=d<48: return False
            r[d]=v; seen.add(v)
    except KeyError: return False
    return set(t)<=seen
st={}
for r in csv.DictReader(open(F)):
    i=r['id']
    if i in bench or i in st or i not in P or len(P[i][1])<28: continue
    g=json.loads(r['program'])
    if ok(i,g): st[i]=g
bank={i:len(json.load(open(f'{S}/bank_{i}.json'))) for i in st}
c=[i for i in st if 1.06<=len(st[i])/bank[i]<=1.22]; random.Random(3).shuffle(c); c.sort(key=lambda i:bank[i]); print(len(st),len(c))
k=16; pick=[c[(2*j+1)*len(c)//(2*k)] for j in range(k)]
random.Random(1).shuffle(pick)
for i in pick: json.dump(st[i],open(f'{S}/ds_{i}.json','w'))
open(S+'/dev2.txt','w').write('\n'.join(pick)); print([(i,bank[i],len(st[i])) for i in pick])

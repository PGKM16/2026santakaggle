"""When does a cooling run show how it will end? Within-puzzle correlation (several seeds per puzzle) between the pruned length at
fraction p of the schedule and the final length. usage: python3 experiments/predictability.py TRACE LOG   (files of bin/gcg --trace)"""
import sys,re,collections,statistics as st
R=collections.defaultdict(list)
for l in open(sys.argv[1]):
    f=l.split(); R[f[0],f[-1]].append((float(f[2]),float(f[3]),int(f[4]),int(f[5])))
F={}
for l in open(sys.argv[2]):
    m=re.match(r'CFG (\S+) (\d+) (\S+) start \d+ end (\d+) .*?ends (\d+)',l)
    if m: F[m[3],m[2]]=int(m[5])
by=collections.defaultdict(list)
for k,v in R.items():
    if k in F: by[k[0]].append((sorted(v),F[k]))
by={k:v for k,v in by.items() if len(v)>=4}
def sc(v,p): return st.mean([a[3] for a in v if p-.08<a[0]<=p+.001])
print({k:sorted(f for _,f in v) for k,v in by.items()})
for p in (.1,.2,.3,.4,.5,.6,.7,.8,.9):
    X=[];Y=[]
    for k,vs in by.items():
        a=[sc(v,p) for v,_ in vs];b=[f for _,f in vs];X+=[100*(x-st.mean(a))/st.mean(b) for x in a];Y+=[100*(y-st.mean(b))/st.mean(b) for y in b]
    print(p,'s %.2f'%min(vs[0][0],key=lambda a:abs(a[0]-p))[1],'corr %.2f'%(sum(x*y for x,y in zip(X,Y))/(sum(x*x for x in X)*sum(y*y for y in Y))**.5),'sd score %.2f sd final %.2f n %d'%(st.pstdev(X),st.pstdev(Y),len(X)))

import subprocess,re
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
r=lambda a:subprocess.run(['bin/diag','runs/moves/cuts.csv',a[0],f'runs/moves/{a[0]}.sets',*map(str,a[1:])],capture_output=True,text=True).stdout.strip()
K=('scored_0281_10','scored_0318_10')
with ThreadPoolExecutor(4) as e:
    for o in e.map(r,[(k,'turn',i,s,10,1) for k in K for i in (0,8) for s in (0.15,0.6,1.2,2.5,5)]): print(o,flush=True)
    J=[(k,'kick',i,3,hi,2,z) for hi in (0.5,2) for k in K for i in (0,8,9) for z in (1,)]
    for j,o in zip(J,e.map(r,J)):
        d=[(int(a),int(b),int(c),int(n)) for a,b,c,n in re.findall(r'serves (\d+): d ([+-]\d+) core kept (\d+)/(\d+)',o)]
        for nm,f in (('3-8',lambda x:x[0]<9),('9-10',lambda x:x[0]>=9)):
            q=[x for x in d if f(x)]; print(j[0][7:11],'set',j[2],'hi',j[4],'serves',nm,'n',len(q),'end-start',sorted(Counter(x[1] for x in q).items()),'other core kept %.2f'%(sum(x[2] for x in q)/max(1,sum(x[3] for x in q))),flush=True)

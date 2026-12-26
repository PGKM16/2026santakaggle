import subprocess,re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
J=[(k,i,hi) for k in ('scored_0281_10','scored_0318_10') for i in (0,8,9,10,12) for hi in (0.3,0.7,1.5,3)]
def f(j):
    k,i,hi=j;o=subprocess.run(['bin/diag','runs/moves/cuts.csv',k,f'runs/moves/{k}.sets','near',str(i),str(hi),'4','6','5'],capture_output=True,text=True).stdout
    return j,[(int(a),int(b)) for a,b in re.findall(r'd ([+-]\d+) new (\d+)',o)],[l for l in o.splitlines() if l.startswith('HIT')]
H=open('runs/moves/hits.txt','w')
with ThreadPoolExecutor(4) as e:
    for j,r,h in e.map(f,J):
        print(j[0][7:11],'set',j[1],'hi',j[2],'(end-start, new values):',r,flush=True)
        for x in h:H.write(f'{j[0]} {j[1]} {j[2]} {x[4:]}\n')

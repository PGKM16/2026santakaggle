import subprocess
from concurrent.futures import ThreadPoolExecutor
J=[(k,i,s,z) for k in ('scored_0281_10','scored_0318_10') for i in (0,8,9) for s in (0.15,0.3,0.6,1.2) for z in (1,)]
with ThreadPoolExecutor(4) as e:
    for r in e.map(lambda j:subprocess.run(['bin/diag','runs/moves/cuts.csv',j[0],f'runs/moves/{j[0]}.sets','trace',str(j[1]),str(j[2]),'12','0.02',str(j[3])],capture_output=True,text=True).stdout.strip()[:700],J): print(r)

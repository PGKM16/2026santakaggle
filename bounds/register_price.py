"""What does the 48-register limit cost in practice? The engine anneals the value set WITHOUT a register limit and places it afterwards.
usage: python3 -m bounds.register_price SECS STARTS_CSV PER_SIZE -> runs/register_price.log lines: id, best, final set, placed 48-register length"""
import sys,csv,json; from santa.core import *; from bounds.engine import run
from bounds.families import classify
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');secs=int(sys.argv[1]);S={}
for r in csv.DictReader(open(sys.argv[2])):
    g=json.loads(r['program']);k=r['id']
    if classify(P[k].starts,P[k].targets)[0]=='independent' and len(P[k].targets)>=28 and is_valid(P[k],g): S.setdefault(k,g)
c={}
for k in sorted(S): c.setdefault(len(str(P[k].targets[0])),[]).append(k)
print({d:len(v) for d,v in c.items()})
for z in run([P[k] for v in c.values() for k in v[:int(sys.argv[3])]],secs,(1,),starts=S): print(len(str(P[z['id']].targets[0])),z['id'],'best',len(B[z['id']]),'set without limit',z['set'],'placed in 48',z['len'],z['out'][-80:],flush=True)

"""Control for the planted benchmark: same pipeline (rough start + SECS of engine) on real puzzles. usage: SECS id.."""
import sys,json
from santa.core import *; from bounds.planted import rough; from bounds.engine import run
from concurrent.futures import ThreadPoolExecutor as X
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');secs=int(sys.argv[1])
def go(k):
    p=P[k];st=rough(p);o=run([p],secs,(1,),shi=12,jobs=1,starts={k:st})[0];return dict(kind='real',id=k,best=len(B[k]),rough=len(st),engine=o['len'],set=o['set'],secs=secs)
with X(4) as ex, open('runs/planted.jsonl','a') as f:
    for r in ex.map(go,sys.argv[2:]): print(json.dumps(r),file=f,flush=True); print(r,flush=True)

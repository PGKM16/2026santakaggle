import sys,csv,json; from bounds.engine import run; from santa.core import *
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
R=sorted(csv.DictReader(open('runs/thresholds_small.csv')),key=lambda r:int(r['best']))
i=int(sys.argv[1]);secs=int(sys.argv[2]);R=R[i*7:i*7+7]
out=run([P[r['id']] for r in R],secs,(1,2))
with open('runs/small_opt.csv','a') as f:
    for r in R:
        z=[o for o in out if o['id']==r['id']]; L=[o['len'] for o in z]; print(r['id'],r['best'],'%.1f'%float(r['threshold']),L,[o['set'] for o in z],flush=True); print(r['id'],secs,r['best'],r['threshold'],*[x or '' for x in L],sep=',',file=f)

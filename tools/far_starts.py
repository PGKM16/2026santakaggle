"""Shortest known programs that share few helpers with the bank (public files in data/raw and claude/kaggle-downloads, stored end programs): used for G34. Paths are those of one session."""
import csv,json,sys,hashlib
from pathlib import Path
sys.path[:0]=['.','experiments']
from tie_starts import helpers,progs
from santa.core import read_submission,load_puzzles,replay
csv.field_size_limit(10**9)
S=Path('/tmp/claude-0/s/798955037788/scratchpad');P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
F={r['id']:r for r in csv.DictReader(open('data/bounds.csv'))}
K=[k for k in P if F[k]['family']=='mixed' and P[k].limit<8e17 and 130<=len(B[k])<=179];print(len(K),'mixed low-limit 130-179')
seen=set();O=[]
def add(k,q,src):
  if k not in K or not q: return
  h=(k,json.dumps(q))
  if h in seen: return
  seen.add(h)
  if len(q)>len(B[k])+60: return
  try: replay(P[k],q)
  except Exception: return
  a,b=helpers(P[k],B[k]),helpers(P[k],q);O.append(dict(id=k,len=len(q),bank=len(B[k]),share=round(len(a&b)/len(a),3),src=src,prog=q))
for f in [*Path('data/raw').rglob('*.csv'),*(S/'pub').glob('*.csv')]:
  try:
    for r in csv.DictReader(open(f)):
      if r.get('id') in P and (r.get('program') or '')[:1]=='[': add(r['id'],[list(x) for x in json.loads(r['program'])],str(f))
  except Exception as e: print('skip',f.name,repr(e)[:80])
for f in [*(S/'ends').glob('*'),Path('runs/popjobs.jsonl'),Path('runs/ga_runs.jsonl')]:
  if f.suffix=='.csv':
    for r in csv.DictReader(open(f)): add(r['id'],json.loads(r['program'] or '[]'),str(f))
  else:
    for l in open(f):
      x=json.loads(l)
      for q in ([x['p']] if x.get('p') else progs(x['out']) if isinstance(x.get('out'),str) else [x['prog']] if isinstance(x.get('prog'),list) else []): add(x.get('k') or x.get('id'),q,str(f))
json.dump(O,open('runs/g34_all.json','w'));print(len(O),'valid programs')

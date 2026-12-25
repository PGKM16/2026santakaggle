"""Shortest known program sharing under 10 % of the bank's helpers, for given puzzles, no length limit (else the least-sharing one, marked).
  python3 tools/far_starts_ids.py OUT.json ENDS_DIR DOWNLOADS_DIR ID...   sources: data/raw/**/*.csv, DOWNLOADS_DIR/*.csv, ENDS_DIR/*, runs/popjobs.jsonl, runs/ga_runs.jsonl"""
import csv,json,sys
from pathlib import Path
sys.path[:0]=['.','experiments']
from tie_starts import helpers,progs
from santa.core import read_submission,load_puzzles,replay
csv.field_size_limit(10**9)
out,ends,down=sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]);K=['scored_'+k for k in sys.argv[4:]]
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');C={k:{} for k in K};bad=0
def add(k,q,src):
    global bad
    if k not in C or not q: return
    q=[[x[0],*map(int,x[1:])] for x in q];h=json.dumps(q)
    if h in C[k]: return
    try: replay(P[k],q)
    except Exception: bad+=1; return
    a=helpers(P[k],B[k]);C[k][h]=dict(len=len(q),share=round(len(a&helpers(P[k],q))/max(1,len(a)),3),source=src,prog=q)
for f in sorted([*Path('data/raw').rglob('*.csv'),*down.glob('*.csv')]):
    try:
        for r in csv.DictReader(open(f)):
            if r.get('id') in C and (r.get('program') or '')[:1]=='[': add(r['id'],json.loads(r['program']),str(f))
    except Exception as e: print('skipped',f,repr(e)[:80])
for f in [*sorted(ends.glob('*')),Path('runs/popjobs.jsonl'),Path('runs/ga_runs.jsonl')]:
    if f.suffix=='.csv':
        for r in csv.DictReader(open(f)): add(r['id'],json.loads(r['program'] or '[]'),f.name)
    else:
        for l in open(f):
            x=json.loads(l)
            for q in ([x['p']] if x.get('p') else progs(x['out']) if isinstance(x.get('out'),str) else [x['prog']] if isinstance(x.get('prog'),list) else []): add(x.get('k') or x.get('id'),q,f.name)
O={}
for k in K:
    v=list(C[k].values());far=[x for x in v if x['share']<.1]
    O[k]=min(far,key=lambda x:(x['len'],x['share'])) if far else dict(min(v,key=lambda x:(x['share'],x['len'])),marked='no program under 10 %')
    O[k]['source']=O[k]['source'].removeprefix('data/raw/');O[k]['bank']=len(B[k])
    print(k,'bank',len(B[k]),len(v),'programs,',len(far),'far; chosen',O[k]['len'],O[k]['share'],O[k]['source'],O[k].get('marked',''),'| next far',sorted((x['len'],x['share']) for x in far)[1:4])
json.dump(O,open(out,'w'));print('invalid',bad)

import json,sys,csv,subprocess
sys.path[:0]=['/home/user/2026santakaggle','/home/user/2026santakaggle/experiments']
from pathlib import Path
from collections import defaultdict,Counter
from tie_starts import helpers,progs
import santa.core as c
P=c.load_puzzles('data/puzzles.csv');J=[]
for f in('178','183'): J+=json.load(open(f'data/tie{f}_jobs.json'))
J+=json.load(open('data/k20_ties_jobs.json'))
want={(j['id'],json.dumps(j['prog'])):j for j in J};src=defaultdict(set)
S=Path('/tmp/claude-0/s/333061156205/scratchpad/ends')
date={}
for h in subprocess.run("git log --all --format='%h %ct' -- data/best.csv",shell=True,capture_output=True,text=True).stdout.split('\n'):
    if h: a,t=h.split();date[a]=int(t)
import datetime
for f in (S/'hist').glob('*.csv'):
    try:q=c.read_submission(f)
    except Exception:continue
    n=f.stem; n='best.csv history' if n in date else n
    for k,p in q.items():
        if (k,json.dumps(p)) in want: src[k,json.dumps(p)].add((n,datetime.datetime.utcfromtimestamp(date[f.stem]).strftime('%d %H:%M') if f.stem in date else ''))
for f in [x for x in S.iterdir() if x.is_file()]+[Path('runs/popjobs.jsonl')]:
    if f.suffix=='.csv': R=[(x['id'],[json.loads(x['program'] or '[]')],x) for x in csv.DictReader(open(f))]
    else:
        R=[]
        for l in open(f):
            x=json.loads(l);R.append((x.get('k') or x['id'],[x['p']] if x.get('p') else list(progs(x['out'])) if x.get('out') else [],x))
    for k,qs,x in R:
        for p in qs:
            if (k,json.dumps(p)) in want: src[k,json.dumps(p)].add((f.stem,f"start {x.get('start')} secs {x.get('secs')} shi {(x.get('cfg') or {}).get('shi') if isinstance(x.get('cfg'),dict) else x.get('shi',x.get('cfg'))}"))
for key,j in sorted(want.items(),key=lambda t:t[1]['share']):
    s=src[key];o=[x for x in s if x[0]!='best.csv history'];h=sorted(x[1] for x in s if x[0]=='best.csv history')
    print(j['id'][-4:],len(j['prog'])-j.get('bank',len(j['prog'])),j['share'],'| hist',h[:1],h[-1:],len(h),'|',o[:3])

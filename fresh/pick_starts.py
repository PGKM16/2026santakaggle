import csv,json,sys,subprocess,re
from collections import Counter
from pathlib import Path
csv.field_size_limit(10**9);S=sys.argv[1]
sys.path[:0]=['.','experiments']
from santa.core import load_puzzles,read_submission,replay
from tie_starts import helpers,progs
P=load_puzzles('data/puzzles.csv');B=read_submission(S+'/best_new.csv');R={r['id']:r for r in csv.DictReader(open(S+'/bounds_t.csv'))}
print('bank',sum(map(len,B.values())),Counter(r['family'] for r in R.values()))
C={}
isp=lambda v:isinstance(v,list) and v and all(isinstance(x,list) and len(x)==4 and x[0] in ('+','-','*','/') for x in v)
def add(k,q,src):
    if k not in P: k='scored_'+str(k)[-4:]
    if k in P and len(q)<=len(B[k])+3: C.setdefault((k,json.dumps(q)),set()).add(src)
def walk(x,k,src):
    if isp(x):
        if k: add(k,x,src)
    elif isinstance(x,dict):
        k=x.get('k') or x.get('id') or x.get('puzzle') or k
        for a,v in x.items(): walk(v,a if re.fullmatch(r'scored_\d{4}',str(a)) else k,src)
    elif isinstance(x,list):
        for v in x: walk(v,k,src)
    elif isinstance(x,str) and k:
        if '\n' in x and ('R ' in x):
            for q in progs(x): add(k,q,src)
        elif x.startswith('[['):
            try: walk(json.loads(x),k,src)
            except ValueError: pass
def text(name,t,src):
    if name.endswith('.csv'):
        for r in csv.DictReader(t.splitlines()):
            i=r.get('id') or r.get('k')
            for v in r.values():
                if isinstance(v,str) and v.startswith('[['): walk(v,i,src)
    else:
        try: walk(json.loads(t),None,src)
        except ValueError:
            for l in t.splitlines():
                try: walk(json.loads(l),None,src)
                except ValueError: pass
bad=0
for l in open(S+'/blobs.txt'):
    h,n=l.split()
    if n.endswith(('.gz','.zip')): continue
    try: text(n,subprocess.run(['git','cat-file','blob',h],capture_output=True).stdout.decode('utf8','replace'),n)
    except Exception as e: bad+=1;print('skip',n,repr(e)[:80])
for f in ['data/raw/santa-2026-slow-cooling-engine-and-programs/submission.csv','data/raw/santa-2026-slow-cooling-engine-and-programs/starts.csv','runs/popjobs.jsonl']: text(f,Path(f).read_text(),f)
print(len(C),'candidate programs')
out={}
for (k,s),src in C.items():
    q=json.loads(s);r=R[k]
    try: n=replay(P[k],q)
    except (ValueError,TypeError,IndexError): continue
    hb=helpers(P[k],B[k]);sh=len(helpers(P[k],q)&hb)/max(1,len(hb))
    out.setdefault(k,[]).append((n-len(B[k]),round(sh,3),q,sorted(src)[:3]))
json.dump(out,open(S+'/cands.json','w'))
ex={'scored_'+x for x in '0673 0290 0238 0843 0140 0415 0194 0530 0353 0407 0934 0849 0291 0739 0045 0105 0903 0782 0692 0756 0275 0734 0458'.split()}
L=[]
for k,v in out.items():
    if R[k]['family']!='mixed' or len(B[k])<120 or k in ex or P[k].limit>=8e17: continue
    ratio=len(B[k])/float(R[k]['random_thr']);c=[x for x in v if x[0] in (2,3)]
    if c:
        m=min(c,key=lambda x:(x[1]>=.1,x[0],x[1])) ; L.append((ratio,k,m,min((x[1] for x in v if x[0] in(0,1)),default=None)))
L.sort(reverse=True)
print(sum(1 for k in out if R[k]['family']=='mixed'),'mixed with any; eligible with +2/+3:',len(L))
for t in (.1,.15): print(t,sum(x[2][1]<t for x in L))
for r,k,m,tie in L:
    if m[1]<.2: print(k[-4:],round(r,3),'bank',len(B[k]),'+%d'%m[0],'share',m[1],'tie01 share',tie,m[3])

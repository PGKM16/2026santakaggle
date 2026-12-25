"""Summary of a fetched Kaggle run: start, end, best final set, bank; wrong (rough) starts are left out of the count.  python3 tools/kaggle_report.py NAME"""
import json,csv,re,sys
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
csv.field_size_limit(1<<30);n=sys.argv[1]
S={r["id"] for r in csv.DictReader(open("data/raw/slow-cooling/starts.csv"))}
B=read_submission("data/best.csv");R={r["id"]:r for r in csv.DictReader(open("data/bounds.csv"))}
D=[]
for r in map(json.loads,open(f"runs/kaggle/{n}/out/results.jsonl")):
  i=r["id"];m=re.search(r"start (\d+) end (\d+)",r["log"]);e=re.search(r"ends ([\d ]+)",r["log"]);s=int(m[1]);D.append((round(s/float(R[i]["random_thr"]),3),i[-4:],s,int(m[2]),min(map(int,e[1].split())) if e else None,len(B[i]),"rough" if i in S and s>1.05*len(B[i]) else ""))
for d in sorted(D,reverse=True): print(*d,"WIN" if d[3]<d[2] and not d[6] else "")
V=[d for d in D if not d[6]];print("valid",len(V),"wins",sum(d[3]<d[2] for d in V),"instr",sum(max(0,d[2]-d[3]) for d in V),"of",len(D))

"""Exp 14b: from how many shared values (fanout >= 2) is each independent target assembled, walking down through
its private values? usage: python experiments/share_arity.py
"""
import sys, csv, collections
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P=load_puzzles('data/puzzles.csv'); B=read_submission('data/best.csv')
FAM={r['id']:r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}
ar=collections.Counter(); first=collections.Counter(); n=0
for k,p in P.items():
    if FAM.get(k)!='independent' or len(p.targets)<28: continue
    rec=needed_recipes(p,recipes_of(p,B[k])); S=set(p.starts); T=set(p.targets)-S
    serves=collections.Counter()
    for t in T:
        st,seen=[t],set()
        while st:
            v=st.pop()
            if v in seen or v in S: continue
            seen.add(v); _,a,b=rec[v]; st+=[a,b]
        serves.update(seen-{t})
    for t in T:
        # walk down through private (fanout<=1) values until hitting shared values or starts: the "frontier" of t
        fr=set(); st=[t]; priv=0
        while st:
            v=st.pop()
            if v in S: fr.add(('start',v)); continue
            if v!=t and serves[v]>=2: fr.add(('shared',v)); continue
            if v!=t: priv+=1
            _,a,b=rec[v]; st+=[a,b]
        ns=sum(1 for x in fr if x[0]=='shared'); n+=1
        ar[(min(ns,6),min(priv,4))]+=1
print(n,'targets; (number of distinct shared values a target is assembled from, private ops) -> count')
by=collections.Counter()
for (ns,pv),c in ar.items(): by[ns]+=c
print(' shared-value arity:', sorted(by.items()))
print(' top combos:', ar.most_common(10))

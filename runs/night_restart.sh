#!/bin/bash
# Restart the overnight runs after a worker restart: merge saved programs, then run only the puzzles not yet in the result files.
cd /home/user/2026santakaggle
python3 -m tools.merge_side $(ls runs/pool_allw.jsonl 2>/dev/null) runs/pool_bank.jsonl runs/drift_cone_tk.jsonl runs/drift_cone_nontk.jsonl $(ls runs/drift_cone_tk_s*.jsonl 2>/dev/null)
python3 - <<'P'
import json
def done(f):
    try: return {json.loads(l)['k'] for l in open(f)}
    except FileNotFoundError: return set()
pd = done('runs/pool_bank.jsonl'); dd = done('runs/drift_cone_nontk.jsonl')
pool = [k for k in open('runs/pc_bank.txt').read().strip().split(',') if k not in pd]
drift = [k for k in open('runs/c5_nontk.txt').read().strip().split(',') if k not in dd]
for name, L in (('pool', pool), ('drift', drift)):
    h = (len(L) + 1) // 2
    open(f'runs/rs_{name}_a.txt', 'w').write(','.join(L[:h])); open(f'runs/rs_{name}_b.txt', 'w').write(','.join(L[h:]))
print('left: pool', len(pool), 'drift', len(drift))
tk = open('runs/ref/tk_ids.txt').read().strip().split(',')
for sd, L in ((2, tk), (3, tk[::-1])):
    d = done(f'runs/drift_cone_tk_s{sd}.jsonl'); open(f'runs/rs_tk_s{sd}.txt', 'w').write(','.join(k for k in L if k not in d))
P
t=$(date +%H%M)
for s in a b; do
  [ -s runs/rs_pool_$s.txt ] && nohup python3 experiments/pool_cone.py data/best.csv runs/rs_pool_$s.txt runs/pool_bank.jsonl --jobs 1 --rounds 2 --rep 60 --tag rs$t$s > runs/pool_rs_${t}_$s.log 2>&1 &
  [ -s runs/rs_drift_$s.txt ] && nohup python3 experiments/drift_cone.py data/best.csv runs/rs_drift_$s.txt runs/drift_cone_nontk.jsonl --rounds 6 --drift 10 --fmin 5 --h5 0 --jobs 1 --merge > runs/drift_rs_${t}_$s.log 2>&1 &
done
for sd in 2 3; do [ -s runs/rs_tk_s$sd.txt ] && nohup python3 experiments/drift_cone.py data/best.csv runs/rs_tk_s$sd.txt runs/drift_cone_tk_s$sd.jsonl --rounds 6 --drift 10 --fmin 5 --h5 0 --jobs 1 --seed $sd --merge > runs/drift_tk_s${sd}_$t.log 2>&1 & done
sleep 1; ps -eo pid,args | grep -E "pool_cone|drift_cone" | grep -v grep | cut -c1-90

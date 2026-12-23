#!/bin/bash
# Resume the E30 batched pool run on the puzzles of runs/pc_bank.txt not yet in runs/pool_batch.jsonl (after a machine restart).
cd "$(dirname "$0")/.."
pgrep -f "experiments/pool_cone.py.*pool_batch.jsonl" >/dev/null && { echo running; exit 0; }
python3 - <<'P'
import json, os
done = {json.loads(l)['k'] for l in open('runs/pool_batch.jsonl')} if os.path.exists('runs/pool_batch.jsonl') else set()
rest = [k for k in open('runs/pc_bank.txt').read().strip().split(',') if k not in done]
open('runs/pc_bank_rest.txt', 'w').write(','.join(rest)); print('remaining', len(rest))
P
[ -s runs/pc_bank_rest.txt ] || { echo finished; exit 0; }
nohup python3 experiments/pool_cone.py data/best.csv runs/pc_bank_rest.txt runs/pool_batch.jsonl --jobs 4 --rounds 2 --rep 90 --all_w 1 --batch 100 --tag bat$(date +%H%M) >> runs/pool_batch2.log 2>&1 &
echo restarted

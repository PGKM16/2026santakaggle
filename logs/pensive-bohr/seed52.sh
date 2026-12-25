#!/bin/bash
# P34: share D, long mixed 180-219, seed 52, 6000 s, q8, after M7 step (b).
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
while pgrep -f "gc_arms.py data/raw/fleongg m7b" >/dev/null; do sleep 30; done
for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
echo "=== seed52 start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/seed52.json 4; echo "=== seed52 end $(date -u +%H:%M)"

#!/bin/bash
# P31: seed 36, 12 mixed 90-159 ratio 1.13-1.15, 1300 s.
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
echo "=== seed36 start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/seed36.json 12; echo "=== seed36 end $(date -u +%H:%M)"

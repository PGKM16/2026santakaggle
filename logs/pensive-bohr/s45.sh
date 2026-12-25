#!/bin/bash
# P33: share of adoring-maxwell exp 45 (structured, ratio >= 1.05), seed 3, 2300 s, q8.
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
echo "=== s45 start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/s45.json 12; echo "=== s45 end $(date -u +%H:%M)"

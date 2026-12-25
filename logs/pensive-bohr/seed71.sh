#!/bin/bash
# P35: second seed on 0788 0944 0403 0208, seed 63, 6000 s, q8.
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
echo "=== seed71 start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/seed71.json 4; echo "=== seed71 end $(date -u +%H:%M)"

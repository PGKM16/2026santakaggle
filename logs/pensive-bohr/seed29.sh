#!/bin/bash
# P31: seed 29, 13 mixed puzzles 180-219 (coordination share), 2000 s each, after seed-26 batch 2.
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
while pgrep -f "popscreen.py jobs runs/kjobs/seed26.json" >/dev/null; do sleep 30; done
for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
echo "=== seed29 start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/seed29.json 13; echo "=== seed29 end $(date -u +%H:%M)"

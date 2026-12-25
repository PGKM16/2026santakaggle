#!/bin/bash
# P30 driver: 3 batches of 20 (positions 41-60, 1-20, 21-40), bank refreshed from all branches before each.
cd /home/user/2026santakaggle; S=/tmp/claude-0/s/915814055361/scratchpad/banks
for b in 1 2 3; do
  for r in $(git ls-remote origin 'refs/heads/claude/*' | awk '{print $2}' | sed 's#refs/heads/##'); do
    git fetch -q origin $r 2>/dev/null && git show FETCH_HEAD:data/best.csv > $S/$(echo $r|tr / _).csv 2>/dev/null; done
  python3 -m tools.frontier merge --puzzles data/puzzles.csv --out data/best.csv data/best.csv $S/*.csv | tail -1
  echo "=== batch $b start $(date -u +%H:%M)"; python3 experiments/popscreen.py jobs runs/kjobs/seed26.json 20; echo "=== batch $b end $(date -u +%H:%M)"
done

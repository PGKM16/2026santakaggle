#!/bin/bash
# repeat of rb=0.85 against rb=0.5 with bin/gcpop: seeds 200-215 in turns of 4, the arm that goes first alternates; commit after every turn
cd "$(dirname "$0")/.."; ids=0281,0318,0481,0765; n=0
for s in 200-203 204-207 208-211 212-215; do
  arms="p85 p50"; [ $((n % 2)) = 1 ] && arms="p50 p85"; n=$((n + 1))
  for a in $arms; do python3 moves/bench.py run --ids $ids --seeds $s --arm $a --exe bin/gcpop --cfg "rb=0.${a#p}"; done
  git add moves/runs.jsonl; git commit -qm "rb=0.85 repeat: seeds $s

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT"; git push -q origin claude/independent-puzzles
done
python3 moves/arms.py --new p50 p85

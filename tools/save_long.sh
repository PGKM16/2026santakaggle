#!/bin/bash
# Commits and pushes the states of running long coolings (runs/long/*_SEED.ck) every 50 minutes: bash tools/save_long.sh SEED [ROUNDS=2]
cd "$(dirname "$0")/.." || exit 1
for n in $(seq "${2:-2}"); do sleep 3000
  for f in runs/long/*_"$1".ck runs/long/*_"$1".ck.prog runs/long/*_"$1".start; do [ -f "$f" ] && cp "$f" data/long/; done
  git add -f data/long && git commit -q -m "States of the long coolings, seed $1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT" -- data/long && git push -q origin claude/independent-puzzles && echo "saved $(date -u +%H:%M)"
done

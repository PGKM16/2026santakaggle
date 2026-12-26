#!/bin/bash
# One piece of under 2 h of the long coolings, with saves on the way and at the end: bash tools/long_piece.sh JOBS SEED
cd "$(dirname "$0")/.." || exit 1
bash tools/save_long.sh "$2" 2 & S=$!
python3 experiments/long_run.py go "$1" 6900; wait $S
git add -f data/long data/best.csv; git commit -qm "States of the long coolings, seed $2, end of a piece

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT"; git push -q origin claude/independent-puzzles; git status -sb; date -u

#!/bin/bash
# Exp 38: repeated passes of drift + pooled cone rebuild. Safe to restart: finished puzzles of a pass are skipped, wins are already in data/best.csv.
# usage: experiments/exp38.sh SECONDS PASSES...     e.g. experiments/exp38.sh 6700 1 2 3   (run in the repo root)
S=$SECONDS; T=$1; shift
for sd in "$@"; do L=$((T-(SECONDS-S))); [ $L -lt 120 ] && break; echo "== pass $sd"
  python3 -u experiments/pool_cone.py data/best.csv runs/dp_ids.txt runs/dp38.jsonl --drift 5 --rounds 1 --rep 60 --jobs 4 --seed $sd --tag dp$sd --limit $L; date -u; done

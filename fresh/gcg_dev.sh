#!/bin/bash
# gcg_dev.sh SECS SEEDS : plain gcg, P29 settings, on the development starts
S=/tmp/claude-0/s/086037040741/scratchpad; cd $S/bohr
python3 experiments/gc_arms.py data/raw/fleongg dev$1 $1 "base=" --bench $S/w/dev2.csv --startfile $S/w/dev2_starts.csv --starts 1 --seeds $2 --base "deep=1 h=1 M=200 shi=10 slo=0.1 shr=0.03"

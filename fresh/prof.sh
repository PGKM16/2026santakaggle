#!/bin/bash
# prof.sh ID [args]: poor man's sampling profile (4 processes x 45 samples)
S=/tmp/claude-0/s/086037040741/scratchpad/w; id=$1; shift; g++ -O3 -march=native -std=c++20 -g -fno-omit-frame-pointer -w -o $S/triad_g triad.cpp
for j in 1 2 3 4; do ( $S/triad_g --puzzles $S/puzzles.csv --id $id --secs 100 --seed $j "$@" >/dev/null & p=$!; sleep 4; for i in $(seq 40); do gdb -p $p -batch -ex 'bt 6' 2>/dev/null | grep '^#' | sed 's/0x[0-9a-f]* in //; s/^#[0-9]* *//; s/(.*) at triad.cpp//; s/(.*) at .*//; s/ *$//' | grep -v 'immintrin\|^_mm' | head -3 | paste -sd' '; done; kill $p ) > $S/pr.$j & done; wait 2>/dev/null
cat $S/pr.[1-4] | sed 's/:[0-9]*//g' | sort | uniq -c | sort -rn | head -${N:-14}; echo ---; cat $S/pr.[1-4] | awk '{print $1}' | sort | uniq -c | sort -rn | head -16

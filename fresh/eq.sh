#!/bin/bash
# eq.sh ID START SECS args : constant-temperature run; prints set size minus mean spares, 10 samples, and helpers kept
S=/tmp/claude-0/s/086037040741/scratchpad/w; id=$1; st=$2; s=$3; shift 3
echo "$st $* : $(${BIN:-./triad} --puzzles $S/puzzles.csv --id $id --start $S/$st.json --secs $s --seed ${SEED:-1} --pmul .1 --huf 1 --pcone 1 --d1 0 --d2 1 --d3 .1 --cprobe 5000 --pa .3 --pk .2 --phs .1 "$@" -v 2>&1 | grep ' set ' | awk '{for(i=1;i<=NF;i++){if($i=="kept")k=$(i+1); if($i=="set")s=$(i+1); if($i=="best")b=$(i+1)} if(NR%2==0) printf "%s ",s} END{print " kept",k," best",b}')"

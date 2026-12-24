#!/bin/bash
# recall.sh args : take private chains out of gcg's solutions and count how often the repair routines find a valid repair
S=/tmp/claude-0/s/086037040741/scratchpad/w; for i in 0740 0549 0973 0045 0201; do ./triad --puzzles $S/puzzles.csv --id scored_$i --start $S/gcg_scored_$i.json --selftest 5 "$@" 2>/dev/null; done | awk '{k=$1" "$2; t[k]+=$4; r[k]+=$6;s[k]+=$8;m[k]+=$10;x[k]+=$14} END{for(k in t) print k,"tried",t[k],"redundant",r[k],"shorter",s[k],"same",m[k],"missed",x[k]}' | sort

#!/bin/bash
# run.sh ID SECS [engine args]: one verbose run, short summary
S=/tmp/claude-0/s/086037040741/scratchpad/w; id=$1; s=$2; shift 2
timeout $((s+30)) ${BIN:-./triad} --puzzles $S/puzzles.csv --id $id --secs $s -v "$@" 2>&1 | cut -c1-${W:-150} | awk 'NR%6==1||/"id|cHUB|cEXP|cINS|cone|chain|corr|abort|cap|inco|addre/'
[ ${PIPESTATUS[0]} = 0 ] || echo FAILED

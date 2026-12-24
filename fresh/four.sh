#!/bin/bash
# four.sh ID SECS: reads up to 4 argument lines from stdin, runs them side by side
S=/tmp/claude-0/s/086037040741/scratchpad/w; n=0; while read -r a; do n=$((n+1)); (echo "== $a"; "$(dirname $0)"/run.sh $1 $2 $a) > $S/q$$.$n & done; wait; cat $S/q$$.*; rm $S/q$$.*

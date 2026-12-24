#!/bin/bash
# sweep.sh ID SECS SEEDS < lines of args : final set sizes per line, 4 runs at once
S=/tmp/claude-0/s/086037040741/scratchpad/w; H=$(cd $(dirname $0); pwd); cp $H/triad $S/triad_sw$$; id=$1; s=$2; T=$S/sw$$; mkdir -p $T; n=0
while read -r a; do n=$((n+1)); echo "$a" > $T/$n.arg; for sd in $3; do echo "$n $sd"; done; done > $T/jobs
xargs -P4 -L1 sh -c "$S/triad_sw$$ --puzzles $S/puzzles.csv --id $id --secs $s --start $S/ds_$id.json --seed \$1 \$(cat $T/\$0.arg) > $T/\$0.\$1.out 2>&1" < $T/jobs
for f in $(ls $T/*.arg | sort -t/ -k9 -V); do k=$(basename $f .arg); echo "$(cat $T/$k.*.out | grep -o '"set":[0-9]*' | cut -d: -f2 | tr '\n' ' ' | awk '{t=0;for(i=1;i<=NF;i++)t+=$i; printf "%6.1f  [%s]",t/NF,$0}') $(cat $f)"; done; rm -rf $T $S/triad_sw$$

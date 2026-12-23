#!/bin/bash
# usage: after_pid.sh PID CMD...   waits until process PID ends, then runs CMD (in this shell)
p=$1; shift; while kill -0 "$p" 2>/dev/null; do sleep 30; done; eval "$@"

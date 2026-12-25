#!/bin/bash
cd /home/user/2026santakaggle
echo "=== seed94 start $(date -u +%H:%M) (no merge)"; python3 experiments/popscreen.py jobs runs/kjobs/seed94.json 4; echo "=== seed94 end $(date -u +%H:%M)"

"""Write puzzles as plain text for fo: one file per puzzle: limit / starts / targets."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from santa.core import load_puzzles
P = load_puzzles(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
for pid, p in P.items():
    with open(f"{out}/{pid}.txt", "w") as f:
        f.write(f"{p.limit}\n{' '.join(map(str,p.starts))}\n{' '.join(map(str,p.targets))}\n")

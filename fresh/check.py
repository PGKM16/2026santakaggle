"""check.py puzzles.csv id prog.txt -> replay length (raises if invalid)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from santa.core import load_puzzles, replay
P = load_puzzles(sys.argv[1]); p = P[sys.argv[2]]
prog = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in open(sys.argv[3]) if l.strip()]
print(replay(p, prog))

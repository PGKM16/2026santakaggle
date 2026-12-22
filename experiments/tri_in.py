"""Write engine input for puzzles: python experiments/tri_in.py id,id,... [bank.csv]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission
from tools.run_engine import encode
P = load_puzzles('data/puzzles.csv'); B = read_submission(sys.argv[2] if len(sys.argv) > 2 else 'data/best.csv')
for k in sys.argv[1].split(','): sys.stdout.write(encode(P[k], B[k]))

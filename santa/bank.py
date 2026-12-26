"""Write one better program into data/best.csv on a machine that holds only some puzzle rows. write_submission of santa.core writes only the puzzles it is given and would drop all others."""
import csv, json, os
from pathlib import Path
from santa.core import replay
def save_program(path, puzzle, pid, prog):
    csv.field_size_limit(10**9); n = replay(puzzle, prog); assert n == len(prog); L = Path(path).read_bytes().decode('utf-8').split('\r\n'); I = [i for i, l in enumerate(L) if l.startswith(pid + ',')]; assert len(I) == 1, (pid, len(I))
    old = len(json.loads(next(csv.reader([L[I[0]]]))[1])); assert n < old, (pid, old, n); L[I[0]] = f'{pid},"{json.dumps(prog, separators=(",", ":")).replace(chr(34), chr(34) * 2)}"'; t = f'{path}.tmp'; Path(t).write_bytes('\r\n'.join(L).encode('utf-8')); os.replace(t, path)

"""Adds an order by size to grow/grow.py of claude/relay-runs (for puzzles where no targets stand out as unstructured): with GROW_ORDER=size the smallest quarter of the targets is solved first,
then the next 4 larger ones join at each stage, the same group for all tries. Without the variable nothing changes.   python3 tools/patch_grow_size.py CHECKOUT"""
import sys
from pathlib import Path
f = Path(sys.argv[1]) / 'grow/grow.py'; s = f.read_text()
if 'GROW_ORDER' not in s:
    for a, b in (("q = int(g('q', 4));", "SZ = os.environ.get('GROW_ORDER') == 'size'\nif SZ: t.sort(); cur, rand = t[:len(t) // 4], t[len(t) // 4:]\nq = int(g('q', 4));"),
                 ("G = [G[0]] * nr if g('same', 0) else G;", "G = [cur + rand[:q]] * nr if SZ else [G[0]] * nr if g('same', 0) else G;")):
        assert s.count(a) == 1, a; s = s.replace(a, b)
    f.write_text(s)
print('grow.py knows GROW_ORDER')

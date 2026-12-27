"""Builds bin/gcgate = gcpop + option gl=<share> (default 1 = off, same run as gcpop): while hot, a new non-target value of 9 or more digits (>= 10^8) is only added with
probability gl; full acceptance returns linearly between s = 1 and s = 0.5, like the engine's own gate g= for 15-28 bit values. Idea: exp 72, docs in PLAN.md
("What the public improvements look like"): the unrelated public programs hold more shared 4-8 digit values and fewer large ones. Rebuild moves are not restricted.
usage: python3 tools/build_gate.py      (needs runs/gcpop_src from tools/build_drift.py)"""
import shutil, subprocess
from pathlib import Path
src = Path('runs/gcpop_src'); dst = Path('runs/gcgate_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a[:60], s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gcg.cpp', '    bool addOne() { PFS(18, "addOne");', '    double glHot = 1, glNow = 1; ll nGl = 0;\n    bool addOne() { PFS(18, "addOne");')
sub('gcg.cpp', '        int s = addFull(w);\n        double pm = -1', '        if (glNow < 1 && w >= 100000000ULL && rng.u() >= glNow) { nGl++; return false; }\n        int s = addFull(w);\n        double pm = -1')
sub('gcg.cpp', '                if (shrShare > 0) { if (s >= shrS)', '                glNow = glHot >= 1 || s <= 0.5 ? 1 : s >= 1 ? glHot : glHot + (1 - glHot) * (1 - s) * 2;\n                if (shrShare > 0) { if (s >= shrS)')
sub('gc_inc.h', 'oDeep = (int)c.get("deep", 0);', 'glHot = c.get("gl", 1); oDeep = (int)c.get("deep", 0);')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcgate'], check=True); print('built gcgate')

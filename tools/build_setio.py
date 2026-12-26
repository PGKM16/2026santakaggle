"""bin/gcset = bin/gcpopf (tools/build_popfix.py) that can start from and hand back value sets instead of programs: python3 tools/build_setio.py
env GC_INSET=<file>: start values, one line of numbers (must be derivable from the starts and hold all targets); replaces the program of the job.   env GC_OUTSET=<file>: final pruned set of every copy, one line each.
Without the two variables nothing changes."""
import shutil, subprocess
from pathlib import Path
s0 = Path('runs/gcpopf_src'); d = Path('runs/gcset_src'); assert s0.exists(), 'run tools/build_popfix.py first'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(s0, d)
def sub(f, a, b): s = (d / f).read_text(); assert s.count(a) == 1, a; (d / f).write_text(s.replace(a, b))
sub('gcg.cpp', '        if (!w->loadSet(S)) { printf("bad', '        if (const char* fn = getenv("GC_INSET")) { S.clear(); ifstream f(fn); u64 v; while (f >> v) S.push_back(v); }\n        if (!w->loadSet(S)) { printf("bad')
sub('gc_inc.h', 'endCycle(); c[i] = ends.back(); t0 += clk() - te; }', 'endCycle(); c[i] = ends.back(); if (const char* fn = getenv("GC_OUTSET")) { ofstream f(fn, ios::app); for (u64 v : curSetOrdered()) f << v << " "; f << "\\n"; } t0 += clk() - te; }')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(d / 'gcg.cpp'), '-o', 'bin/gcset'], check=True); print('built bin/gcset')

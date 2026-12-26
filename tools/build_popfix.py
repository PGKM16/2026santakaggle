"""gcpop with one repair of its time plan (exp M28): python3 tools/build_popfix.py -> bin/gcpopf (source runs/gcpopf_src, from runs/gcpop_src)
In the last of the 24 cooling steps runPop() also fits every finished copy into 48 registers (endCycle, 1 s and more per copy for large sets) and takes that time from the cooling of the copies still waiting.
Short runs of large sets (300 s, 190+ values) get a remaining time below zero; coolLoop() then never reaches its end (fr = elapsed / T stays negative) and heats up for ever.
Repair: the fitting does not count as cooling time, and a step never gets less than 0.05 s. Nothing else changes; runs take up to about 10 s longer."""
import shutil, subprocess
from pathlib import Path
d = Path('runs/gcpopf_src'); shutil.rmtree(d, ignore_errors=True); shutil.copytree('runs/gcpop_src', d); f = d / 'gc_inc.h'; s = f.read_text()
for a, b in (('T = left / ((ppSeg - g) * n - i); loadSet(S[i]);', 'T = max(0.05, left / ((ppSeg - g) * n - i)); loadSet(S[i]);'), ('if (g + 1 == ppSeg) { endCycle(); c[i] = ends.back(); }', 'if (g + 1 == ppSeg) { double te = clk(); endCycle(); c[i] = ends.back(); t0 += clk() - te; }')):
    assert s.count(a) == 1, a; s = s.replace(a, b)
f.write_text(s); subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(d / 'gcg.cpp'), '-o', 'bin/gcpopf'], check=True); print('built bin/gcpopf')

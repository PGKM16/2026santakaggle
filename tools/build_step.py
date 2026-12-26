"""Builds bin/gcstep = bin/gcrban (needs runs/gcban_src) with one correction: in the population cooling the placing at the end of the last step no longer takes its time from the copies still to come.
Without it the budget of the last step can run out on long numbers; the cooling loop then gets a negative time and never ends."""
import shutil, subprocess
from pathlib import Path
S, D = Path('runs/gcban_src'), Path('runs/gcstep_src'); shutil.rmtree(D, ignore_errors=True); shutil.copytree(S, D)
f = D / 'gc_inc.h'; s = f.read_text()
for a, b in (('if (g + 1 == ppSeg) { endCycle(); c[i] = ends.back();', 'if (g + 1 == ppSeg) { double te = clk(); endCycle(); te = clk() - te; t0 += te; stepT += te; c[i] = ends.back();'),
             ('T = left / ((ppSeg - g) * n - i);', 'T = max(1e-3, left / ((ppSeg - g) * n - i));'),
             ('    void runPop(double secs) {', '    double stepT = 0;\n    void runPop(double secs) {'),
             ('        vector<u64> keepS = curSetOrdered(); vector<int> o(n);', '        printf("  LAST placing %.1f s\\n", stepT); vector<u64> keepS = curSetOrdered(); vector<int> o(n);')):
    assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
f.write_text(s)
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(D / 'gcg.cpp'), '-o', 'bin/gcstep'], check=True); print('built gcstep')

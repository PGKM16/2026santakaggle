"""Builds bin/gcwarp = gcpop + warped time for plan=7 (options wa=, wb=; default off = gcpop). Idea and code of the schedule: tools/build_moves.py on
claude/independent-puzzles. The same temperature steps, but wa of the time above s = 5, wb from 5 to 1, the rest below 1.
usage: python3 tools/build_warp.py      (needs runs/gcpop_src from tools/build_drift.py)"""
import shutil, subprocess
from pathlib import Path
src = Path('runs/gcpop_src'); dst = Path('runs/gcwarp_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a[:60], s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runPop(double secs) {', '''    double wA = 0, wB = 0;
    vector<double> stepShare(double r) { vector<double> w(ppSeg, 1.0 / ppSeg); if (wB <= 0) return w; const double lt[4] = {log(shi), log(5.0), 0, log(slo)}, sh[3] = {wA, wB, 1 - wA - wB};
        for (int g = 0; g < ppSeg; g++) { double a = log(shi * pow(r, g)), b = a + log(r); w[g] = 0; for (int q = 0; q < 3; q++) w[g] += sh[q] * max(0.0, min(a, lt[q]) - max(b, lt[q + 1])) / (lt[q] - lt[q + 1]); } return w; }
    void runPop(double secs) {''')
sub('gc_inc.h', 'double r = pow(slo / shi, 1.0 / ppSeg), t0 = clk();', 'double r = pow(slo / shi, 1.0 / ppSeg), t0 = clk(); const vector<double> wt = stepShare(r); vector<double> rest(ppSeg + 1, 0); for (int g = ppSeg; g-- > 0;) rest[g] = rest[g + 1] + wt[g]; if (wB > 0) { printf("  TIME share per step"); for (double x : wt) printf(" %.3f", x); printf("\\n"); }')
sub('gc_inc.h', 'T = left / ((ppSeg - g) * n - i);', 'T = left * wt[g] / (wt[g] * (n - i) + rest[g + 1] * n);')
sub('gc_inc.h', 'oDeep = (int)c.get("deep", 0);', 'wA = c.get("wa", 0); wB = c.get("wb", 0); oDeep = (int)c.get("deep", 0);')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcwarp'], check=True); print('built gcwarp')

"""Builds bin/gga: fleongg's slow-cooling engine (Apache 2.0, not committed) + src/ga_inc.h (plan=6, genetic algorithm).
usage: python tools/build_ga.py ENGINE_DIR"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path('runs/gga_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst); shutil.copy('src/ga_inc.h', dst)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runGC(double secs) {\n        if (plan) {', '#include "ga_inc.h"\n    void runGC(double secs) {\n        if (plan == 6) { runGA(secs); return; }\n        if (plan) {')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); gaN = (int)c.get("N", 1); gaK = (int)c.get("gk", 40); gaXs = c.get("xs", 0); gaXp = c.get("xp", 0); gaIn = c.get("init", 0); gaBr = c.get("br", 0); gaMax = (int)c.get("gmax", 250); gaXg = c.get("xg", 0); gaXt = c.get("xt", 0.15); gaXh = c.get("xh", 2); gaGp = c.get("gp", 0); gaPl = c.get("pl", 0.3); gaBt = c.get("bt", 1); gaMut = c.get("mut", 1); gaSl = c.get("gsl", 3);')
sub('gcg.cpp', 'syncPairs(); if (pt.cand.empty() || !canAdd()) return false;\n        u64 w = pt.cand[rng(pt.cand.size())];', 'syncPairs(); if (pt.cand.empty() || !canAdd()) return false;\n        u64 w = 0; if (gaU) { for (int q = 0; q < 64; q++) { w = (*gaU)[rng(gaU->size())]; if (look(w) < 0) break; } } else w = gaP > 0 && rng.u() < gaP ? gaPool[rng(gaPool.size())] : pt.cand[rng(pt.cand.size())];')
sub('gcg.cpp', 'vector<Ins> endProg = w->bestProg; if (', 'vector<Ins> endProg = w->bestProg; if (w->plan == 6 && endProg.empty()) endProg = J.prog; if (')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', sys.argv[2] if len(sys.argv) > 2 else 'bin/gga'], check=True); print('built')

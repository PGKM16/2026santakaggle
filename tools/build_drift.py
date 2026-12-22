"""Builds bin/gcd: fleongg's slow-cooling engine (Apache 2.0) plus plan=5, 'drift': short coolings from s = rhs to slo, block after block.
After each block the set is pruned; it replaces the current one if it is not longer AND has a 48-register program. Ties are kept, so
the search walks over equally short programs that fit, instead of returning to the start.  usage: python tools/build_drift.py ENGINE_DIR
Options in the cfg line: plan=5 rhs=<start spares per block> bt=<seconds per block> pl=<placement seconds> up=<chance to accept +1>"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path('runs/gcd_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runGC(double secs) {\n        if (plan) {', '''    double drPlT = 0, drT = 5, drPl = 0.5, drUp = 0; ll drN = 0, drTie = 0, drUnfit = 0, drLong = 0, drWin = 0, drSame = 0, drWalk = 0; vector<u64> drS0;
    void runDrift(double secs) {
        double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<u64> C = bestSet; drS0 = C; int cc = best;
        while (clk() - t0 < secs - 0.5) {
            loadSet(C); coolLoop(clk(), min(drT, secs - (clk() - t0)), rhS, slo); gcMode = false; pruneAll(-1); drN++; int c = cost();
            if (c > cc && !(c == cc + 1 && c <= best + 1 && rng.u() < drUp)) { drLong++; continue; }
            { set<u64> x(C.begin(), C.end()); bool same = true; for (u64 v : curSetOrdered()) same &= x.count(v) > 0; if (same) { drSame++; continue; } }
            vector<Ins> out; double tp = clk(); bool fit = place(out, drPl, 1 << 30); drPlT += clk() - tp; if (!fit) { drUnfit++; if (c < best) noteRaw(c, curSetOrdered(), min(best, shrBest)); continue; }
            C = curSetOrdered(); cc = c; if (c <= best) { if (c < best) drWin++; else drTie++; best = c; bestProg = out; bestSet = C; }
        }
        set<u64> a(drS0.begin(), drS0.end()); for (u64 v : C) drWalk += !a.count(v);
        ends.push_back(best);
    }
    void runGC(double secs) {
        if (plan == 5) { runDrift(secs); return; }
        if (plan) {''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); drT = c.get("bt", 5); drPl = c.get("pl", 0.5); drUp = c.get("up", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (plan == 5) printf("  DRIFT blocks %lld same %lld tie %lld win %lld longer %lld unfit %lld | values not in the start %lld | placing %.1f s\\n", drN, drSame, drTie, drWin, drLong, drUnfit, drWalk, drPlT);\n')
sub('gcg.cpp', 'vector<Ins> endProg = w->bestProg; if (', 'vector<Ins> endProg = w->bestProg; if (w->plan == 5 && endProg.empty()) endProg = J.prog; if (')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcd'], check=True); print('built bin/gcd')

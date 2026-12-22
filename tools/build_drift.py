"""Builds bin/gcd: fleongg's slow-cooling engine (Apache 2.0) plus plan=5, 'drift': short coolings from s = rhs to slo, block after block.
After each block the set is pruned; it replaces the current one if it is not longer AND has a 48-register program. Ties are kept, so
the search walks over equally short programs that fit, instead of returning to the start.  usage: python tools/build_drift.py ENGINE_DIR [NAME]   (NAME = gcd: bin/gcd)
Options in the cfg line: plan=5 rhs=<start spares per block> bt=<seconds per block> pl=<placement seconds> up=<chance to accept +1>
warm=<n>: placement starts from the schedule of the current program (n rounds of annealing, 8000 steps, each 4x longer) instead of from nothing.
to=<T>: (with warm) register overflow is a soft energy: a program that does not fit is accepted with exp((old - new) / T); only fitting ones count as results."""
import shutil, subprocess, sys
from pathlib import Path
exe = sys.argv[2] if len(sys.argv) > 2 else 'gcd'; src, dst = Path(sys.argv[1]), Path(f'runs/{exe}_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runGC(double secs) {\n        if (plan) {', '''    double drPlT = 0, drT = 5, drPl = 0.5, drUp = 0; ll drN = 0, drTie = 0, drUnfit = 0, drLong = 0, drWin = 0, drSame = 0, drWalk = 0; vector<u64> drS0;
    int drWarm = 0; double drTo = 0, drE = 0; ll drLow = 0, drCold = 0, drAcc = 0; ll drFit = 0; Repair* drR = nullptr; unordered_map<u64, pair<u64, u64>> drD; vector<Ins> drStart;   // drD: value -> operand values in the current 48-register program
    void drRemember() { drR->remember(); drD.clear(); for (int i = 0; i < nal; i++) { int x = al[i]; auto d = drR->der[x]; if (!isS[x] && d.first >= 0) drD[av[i]] = {val[d.first], val[d.second]}; } }
    void drInit() { drR = new Repair(*this); u64 R[48] = {}; for (size_t i = 0; i < P.start.size(); i++) R[i] = P.start[i];
        for (auto& I : drStart) { u64 x = R[I.a], y = R[I.b], z = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; R[I.d] = z; drD.insert({z, {x, y}}); } }
    bool warmPlace(vector<Ins>& out) {
        for (int i = 0; i < nal; i++) { int x = al[i]; drR->der[x] = {-1, -1}; auto it = drD.find(av[i]); if (it != drD.end()) { int a = look(it->second.first), b = look(it->second.second); if (a >= 0 && b >= 0) drR->der[x] = {a, b}; } }
        ll its = 8000; for (int t = 0; t < drWarm; t++, its *= 4) { if (!drR->warmInit()) return false; if (drR->s.anneal(its, 1.5, 0.2, 1e18) && drR->emitIf(out)) { drFit++; return true; } } return false; }
    void runDrift(double secs) {
        if (drWarm) drInit();
        double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<u64> C = bestSet; drS0 = C; int cc = best; double ce = 0;
        while (clk() - t0 < secs - 0.5) {
            loadSet(C); coolLoop(clk(), min(drT, secs - (clk() - t0)), rhS, slo); gcMode = false; pruneAll(-1); drN++; int c = cost();
            if (c > cc && !(c == cc + 1 && c <= best + 1 && rng.u() < drUp)) { drLong++; continue; }
            { set<u64> x(C.begin(), C.end()); bool same = true; for (u64 v : curSetOrdered()) same &= x.count(v) > 0; if (same) { drSame++; continue; } }
            vector<Ins> out; double tp = clk(); bool fit = drWarm ? warmPlace(out) : place(out, drPl, 1 << 30); double e = fit ? 0 : 1e18;
            if (!fit) { drUnfit++; if (drTo > 0) e = drR->s.cur; if (c < best) { drLow++; vector<u64> S = curSetOrdered(); if (drTo > 0 && place(out, 1.0, 1 << 30)) { fit = true; drCold++; } else { noteRaw(c, S, min(best, shrBest)); } } }
            drPlT += clk() - tp;
            if (fit && c <= best) { if (c < best) { drWin++; printf("  DRWIN %d at %.1f s\\n", c, clk() - t0); } else drTie++; best = c; bestProg = out; bestSet = curSetOrdered(); }
            if (!(fit || e <= ce || (drTo > 0 && rng.u() < exp((ce - e) / drTo)))) continue;
            if (drWarm) drRemember(); C = curSetOrdered(); cc = c; ce = fit ? 0 : e; drAcc++; drE += ce;
        }
        set<u64> a(drS0.begin(), drS0.end()); for (u64 v : C) drWalk += !a.count(v);
        ends.push_back(best);
    }
    void runGC(double secs) {
        if (plan == 5) { runDrift(secs); return; }
        if (plan) {''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); drT = c.get("bt", 5); drPl = c.get("pl", 0.5); drUp = c.get("up", 0); drWarm = (int)c.get("warm", 0); drTo = c.get("to", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (plan == 5) printf("  DRIFT blocks %lld same %lld tie %lld win %lld longer %lld unfit %lld | values not in the start %lld | placing %.1f s | accepted %lld mean overflow %.2f, shorter but unfit %lld (cold fit %lld)\\n", drN, drSame, drTie, drWin, drLong, drUnfit, drWalk, drPlT, drAcc, drE / max(1ll, drAcc), drLow, drCold);\n')
sub('gcg.cpp', 'vector<Ins> endProg = w->bestProg; if (', 'vector<Ins> endProg = w->bestProg; if (w->plan == 5 && endProg.empty()) endProg = J.prog; if (')
sub('gcg.cpp', 'w->best = w->cost(); w->cap = 3;', 'w->drStart = J.prog; w->best = w->cost(); w->cap = 3;')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', f'bin/{exe}'], check=True); print('built', exe)

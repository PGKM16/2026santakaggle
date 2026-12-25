"""Builds bin/gcd: fleongg's slow-cooling engine (Apache 2.0) plus plan=5, 'drift': short coolings from s = rhs to slo, block after block.
After each block the set is pruned; it replaces the current one if it is not longer AND has a 48-register program. Ties are kept, so
the search walks over equally short programs that fit, instead of returning to the start.  usage: python tools/build_drift.py ENGINE_DIR [NAME]   (NAME = gcd: bin/gcd)
Options in the cfg line: plan=5 rhs=<start spares per block> bt=<seconds per block> pl=<placement seconds> up=<chance to accept +1>
warm=<n>: placement starts from the schedule of the current program (n rounds of annealing, 8000 steps, each 4x longer) instead of from nothing.
to=<T>: (with warm) register overflow is a soft energy: a program that does not fit is accepted with exp((old - new) / T); only fitting ones count as results.
reg=<m>: (with warm) each block melts only a connected region of m/2 to 3m/2 helpers of the current program; all other helpers are frozen (not removable) until
the final prune, spares are added as usual. stay=1: always melt the start program again (no drift). Environment GCR_HOT=<dir>: the values in <dir>/<id>.txt are
melted in every block (oracle test), plus a random region of about reg helpers (reg=0: only them).
plan=7 n= seg= k= rs0= (population cooling, exp 39): see runPop below.
plan=3 (replica exchange, in the original engine) also uses warm=: shorter sets are placed from the start program's schedule first; pq=<seconds> between quenches."""
import os, shutil, subprocess, sys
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
    int drReg = 0, drStay = 0; vector<u64> drHot; bool drOra = false; ll drHits = 0;
    void freeze() {   // region = random connected growth over the operand graph; targets connect but are never part of it
        vector<vector<int>> nb(MV); auto link = [&](int a, int b) { if (a >= 0 && b >= 0 && !isS[a] && !isS[b]) { nb[a].push_back(b); nb[b].push_back(a); } };
        for (int i = 0; i < nal; i++) { auto it = drD.find(av[i]); if (it != drD.end()) { link(al[i], look(it->second.first)); link(al[i], look(it->second.second)); } }
        for (int i = 0; i < nal; i++) frz[al[i]] = !isS[al[i]] && !isT[al[i]]; for (u64 v : drHot) { int x = look(v); if (x >= 0) frz[x] = 0; } if (!drReg) return; int m = max(2, drReg / 2 + (int)rng(drReg + 1)), n = 0; vector<int> F; vector<char> in(MV, 0);
        for (int g = 0; g < 100000 && n < m; g++) { int x;
            if (F.empty() || g % 5000 == 4999) { x = al[rng(nal)]; if (isS[x] || isT[x]) continue; } else { int y = F[rng(F.size())]; if (nb[y].empty()) continue; x = nb[y][rng(nb[y].size())]; }
            if (in[x]) continue; in[x] = 1; F.push_back(x); if (!isT[x]) { frz[x] = 0; n++; } }
    }
    void runDrift(double secs) {
        if (drWarm) drInit();
        if (const char* h = getenv("GCR_HOT")) { ifstream f(string(h) + "/" + P.id + ".txt"); u64 v; while (f >> v) drHot.push_back(v); drOra = !drHot.empty(); }
        double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<u64> C = bestSet; drS0 = C; int cc = best; double ce = 0;
        while (clk() - t0 < secs - 0.5) {
            loadSet(C); if (drReg || drOra) freeze(); coolLoop(clk(), min(drT, secs - (clk() - t0)), rhS, slo); gcMode = false; if (drReg || drOra) memset(frz, 0, sizeof frz); pruneAll(-1); drN++; int c = cost();
            if (c > cc && !(c == cc + 1 && c <= best + 1 && rng.u() < drUp)) { drLong++; continue; }
            { set<u64> x(C.begin(), C.end()); bool same = true; for (u64 v : curSetOrdered()) same &= x.count(v) > 0; if (same) { drSame++; continue; } }
            vector<Ins> out; double tp = clk(); bool fit = drWarm ? warmPlace(out) : place(out, drPl, 1 << 30); double e = fit ? 0 : 1e18;
            if (!fit) { drUnfit++; if (drTo > 0) e = drR->s.cur; if (c < best) { drLow++; vector<u64> S = curSetOrdered(); if (drTo > 0 && place(out, 1.0, 1 << 30)) { fit = true; drCold++; } else { noteRaw(c, S, min(best, shrBest)); } } }
            drPlT += clk() - tp;
            if (fit && c <= best && !(drStay && !bestProg.empty() && c >= (int)bestProg.size())) { if (c < best) { drWin++; printf("  DRWIN %d at %.1f s\\n", c, clk() - t0); } else drTie++; best = c; bestProg = out; bestSet = curSetOrdered(); }
            if (drStay) { if (c < startLen) drHits++; best = startLen; continue; }
            if (!(fit || e <= ce || (drTo > 0 && rng.u() < exp((ce - e) / drTo)))) continue;
            if (drWarm) drRemember(); C = curSetOrdered(); cc = c; ce = fit ? 0 : e; drAcc++; drE += ce;
        }
        set<u64> a(drS0.begin(), drS0.end()); for (u64 v : C) drWalk += !a.count(v);
        if (drStay && !bestProg.empty()) best = min(best, (int)bestProg.size()); ends.push_back(best);
    }
    // plan=7, population cooling: n=<replicas> cool side by side in seg=<steps> equal log steps from shi to slo and share the time; after each step with
    // s <= rs0 every replica is measured (pruned length of a copy) and the k=<k> longest are replaced by copies of the k shortest (k=0: independent runs)
    // GCR_HOT=<dir> with plan=7 (T4, region cooling): only the values in <dir>/<id>.txt are melted; every other value of the start program is frozen
    // (not removable, no rebuilds) while cooling and may be pruned again when a state is measured
    int ppSeg = 24, ppK = 2; double ppS0 = 12; unordered_set<u64> ppFrz;
    void ppFreeze() { if (ppFrz.empty()) return; ppHot = true; for (int i = 0; i < nal; i++) frz[al[i]] = !isS[al[i]] && ppFrz.count(av[i]); }
    ll ppLost = 0; void ppThaw() { for (u64 v : ppFrz) ppLost += look(v) < 0; if (!ppFrz.empty()) memset(frz, 0, sizeof frz); }
    void runPop(double secs) {
        best = cost(); bestSet = curSetOrdered(); startLen = best; if (drWarm && !drR) drInit();
        if (const char* h = getenv("GCR_HOT")) { ifstream f(string(h) + "/" + P.id + ".txt"); u64 v; unordered_set<u64> H; while (f >> v) H.insert(v); if (!H.empty()) for (u64 x : bestSet) if (!H.count(x)) ppFrz.insert(x); printf("  REGION hot %zu frozen %zu\\n", H.size(), ppFrz.size()); }
        int n = ptN; vector<vector<u64>> S(n, bestSet); vector<int> c(n, best), anc(n); iota(anc.begin(), anc.end(), 0);
        double r = pow(slo / shi, 1.0 / ppSeg), t0 = clk();
        for (int g = 0; g < ppSeg; g++) { double hi = shi * pow(r, g), lo = hi * r; if (g + 1 == ppSeg && !ppFrz.empty()) printf("  FROZEN lost so far %lld\\n", ppLost);
            for (int i = 0; i < n; i++) { double left = secs - (clk() - t0), T = left / ((ppSeg - g) * n - i); loadSet(S[i]); ppFreeze(); coolLoop(clk(), T, hi, lo); ppThaw(); gcMode = false; S[i] = curSetOrdered(); if (g + 1 == ppSeg) { endCycle(); c[i] = ends.back(); } else { pruneAll(-1); c[i] = cost(); } }
            printf("  POP s %.3f len", lo); for (int i = 0; i < n; i++) printf(" %d/%d", c[i], anc[i]); printf("\\n"); fflush(stdout);
            if (g + 1 < ppSeg && lo <= ppS0 && ppK > 0) { vector<int> o(n); iota(o.begin(), o.end(), 0); shuffle(o.begin(), o.end(), mt19937((unsigned)rng(1u << 30))); stable_sort(o.begin(), o.end(), [&](int a, int b) { return c[a] < c[b]; });
                for (int j = 0; j < ppK && j < n / 2; j++) { int a = o[j], b = o[n - 1 - j]; if (c[a] < c[b]) { S[b] = S[a]; c[b] = c[a]; anc[b] = anc[a]; } } } }
    }
    void runGC(double secs) {
        if (plan == 5) { runDrift(secs); return; }
        if (plan == 7) { runPop(secs); return; }
        if (plan) {''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); ppSeg = (int)c.get("seg", 24); ppK = (int)c.get("k", 2); ppS0 = c.get("rs0", 12); drT = c.get("bt", 5); drPl = c.get("pl", 0.5); drUp = c.get("up", 0); drWarm = (int)c.get("warm", 0); drTo = c.get("to", 0); drReg = (int)c.get("reg", 0); drStay = (int)c.get("stay", 0); drPq = c.get("pq", 0);')
sub('gc_inc.h', '    double repSecs = 120;', '    double drPq = 0; double repSecs = 120;')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (plan == 5 || plan == 3) printf("  DRIFT blocks %lld same %lld tie %lld win %lld longer %lld unfit %lld | values not in the start %lld | placing %.1f s | accepted %lld mean overflow %.2f, shorter but unfit %lld (cold fit %lld), hits %lld\\n", drN, drSame, drTie, drWin, drLong, drUnfit, drWalk, drPlT, drAcc, drE / max(1ll, drAcc), drLow, drCold, drHits);\n')
sub('gcg.cpp', 'vector<Ins> endProg = w->bestProg; if (', 'vector<Ins> endProg = w->bestProg; if ((w->plan == 5 || w->plan == 3) && endProg.empty()) endProg = J.prog; if (')
sub('gcg.cpp', 'w->best = w->cost(); w->cap = 3;', 'w->drStart = J.prog; w->best = w->cost(); w->cap = 3;')
sub('engine.h', '    double posv[MV];\n', '    double posv[MV]; bool frz[MV] = {};   // frz: value may not be removed (regional melting)\n')
sub('engine.h', 'sup[s] = -1; isS[s] = false; isT[s] = false;', 'sup[s] = -1; isS[s] = false; isT[s] = false; frz[s] = false;')
sub('engine.h', '    double posv[MV]; bool frz[MV] = {};', '    bool ppHot = false; double posv[MV]; bool frz[MV] = {};')
sub('engine.h', 'bool tryRemove(int u) { PFS(4, "tryRemove");', 'bool tryRemove(int u) { PFS(4, "tryRemove"); if (frz[u]) return false;   // every way to remove a value: events, rebuilds, clean-up')
sub('gcg.cpp', '        int u = pickM(); nTry++;', '        int u = pickM(); for (int g = 0; g < 8 && frz[u] && !ppHot; g++) u = pickM(); if (frz[u]) return; nTry++;')
sub('walk.h', 'do { x = al[rng(nal)]; } while (fre(x) && ++guard < 100);', 'do { x = al[rng(nal)]; } while ((fre(x) || frz[x]) && ++guard < 100); if (frz[x]) return false;')
sub('gc_inc.h', 'if (place(out, 1.0, 1 << 30)) { best = (int)out.size();', 'if ((drWarm && warmPlace(out)) || place(out, 1.0, 1 << 30)) { best = (int)out.size();')
sub('gc_inc.h', 'double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<GC*> r;', 'if (drWarm && !drR) drInit(); double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<GC*> r;')
sub('gc_inc.h', 'if (clk() - lastQ > max(0.5, secs * 0.002))', 'if (clk() - lastQ > (drPq > 0 ? drPq : max(0.5, secs * 0.002)))')
sub('gc_inc.h', 'pruneAll(-1); int c = cost(); if (c < best) endCycle(); }', 'pruneAll(-1); int c = cost(); drN++; if (c == startLen) drTie++; else if (c > startLen) drLong++; if (c < best) { printf("  PTWIN %d at %.1f s\\n", c, clk() - t0); endCycle(); } }')
sub('gcg.cpp', 'printf(" | add %lld rem %lld try', 'printf(" | EV add %lld rem %lld try')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', f'bin/{exe}'], check=True); print('built', exe)

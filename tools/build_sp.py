"""Builds bin/gcsp = fleongg's slow-cooling engine (Apache 2.0, not committed) + self-pairs.
Blind spot of the engine: a helper w whose only use is w + w or w * w has one pair relation, so the add step (needs two) never offers it, and the rebuild step never tries
X = w + w or X = w * w. Fix: v / 2 and sqrt(v) of every member v count as candidates (same chance as the others), and the rebuild step tries them for X and for its two-step chains.
usage: python3 tools/build_sp.py ENGINE_DIR [OUT] [SRC_DIR]"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[3] if len(sys.argv) > 3 else 'runs/gcsp_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gcg.cpp', 'u64 w = pt.cand[rng(pt.cand.size())]; if (wSel)', '''u64 w = 0;
        if (oSp > 0) { for (int g = 0; g < 200 && !w; g++) { u64 n = pt.cand.size(), r = rng(n + 2 * nal); if (r < n) { w = pt.cand[r]; break; } r -= n; u64 v = av[r >> 1], c = r & 1 ? (v & 1 ? 0 : v / 2) : isq(v); if (c > 1 && look(c) < 0 && pt.count(c) == 1) { w = c; nSp++; } } if (!w) return false; }
        else w = pt.cand[rng(pt.cand.size())];
        if (wSel)''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'oSp = (int)c.get("sp", 1); plan = (int)c.get("plan", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        printf("  SP adds %lld\\n", nSp);\n')
sub('walk.h', '    bool rebuildMove() { PFS(15, "rebuildMove");', '''    int oSp = 1; ll nSp = 0;
    static inline u64 isq(u64 v) { u64 r = (u64)(sqrt((double)v) + 0.5); return r * r == v ? r : 0; }
    bool rebuildMove() { PFS(15, "rebuildMove");''')
sub('walk.h', 'else if (r) w2m.push_back(w); }); }\n', '''else if (r) w2m.push_back(w); }); }
        if (oSp) { u64 h2[2] = {X & 1 ? 0 : X / 2, isq(X)}; for (u64 w : h2) if (w > 1 && first(w)) w2m.push_back(w); }
''')
sub('walk.h', '            { PFS(22, "mul2a"); buildClasses();\n', '''            if (oSp) { auto selfP = [&](u64 w2) { if (w2 < 4 || w2 > L) return; if (!(w2 & 1) && flt1(sf, fw, w2 / 2 * HC)) ph.push_back({w2 / 2, w2, 0}); u64 q = isq(w2); if (q && flt1(sf, fw, q * HC)) ph.push_back({q, w2, 0}); };
              for (int i = 0; i < nk; i++) { if (okM[i]) selfP(X > kv[i] ? X - kv[i] : kv[i] - X); if (okP[i]) selfP(X + kv[i]); } for (u64 w2 : w2m) selfP(w2); }
            { PFS(22, "mul2a"); buildClasses();
''')
sub('deep_inc.h', '    if (lim >= 2) { kind = 4; PFS(27, "deepC2");\n', '''    if (lim >= 2) { kind = 4; PFS(27, "deepC2");
        if (oSp) { size_t j = nl.lb(max<u64>(1, (u64)sqrt((double)X))); auto f = [&](u64 w) { if (w > 1 && w <= L / w) add(w * w, w, 0, 2); }; up(j, 3, f); dn(j, 3, f); if (X > 3) { j = nl.lb(X / 2); auto g = [&](u64 w) { if (w <= L - w) add(2 * w, w, 0, 2); }; up(j, 1, g); dn(j, 1, g); } }
''')
# plan=9: flooding. Restarts of bt seconds from the start program; helpers of earlier ends are forbidden with chance 1 - (1 - fp)^count (fp drawn per restart up to fmax).
sub('gcg.cpp', "enumerate(w); bool der = w == 1; for (auto& r : rel)", "if (hasPban && pban.has(w)) return false; enumerate(w); bool der = w == 1; for (auto& r : rel)")
sub('gc_inc.h', '    void runPlan(double secs) {\n', """    double flB = 14, flM = 0.3;
    void runFlood(double secs) {
        double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<u64> S0 = bestSet; unordered_map<u64, int> cnt; set<u64> tg(P.targets.begin(), P.targets.end()); int gb = 1 << 30;
        while (clk() - t0 < secs - 0.5 * flB) {
            double p = cyc ? flM * rng.u() : 0; vector<u64> B; for (auto& k : cnt) if (rng.u() > pow(1 - p, k.second)) B.push_back(k.first);
            int b = 6; while ((1u << b) < 4 * B.size() + 16) b++; pban.init(b); for (u64 v : B) pban.insert(v); hasPban = !B.empty();
            loadSet(S0); pRbL = 0; touchR(); double sb = shrBest; coolLoop(clk(), min(flB, secs - (clk() - t0)), shi, slo); hasPban = false; endCycle();
            vector<u64> C = curSetOrdered(); int c = cost(); gb = min(gb, c); if (c <= gb + 2) for (u64 v : C) if (!tg.count(v) && v > 1) cnt[v]++; fprintf(stderr, "fl p %.2f ban %zu end %d best %d\\n", p, B.size(), c, best); }
    }
    void runPlan(double secs) {
        if (plan == 9) { runFlood(secs); return; }
""")
# plan=10: pool merging. First part pf of the time: restarts of bt s; then coolings of bs s from ps, where a share pq of the adds is drawn from the values of all earlier good ends.
sub('gcg.cpp', "        u64 w = 0;\n        if (oSp > 0) {", """        u64 w = 0;
        if (poQ > 0 && rng.u() < poQ) { for (int g = 0; g < 100; g++) { u64 c = pool[rng(pool.size())]; if (look(c) < 0 && pt.count(c) >= 1) { w = c; break; } } if (!w) return false; }
        else if (oSp > 0) {""")
sub('gcg.cpp', '    bool addOne() {', '    double poQ = 0, poF = 0.6, poC = 4, poS = 5, poP = 0.9; vector<u64> pool;\n    bool addOne() {')
sub('gc_inc.h', '    double flB = 14,', """    void runPool(double secs) {
        double t0 = clk(); best = cost(); bestSet = curSetOrdered(); startLen = best; vector<u64> S0 = bestSet; vector<pair<int, vector<u64>>> E; set<u64> tg(P.targets.begin(), P.targets.end()); int gb = 1 << 30;
        for (int i = 0; clk() - t0 < secs - 1; i++) { bool ph1 = clk() - t0 < poF * secs; double left = secs - (clk() - t0);
            if (ph1) { poQ = 0; loadSet(S0); pRbL = 0; coolLoop(clk(), min(flB, left), shi, slo); }
            else { set<u64> U; for (auto& e : E) if (e.first <= gb + 6) for (u64 v : e.second) if (!tg.count(v)) U.insert(v); pool.assign(U.begin(), U.end()); poQ = poP; loadSet(E[rng(E.size())].second); pRbL = 0; coolLoop(clk(), min(poC, left), poS, slo); poQ = 0; }
            touchR(); endCycle(); int c = cost(); gb = min(gb, c); E.push_back({c, curSetOrdered()}); fprintf(stderr, "%s %d pool %zu best %d\\n", ph1 ? "run" : "merge", c, pool.size(), best); }
    }
    double flB = 14,""")
sub('gc_inc.h', '        if (plan == 9) {', '        if (plan == 10) { runPool(secs); return; }\n        if (plan == 9) {')
sub('gc_inc.h', 'oSp = (int)c.get("sp", 1);', 'oSp = (int)c.get("sp", 1); flB = c.get("bt", 14); poF = c.get("pf", 0.6); poC = c.get("bs", 4); poS = c.get("ps", 5); poP = c.get("pq", 0.9); flM = c.get("fmax", 0.3);')
# hints: values (environment HINTS) that count as targets while s > hrel, then ordinary spares
sub('gcg.cpp', '    void coolLoop(double c0, double T, double hi, double lo) {\n', """    vector<u64> hints; double hRel = 1; bool hintOn = false;
    void setHints(bool on) { for (u64 v : hints) { int x = look(v); if (x < 0 || isS[x]) continue; bool t = false; for (u64 q : P.targets) t |= q == v; if (t) continue; isT[x] = on; setRemM(x); } hintOn = on; if (Rok) calcM(); }
    void coolLoop(double c0, double T, double hi, double lo) {
        if (!hints.empty()) setHints(hi > hRel);
""")
sub('gcg.cpp', 'sNow = s; gcUp', 'sNow = s; if (hintOn && s <= hRel) setHints(false); gcUp')
sub('gcg.cpp', 'if (det) { double t = nowSec() - c0;', 'if (hintOn) setHints(false);\n        if (det) { double t = nowSec() - c0;')
sub('gcg.cpp', 'w->trPath = trP.empty()', 'if (const char* h = getenv("HINTS")) { istringstream is(h); u64 v; while (is >> v) w->hints.push_back(v); } w->hRel = C.get("hrel", 1); w->trPath = trP.empty()')
# learned preference (experiments/prior_check.py): values held only by sums are added with chance ga, product results with gb, factors always; off below s = gz
sub('gcg.cpp', 'if (!der || rel.size() < 2) return false;', '''if (!der || rel.size() < 2) return false;
        if (oGa < 1 && sNow > oGz) { int c = 0; for (auto& r : rel) if (r.m) c = max(c, r.a == -1 ? 2 : 1); if (c < 2 && rng.u() >= (c ? oGb : oGa)) return false; }''')
sub('walk.h', '    int oSp = 1; ll nSp = 0;', '    int oSp = 1; ll nSp = 0; double oGa = 1, oGb = 1, oGz = 0;')
sub('gc_inc.h', 'flB = c.get("bt", 14);', 'flB = c.get("bt", 14); oGa = c.get("ga", 1); oGb = c.get("gb", sqrt(oGa)); oGz = c.get("gz", 0);')
# snapshots of the hot set (environment DUMP = file) for training a preference
sub('gcg.cpp', 'gNow = gHot >= 1', '''if (dumpF) { static const double ds[] = {15, 10, 6, 4, 2.5, 1.5, 1, 0.5}; while (dumpI < 8 && s <= ds[dumpI]) { FILE* f = fopen(dumpF, "a"); fprintf(f, "%g", ds[dumpI++]); for (u64 v : curSetOrdered()) fprintf(f, " %llu", v); fprintf(f, "\\n"); fclose(f); } }
                gNow = gHot >= 1''')
sub('gc_inc.h', '    double gHot = 1, gNow = 1;', '    const char* dumpF = getenv("DUMP"); int dumpI = 0; double gHot = 1, gNow = 1;')
# learned weight of additions: environment CANDW = file with the 19 weights of experiments/cand_model.py, lb = strength, lc = headroom (rate times lc, accepted with exp(lb*z)/(lc*mean))
sub('gcg.cpp', '    bool addOne() { PFS(18, "addOne");', '''    double oLb = 0, oLc = 1, lMean = 0; ll lN = 0; vector<double> cw;
    double score(u64 w) {
        double n[4] = {}, t[4] = {}, self = 0; bool sm = false;
        for (auto& r : rel) { if (r.c == -1) { int k = r.m ? 3 : 1; n[k]++; t[k] += isT[r.a] || isT[r.b]; } else { int k = r.m ? 2 : 0; n[k]++; t[k] += isT[r.c]; if (r.b == -1) self++; else if (r.m && val[r.b] <= 1024) sm = true; } }
        double lg = log2((double)w), x[19] = {1, lg / 10, double(lg >= 14), double(lg >= 28), log1p(n[0]), log1p(t[0]), log1p(n[1]), log1p(t[1]), log1p(n[2]), log1p(t[2]), log1p(n[3]), log1p(t[3]), log1p(self), log1p(t[0] + t[2]), double(n[2] + n[3] > 0), double(t[2] > 0), double(n[1] + n[3] > 0), double(sm), double(rel.size() == 2)};
        double z = 0; for (int i = 0; i < 19; i++) z += cw[i] * x[i]; return z; }
    bool addOne() { PFS(18, "addOne");''')
sub('gcg.cpp', '        int s = addFull(w);', '''        if (oLc > 1) { double e = oLb > 0 ? exp(oLb * score(w)) : 1; lN++; lMean += (e - lMean) / min<double>(lN, 3000); if (rng.u() * oLc * lMean >= e) return false; }
        int s = addFull(w);''')
sub('gcg.cpp', 'double tot = s + nM; if (!nM || rng.u() * tot < s) addOne(); else evRemove(); }', 'double sa = s * oLc, tot = sa + nM; if (!nM || rng.u() * tot < sa) addOne(); else evRemove(); }')
sub('gc_inc.h', 'flB = c.get("bt", 14);', 'flB = c.get("bt", 14); if (const char* f = getenv("CANDW")) { ifstream i(f); double x; cw.clear(); while (i >> x) cw.push_back(x); } oLb = cw.size() == 19 ? c.get("lb", 0) : 0; oLc = c.get("lc", 1);')
# no set fits the registers: one short last attempt instead of 31 million steps without a time limit
sub('gcg.cpp', '!w->schedule(endProg, 6, 250000) && !w->schedule(endProg, 30, 1000000)', '(repS <= 0 || !w->schedule(endProg, 2, 200000))')
# growth: start programs may use up to 600 registers (stages before the last), and the smallest set without a 48-register program is written to the file RAWOUT
sub('gcg.cpp', 'vector<u64> R(48, 0), S;', 'vector<u64> R(600, 0), S;')
sub('gcg.cpp', 'w->endBest = w->best; w->finish(repS);', '''w->endBest = w->best; if (const char* rf = getenv("RAWOUT")) { if (!w->raw.empty() && !w->raw.begin()->second.empty()) { FILE* f = fopen(rf, "w"); for (u64 v : w->raw.begin()->second[0]) fprintf(f, "%llu ", v); fclose(f); } } w->finish(repS);''')
# diagnosis: SCHEDTEST=seconds: how few registers can the schedule of the start set manage; a new record prints time and registers
sub('gcg.cpp', 'if (!ckd.empty()) w->ckpt', '''if (const char* q = getenv("SCHEDTEST")) { double t0 = clk(), T = atof(q); Sched2 z(*w); z.R = 120; vector<Ins> o; while (clk() - t0 < T) { if (!z.run(o, T - (clk() - t0))) break; int m = 0; for (int i = 0; i < z.n; i++) m = max(m, z.c[i] + 1); printf("SCHED %.1f %d n %d\\n", clk() - t0, m, z.n); fflush(stdout); if (m <= 40) break; z.R = m - 1; } delete w; continue; }
        if (!ckd.empty()) w->ckpt''')
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', sys.argv[2] if len(sys.argv) > 2 else 'bin/gcsp'], check=True); print('built')

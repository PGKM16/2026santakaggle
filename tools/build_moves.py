"""Builds bin/gcmoves = gcrelay + two options (default off = same search as gcrelay):
  wa=<share> wb=<share>   warped time for plan=7: the same 24 temperature steps, wa of the time above s=5, wb from 5 to 1, the rest below 1
  jp=<share of rebuild calls that are joint> jlo=1 jhi=5   joint rebuild of the 2-3 users of one shared helper, only while jlo <= s <= jhi
Joint rebuild: free the users and everything only they need (computeRmMulti), then make the users again one after the other, later ones also from the new
values; accepted like a single rebuild (net <= 0, or +1 with probability gcUp).
usage: python3 tools/build_moves.py      (needs runs/gcrelay_src from tools/build_relay.py)"""
import os, shutil, subprocess
from pathlib import Path
src = Path('runs/gcrelay_src'); dst = Path('runs/gcmoves_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a[:60], s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('walk.h', '    bool rebuildMove() { PFS(15, "rebuildMove");\n        stRb++;\n', '    bool rebuildMove() { PFS(15, "rebuildMove");\n        stRb++; if (jP > 0 && sNow <= jHi && sNow >= jLo && rng.u() < jP) return jointMove();\n')
# the search of a single rebuild becomes a function, so that a joint move can call it several times on one freed state
sub('walk.h', '''        const u64 X = rb.X; const int lim = f + (up1 ? 1 : 0); int nh = 0;
        u64 bp[8]; int nbp = 0, bestC = 99, ties = 0, kind = 1, bKind = 1, bScore = 0;
''', '''        const int lim = f + (up1 ? 1 : 0); u64 bp[8]; int nbp = 0, bestC = 99, bKind = 1; findPlan(rb.X, f, lim, bp, nbp, bestC, bKind);
        vector<int> Rm = rb.Rm;
        releaseRm();
        if (bestC > (up1 ? 1 : 0)) return false;
        if (bKind >= 3 && bestC >= 0 && (bestC ? oDup : oNeu) < 1 && rng.u() >= (bestC ? oDup : oNeu)) return false;
        stRbHit++; vector<u64> bestPlan(bp, bp + nbp); dHit[bKind]++; ll c0 = cost(); bool ok = applyPlan(x, Rm, bestPlan, up1 ? 1 : 0); if (ok) { dAcc[bKind]++; dGain[bKind] += c0 - cost(); } return ok;
    }
    // cheapest way found to make X from K (state of closureK + loadK, freed values in gone[]): up to lim new values; bestC = new values - f + kept freed values
    void findPlan(const u64 X, const int f, const int lim, u64* bp, int& nbp, int& bestC, int& bKind) {
        int nh = 0, ties = 0, kind = 1, bScore = 0;
''')
sub('walk.h', '''        vector<int> Rm = rb.Rm;
        releaseRm();
        if (bestC > (up1 ? 1 : 0)) return false;
        if (bKind >= 3 && bestC >= 0 && (bestC ? oDup : oNeu) < 1 && rng.u() >= (bestC ? oDup : oNeu)) return false;
        stRbHit++; vector<u64> bestPlan(bp, bp + nbp); dHit[bKind]++; ll c0 = cost(); bool ok = applyPlan(x, Rm, bestPlan, up1 ? 1 : 0); if (ok) { dAcc[bKind]++; dGain[bKind] += c0 - cost(); } return ok;
    }
#include "deep_inc.h"
''', '''    }
#include "deep_inc.h"
    // ---- joint moves
    double jP = 0, jLo = 1, jHi = 5; ll jTry = 0, jHeavy = 0, jFull = 0, jAcc = 0, jNew = 0, jGain = 0; vector<int> jU;
    bool addPlanned(u64 w, double px, vector<int>& added) {   // w is new and derivable: into the set, support as in applyPlan
        if (look(w) >= 0) return true; if (!canAdd()) return false; enumerate(w); bool der = w == 1; for (auto& r : rel) if (relDerives(r)) { der = true; break; } if (!der) return false;
        int s = addFull(w); posv[s] = px - 1e-3 * rng.u(); added.push_back(s); return true; }
    bool jointMove() { PFS(31, "jointMove"); jTry++;
        int h = -1; for (int g = 0; g < 30; g++) { int c = al[rng(nal)]; if (fre(c) || frz[c] || !removable(c)) continue; jU.clear();
            for (const IE& e : inc[c]) { auto us = [&](int y) { if (y != c && y != DZ && sup[y] == e.t && !fre(y) && find(jU.begin(), jU.end(), y) == jU.end()) jU.push_back(y); }; us(e.p); us(e.q); if (e.fl & 2) us(e.fl >> 2); }
            if (jU.size() >= 2 && jU.size() <= 3) { h = c; break; } }
        if (h < 0) return false; vector<int> G = jU; for (int y : G) if (frz[y]) return false;
        const bool up1 = gcMode ? rng.u() < gcUp : cost() + 1 <= best + cap && rng.u() < rbUpP; const int f = computeRmMulti(G, 2 * oRmCap);
        if (!gone[h] || f + up1 < 2) { releaseRm(); return false; }
        jHeavy++; for (size_t i = G.size(); i > 1; i--) swap(G[i - 1], G[rng(i)]); const int lim = f + up1; int used = 0; vector<int> added; bool ok = true; const int c0 = cost(); double px = 1e18; for (int y : G) px = min(px, posv[y]); touchR();
        for (size_t i = 0; i < G.size() && ok; i++) { const int x = G[i]; syncPairs(); closureK(); loadK(); u64 bp[8]; int nbp = 0, bestC = 99, kd = 1; const int rem = lim - used; if (rem < 0) { ok = false; break; }
            findPlan(val[x], rem, rem, bp, nbp, bestC, kd); if (bestC > 0) { ok = false; break; }
            for (int j = 0; j < nbp && ok; j++) ok = addPlanned(bp[j], posv[x], added); used = (int)added.size(); if (used > lim) ok = false; freeMark[x] = false; }
        vector<int> Rm = rb.Rm; releaseRm(); touchR(); zeroed.clear(); int removed = 0;
        if (ok) { jFull++; for (int r : Rm) if (alive[r] && removable(r) && find(added.begin(), added.end(), r) == added.end() && tryRemove(r)) { commitRemove(r); removed++; } ok = (int)added.size() - removed <= (up1 ? 1 : 0); }
        if (!ok) { for (size_t i = added.size(); i-- > 0;) if (alive[added[i]] && tryRemove(added[i])) commitRemove(added[i]); zeroed.clear(); touchR(); return false; }
        jAcc++; jNew += added.size(); stRbAcc++; movesSinceFail++; pruneZeroed(-1); touchR(); jGain += c0 - cost(); onState(); return true;
    }
''')
# warped time: the same 24 temperature steps, but another share of the time for each (wa: s above 5, wb: 5 to 1, rest below 1; 0 = equal times)
sub('gc_inc.h', '    int rLim = 3; double rPl = 3;\n    void runPop(double secs) {', '''    int rLim = 3; double rPl = 3; double wA = 0, wB = 0;
    vector<double> stepShare(double r) { vector<double> w(ppSeg, 1.0 / ppSeg); if (wB <= 0) return w; const double lt[4] = {log(shi), log(5.0), 0, log(slo)}, sh[3] = {wA, wB, 1 - wA - wB};
        for (int g = 0; g < ppSeg; g++) { double a = log(shi * pow(r, g)), b = a + log(r); w[g] = 0; for (int q = 0; q < 3; q++) w[g] += sh[q] * max(0.0, min(a, lt[q]) - max(b, lt[q + 1])) / (lt[q] - lt[q + 1]); } return w; }
    void runPop(double secs) {''')
sub('gc_inc.h', 'double r = pow(slo / shi, 1.0 / ppSeg), t0 = clk();', 'double r = pow(slo / shi, 1.0 / ppSeg), t0 = clk(); const vector<double> wt = stepShare(r); vector<double> rest(ppSeg + 1, 0); for (int g = ppSeg; g-- > 0;) rest[g] = rest[g + 1] + wt[g]; if (wB > 0) { printf("  TIME share per step"); for (double x : wt) printf(" %.3f", x); printf("\\n"); }')
sub('gc_inc.h', 'T = left / ((ppSeg - g) * n - i);', 'T = left * wt[g] / (wt[g] * (n - i) + rest[g + 1] * n);')
sub('gc_inc.h', 'oDeep = (int)c.get("deep", 0);', 'jP = c.get("jp", 0); jLo = c.get("jlo", 1); jHi = c.get("jhi", 5); wA = c.get("wa", 0); wB = c.get("wb", 0); oDeep = (int)c.get("deep", 0);')
sub('gc_inc.h', '        printf("  REP unfit', '        if (jP > 0) printf("  JOINT try %lld heavy %lld complete %lld accepted %lld (mean new %.2f, gain %lld)\\n", jTry, jHeavy, jFull, jAcc, (double)jNew / max(1ll, jAcc), jGain);\n        printf("  REP unfit')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcmoves'], check=True); print('built gcmoves')

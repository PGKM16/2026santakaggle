"""Builds bin/gcsoft: fleongg's slow-cooling engine (Apache 2.0) with SOFT TARGETS. A target may be marked "free for now": it counts as given (like a start) at the
price of lambda instructions, so its private helpers dissolve by the normal moves. The mark goes away when the other values can build the target again, either by
themselves or by a near-miss plan of at most lambda new values. lambda rises from l0 to l1 while fr (share of the run) goes from 0 to f1; after f1 no new marks, and
the remaining ones are completed with up to 5 new values, from f1 + 0.1 on with as many as needed (nearest-sum chain). A run with a mark left at the end counts as failed (the start program is returned).
Options in the cfg line: soft=1 l0=1.5 l1=5 f1=0.6 pf=0.05 (soft moves per event) pc=0.2 (share of near-miss attempts on a marked target) mx=99 (most marks at once).  usage: python tools/build_soft.py ENGINE_DIR"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path('runs/gcsoft_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b, n=1):
    s = (dst / f).read_text(); assert s.count(a) == n, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
# engine: isF = marked target, treated as a seed; loadSet clears all marks
sub('engine.h', 'bool alive[MV], isS[MV], isT[MV];', 'bool alive[MV], isS[MV], isT[MV]; bool isF[MV] = {}; int nF = 0;')
sub('engine.h', 'return isS[x] || x == one; }', 'return isS[x] || isF[x] || x == one; }')
sub('engine.h', 'touchR(); ptDiff = true;\n        seeds.clear();', 'touchR(); ptDiff = true; memset(isF, 0, sizeof isF); nF = 0;\n        seeds.clear();')
sub('engine.h', '    vector<u64> curSet() const {', '''    void fMark(int t) { isF[t] = true; nF++; sup[t] = -1; seeds.push_back(t); touchR(); }
    bool fUnmark(int t) {   // only if everything stays derivable
        isF[t] = false; seeds.erase(find(seeds.begin(), seeds.end(), t)); if (closureOrder(false)) { nF--; buildSupport(); touchR(); return true; }
        isF[t] = true; seeds.push_back(t); return false; }
    vector<u64> curSet() const {''')
# rebuild move for a marked target x: nothing is freed, plans of at most frcLim new values
sub('walk.h', 'for (int s : seeds) { vis[s] = true; que[qt++] = s; }', 'for (int s : seeds) if (!freeMark[s]) { vis[s] = true; que[qt++] = s; }')
sub('walk.h', 'bool rebuildMove() { PFS(15, "rebuildMove");', 'int frcX = -1, frcLim = 0;\n    bool rebuildMove() { PFS(15, "rebuildMove");')
sub('walk.h', 'int x; int guard = 0; do { x = al[rng(nal)]; } while (fre(x) && ++guard < 100);\n        if (fre(x) || !anyRm(x)) return false;', 'const bool frc = frcX >= 0; int x = frcX; int guard = 0; if (!frc) { do { x = al[rng(nal)]; } while (fre(x) && ++guard < 100);\n        if (fre(x) || !anyRm(x)) return false; }')
sub('walk.h', 'bool up1 = gcMode ? rng.u() < gcUp', 'bool up1 = frc ? false : gcMode ? rng.u() < gcUp')
sub('walk.h', 'int f = computeRm(x, oRmCap);\n        if (!(f >= 2 || (f == 1 && up1)))', 'int f = computeRm(x, frc ? 0 : oRmCap); if (frc) f = frcLim;\n        if (!frc && !(f >= 2 || (f == 1 && up1)))')
sub('walk.h', 'bool ok = applyPlan(x, Rm, bestPlan, up1 ? 1 : 0);', 'bool ok = applyPlan(x, Rm, bestPlan, frc ? frcLim : up1 ? 1 : 0);')
# cooling loop
sub('gcg.cpp', '            evs++;\n', '            evs++;\n            if (soft && rng.u() < pf) softMove();\n')
sub('gcg.cpp', 'gcUp = min(0.5, s / max((size_t)50, pt.cand.size()));', 'gcUp = min(0.5, s / max((size_t)50, pt.cand.size())); if (soft) { sFr = fr; int q = min(9, (int)(fr * 10)); hF[q] += nF; hN[q]++; hC[q] += cost(); }')
sub('gcg.cpp', '        pRbL = pRb;\n    }', '        pRbL = pRb; if (soft) softEnd();\n    }')
sub('gcg.cpp', '    // one cooling from s = hi', '''    int soft = 0, mx = 99; double l0 = 1.5, l1 = 5, f1 = 0.6, pf = 0.05, pc = 0.2, sFr = 0; ll nMk = 0, nUn = 0, nCp = 0, nCt = 0, nFail = 0, nLate = 0; double hF[10] = {}, hN[10] = {}, hC[10] = {}; vector<int> tsl;
    bool complete(int t, int lim) { nCt++; frcX = t; frcLim = lim; bool ok = rebuildMove(); frcX = -1; if (!ok) return false; if (fUnmark(t)) { nCp++; return true; } return false; }
    // guaranteed way back: x = p +- r with p the nearest value of K or K o K (K = values derivable without t), then the same for r, until r is in K or K o K
    bool fallback(int t) {
        computeRmMulti({t}, 0); int qt = closureK(); vector<u64> K; for (int i = 0; i < qt; i++) K.push_back(val[que[i]]); releaseRm(); sort(K.begin(), K.end()); vector<u64> S1 = K; for (size_t i = 0; i < K.size(); i++) for (size_t j = i; j < K.size(); j++) fwdOps(K[i], K[j], L, [&](u64 r) { if (r) S1.push_back(r); }); sort(S1.begin(), S1.end()); S1.erase(unique(S1.begin(), S1.end()), S1.end());
        vector<u64> plan; u64 x = val[t]; for (int g = 0; g < 12; g++) { size_t i = lower_bound(S1.begin(), S1.end(), x) - S1.begin(); if (i < S1.size() && S1[i] == x) { if (g) plan.push_back(x); break; } if (g) plan.push_back(x); u64 b = 0, bd = ~0ull; for (size_t j = i ? i - 1 : 0; j < min(S1.size(), i + 1); j++) { u64 d = S1[j] > x ? S1[j] - x : x - S1[j]; if (d < bd) bd = d, b = S1[j]; } if (!b) return false; plan.push_back(b); x = bd; }
        touchR(); for (size_t i = plan.size(); i-- > 0;) { u64 w = plan[i]; if (look(w) >= 0 || !canAdd()) continue; enumerate(w); bool der = w == 1; for (auto& r : rel) if (relDerives(r)) { der = true; break; } if (!der) return false; int s = addFull(w); posv[s] = posv[t] - 1e-3 * (i + 1); }
        if (!fUnmark(t)) return false; nFb++; nFbV += plan.size(); return true; }
    ll nFb = 0, nFbV = 0;
    void softMove() {
        u64 tv = P.targets[rng(P.targets.size())]; int t = look(tv); if (t < 0 || isS[t] || t == one) return; const bool late = sFr >= f1; const double lam = l0 + (l1 - l0) * min(1.0, sFr / f1);
        if (!isF[t]) { if (!late && nF < mx && rng.u() < pow(gcUp, lam)) { fMark(t); nMk++; } return; }
        if (fUnmark(t)) { nUn++; return; }
        if (sFr > f1 + 0.1 && fallback(t)) return;
        if (rng.u() < pc) complete(t, late ? 5 : max(1, (int)(lam + rng.u())));
    }
    void softEnd() {
        nLate += nF; for (int r = 0; r < 60 && nF; r++) for (u64 tv : P.targets) { int t = look(tv); if (t >= 0 && isF[t] && !fUnmark(t) && !complete(t, 5)) fallback(t); }
        if (nF) { nFail++; vector<u64> S = bestSet; loadSet(S); } }
    // one cooling from s = hi''')
sub('gc_inc.h', '        oDeep = (int)c.get("deep", 0);', '        soft = (int)c.get("soft", 0); mx = (int)c.get("mx", mx); l0 = c.get("l0", l0); l1 = c.get("l1", l1); f1 = c.get("f1", f1); pf = c.get("pf", pf); pc = c.get("pc", pc);\n        oDeep = (int)c.get("deep", 0);')
sub('gc_inc.h', '    void extra() {', '''    void extra() {
        if (soft) { printf("  SOFT marks %lld unmarked %lld completed %lld of %lld tries, fallback %lld (%lld values), left at the end %lld, failed %lld | marked by tenth of the run", nMk, nUn, nCp, nCt, nFb, nFbV, nLate, nFail); for (int i = 0; i < 10; i++) printf(" %.1f", hF[i] / max(1.0, hN[i])); printf(" | length"); for (int i = 0; i < 10; i++) printf(" %.0f", hC[i] / max(1.0, hN[i])); printf("\\n"); }''')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcsoft'], check=True); print('built bin/gcsoft')

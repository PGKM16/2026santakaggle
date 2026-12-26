"""Builds bin/gcstat = gcmoves + a log of the rebuild search per temperature step (search unchanged; the clock reads cost a little time).
Output per step of plan=7:  'KIND <step> <s> <kind> calls hits-as-best accepted gain Mcycles'   kinds 1 = up to 2 new values (nearly complete), 3/4/5 = near X with 1/2/3 values
in P, 7 = y*d +- k and y/d, 6 = t3, 0 = everything else (additions, removals, preparation)
'RANK <kind> <tenth> n offers best'  position (by distance to X) of the kept candidates, in tenths of the list; offers = candidates that could be completed, best = became the
best plan of the call. 'CUT <kind> calls cut found': how often more than M candidates were found."""
import shutil, subprocess
from pathlib import Path
src = Path('runs/gcmoves_src'); dst = Path('runs/gcstat_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
def sub(f, a, b, n=1):
    s = (dst / f).read_text(); assert s.count(a) == n, (f, a[:70], s.count(a)); (dst / f).write_text(s.replace(a, b))
D = 'deep_inc.h'
sub(D, 'struct HY {', '''ll kCall[10] = {}, kBest[10] = {}, kAccS[10] = {}, kGainS[10] = {}, kCyc[10] = {}, rkN[10][10] = {}, rkO[10][10] = {}, rkB[10][10] = {}, cutC[10] = {}, cutN[10] = {}, cutF[10] = {}; ll offN = 0, bestN = 0;
struct KT { Walker& w; int k; u64 t; KT(Walker& w, int k) : w(w), k(k), t(__rdtsc()) { w.kCall[k]++; } ~KT() { w.kCyc[k] += __rdtsc() - t; } };
struct HY {''')
sub(D, 'auto run = [&](int M) { if', 'auto run = [&](int M) { cutC[kind]++; cutF[kind] += nc.size(); cutN[kind] += (int)nc.size() > M; if')
sub(D, 'nc.resize(M); }\n        for (auto& z : nc) { if (!(z.c == 1 ? inS1x(z.P) : okS(z.a) && okS(z.b))) continue; strip(z); finishP(z, lim, offer); } nc.clear(); };',
 'nc.resize(M); }\n        sort(nc.begin(), nc.end(), [](const NC& x, const NC& y) { return x.R < y.R; }); const size_t N = nc.size(); size_t q = 0;\n        for (auto& z : nc) { const int d = (int)(10 * q++ / N); rkN[kind][d]++; if (!(z.c == 1 ? inS1x(z.P) : okS(z.a) && okS(z.b))) continue; strip(z); const ll o0 = offN, b0 = bestN; finishP(z, lim, offer); rkO[kind][d] += offN > o0; rkB[kind][d] += bestN > b0; } nc.clear(); };')
sub(D, 'nc.clear(); kind = 3; { size_t i', 'nc.clear(); kind = 3; { KT kt(*this, 3); size_t i'); sub(D, '} run(32);', 'run(32); }')
sub(D, 'if (lim >= 2) { kind = 4;', 'if (lim >= 2) { kind = 4; KT kt(*this, 4);')
sub(D, 'if (lim >= 3 && bestC > 3 - f) { kind = 5;', 'if (lim >= 3 && bestC > 3 - f) { kind = 5; KT kt(*this, 5);')
sub(D, 'if (oH && bestC > 2 - f) { kind = 7;', 'if (oH && bestC > 2 - f) { kind = 7; KT kt(*this, 7);')
sub(D, 'if (oT3 && lim >= 4 && bestC > 4 - f) { kind = 6;', 'if (oT3 && lim >= 4 && bestC > 4 - f) { kind = 6; KT kt(*this, 6);')
W = 'walk.h'
sub(W, 'if (nh > nhMax) return; nh++; stOffer++;', 'if (nh > nhMax) return; nh++; stOffer++; offN++;')
sub(W, 'if (net < bestC || (net == bestC && sc > bScore)) { bestC = net; ties = 1; }', 'if (net < bestC || (net == bestC && sc > bScore)) { if (net <= lim - f) bestN++; bestC = net; ties = 1; }')
sub(W, 'int nh = 0, ties = 0, kind = 1, bScore = 0;', 'int nh = 0, ties = 0, kind = 1, bScore = 0; const u64 kt0 = __rdtsc(); kCall[1]++;')
sub(W, '        if (oDeep && f >= oDeepMin', '        kCyc[1] += __rdtsc() - kt0; if (oDeep && f >= oDeepMin')
sub(W, 'stRbHit++; vector<u64> bestPlan(bp, bp + nbp); dHit[bKind]++; ll c0 = cost();', 'stRbHit++; vector<u64> bestPlan(bp, bp + nbp); dHit[bKind]++; kBest[bKind]++; ll c0 = cost();')
sub(W, 'if (ok) { dAcc[bKind]++; dGain[bKind] += c0 - cost(); }', 'if (ok) { dAcc[bKind]++; dGain[bKind] += c0 - cost(); kAccS[bKind]++; kGainS[bKind] += c0 - cost(); }')
G = 'gc_inc.h'
sub(G, 'for (int g = 0; g < ppSeg; g++) { double hi = shi * pow(r, g), lo = hi * r;', 'u64 stT = __rdtsc(); for (int g = 0; g < ppSeg; g++) { double hi = shi * pow(r, g), lo = hi * r;')
sub(G, '            printf("  POP s %.3f len", lo);', '''            { u64 now = __rdtsc(); ll all = 0; for (int k = 1; k < 10; k++) all += kCyc[k]; kCyc[0] = (ll)(now - stT) - all; stT = now; for (int k = 0; k < 8; k++) if (k == 0 || kCall[k]) printf("KIND %d %.3f %d %lld %lld %lld %lld %.0f\\n", g, lo, k, kCall[k], kBest[k], kAccS[k], kGainS[k], kCyc[k] / 1e6); memset(kCall, 0, sizeof kCall); memset(kBest, 0, sizeof kBest); memset(kAccS, 0, sizeof kAccS); memset(kGainS, 0, sizeof kGainS); memset(kCyc, 0, sizeof kCyc); }
            printf("  POP s %.3f len", lo);''')
sub(G, '        if (jP > 0) printf("  JOINT', '''        for (int k = 3; k < 6; k++) { printf("CUT %d %lld %lld %lld\\n", k, cutC[k], cutN[k], cutF[k]); for (int d = 0; d < 10; d++) printf("RANK %d %d %lld %lld %lld\\n", k, d, rkN[k][d], rkO[k][d], rkB[k][d]); }
        if (jP > 0) printf("  JOINT''')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcstat'], check=True); print('built gcstat')

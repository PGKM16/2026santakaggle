"""Builds bin/gcfar = bin/gcrban (needs runs/gcban_src, tools/build_relay.py ENGINE_DIR ban) + rebuilds with a LARGE remainder (census, gap g3far / g4far).
deepNear only tries X = P +- R for the products P nearest to X. New, cfg far=<n>: per deep rebuild n random multipliers m (half from K: 3 new values, half from S1: 4 new values), ALL w of the
near list with P = w * m between X / 2^far_b and 16 X and |X - P| > X / 2^far_b, R looked up in S1(K). far=0: unchanged search. Prints lookups and exact solutions; kind 8 in the RB line."""
import shutil, subprocess
from pathlib import Path
S, D = Path('runs/gcban_src'), Path('runs/gcfar_src'); shutil.rmtree(D, ignore_errors=True); shutil.copytree(S, D)
def sub(f, a, b):
    s = (D / f).read_text(); assert s.count(a) == 1, (f, s.count(a), a); (D / f).write_text(s.replace(a, b))
sub('deep_inc.h', '    if (oH && bestC > 2 - f) { kind = 7;', '''    if (oFar && lim >= 3 && bestC > 3 - f) { kind = 8; const u64 gap = max<u64>(1, X >> farB), top = X > L / 16 ? L : 16 * X;
        for (int q = 0; q < oFar; q++) { const bool four = lim >= 4 && (q & 1); const u64 m = four ? S[rng(ns)] : kv[rng(n)]; if (m < 2 || (four && !okS(m)) || m > X) continue;
            auto rng2 = [&](u64 lo, u64 hi, bool below) { if (lo > hi) return; size_t i = nl.lb(max<u64>(2, (lo + m - 1) / m)), e = nl.lb(hi / m + 1); const Z HM = zset(m * HC), HX = zset(X * HC); nFarL += e > i ? e - i : 0;
                for (; i < e; i += 8) { Z hp = _mm512_mullo_epi64(_mm512_loadu_si512(S.data() + min(i, ns - 8)), HM); M8 t = i <= ns - 8 ? tailMask((int)min<size_t>(8, e - i)) : (M8)0; if (!t) break;
                    unsigned h = flt8(sf, fw, below ? _mm512_sub_epi64(HX, hp) : _mm512_sub_epi64(hp, HX)) & t;
                    if (h) eachBit(h, [&](int l) { const u64 w = S[i + l], P = w * m, R = P > X ? P - X : X - P; if (P > L || !R || P == X || w == m) return; if (!okS(w) || !(inKv(R) || inS1v(R))) return;
                        NC z{R, P, w, four ? m : 0, 3}; strip(z); nFarS++; finishP(z, lim, offer); }); } };
            rng2(gap, X - gap, true); if (X + gap < top) rng2(X + gap, top, false); } }
    if (oH && bestC > 2 - f) { kind = 7;''')
sub('deep_inc.h', 'int oH = 0;', 'int oH = 0; int oFar = 0, farB = 11; ll nFarL = 0, nFarS = 0;')
sub('gc_inc.h', 'oH = (int)c.get("h", 0);', 'oH = (int)c.get("h", 0); oFar = (int)c.get("far", 0); farB = (int)c.get("far_b", 11);')
sub('gc_inc.h', 'for (int k = 1; k < 8; k++) printf(" %d:%lld/%lld/%lld"', 'printf(" far lookups %lld solutions %lld", nFarL, nFarS); for (int k = 1; k < 10; k++) printf(" %d:%lld/%lld/%lld"')
# second gap (g4quot): X = (S1*S1 +- rest) * k or / k (+- k'). cfg hy=<n>: per deep rebuild n random y from the divisor list of the h=1 search (y = X/k, (X +- k')/k, X*k, X/d), S1*S1 products nearest to y. kind 9
sub('deep_inc.h', '    if (oT3 && lim >= 4', '''    if (oHy && oH && lim >= 4 && bestC > 3 - f && !hy.empty()) { kind = 9; const size_t lo = nl.lb(2);
        for (int q = 0; q < oHy; q++) { const HY h = hy[rng(hy.size())]; const u64 y = h.y; const int c0 = 1 + (h.z != 0) + (h.d != 0); if (y < 64 || y == X || inKv(y) || c0 + 2 > lim) continue;
            auto of2 = [&](const u64* pl, int m) { u64 p[12]; int k = 0; if (h.d) p[k++] = h.d; for (int i = 0; i < m; i++) if (pl[i] != h.d && pl[i] != X && pl[i] != y) p[k++] = pl[i]; p[k++] = y; if (h.z) p[k++] = h.z; if (k <= 8) offer(p, k); };
            const size_t e = min(nl.lb((u64)sqrtl((long double)y) + 2), ns); if (lo >= e) continue; const double thr = (double)(1 << rng(4)) * oM * (double)y / ((double)(e - lo) * 2 * ns / 30.0); const u64 T = thr >= 4e18 ? (u64)4e18 : (u64)thr;
            size_t j = min(nl.lb(y / S[lo] + 1), ns - 1); nc.clear(); nHyS++;
            for (size_t i = lo; i < e; i++) { const u64 B = S[i], Q = y / B; while (j > 0 && S[j] > Q) j--;
                auto one = [&](u64 A) { const u64 P = A * B, R = P > y ? P - y : y - P; if (R < T && P != X && q1(A) && q1(B)) nc.push_back({R, P, A, B, 3}); };
                if (S[j] <= Q && S[j] > 1) one(S[j]); if (j + 1 < ns && S[j + 1] <= L / B) one(S[j + 1]); }
            if ((int)nc.size() > oM) { nth_element(nc.begin(), nc.begin() + oM, nc.end(), [](const NC& x, const NC& y) { return x.R < y.R; }); nc.resize(oM); }
            for (auto& z : nc) if (okS(z.a) && okS(z.b)) { strip(z); finishP(z, lim - c0, of2); } nc.clear(); } }
    if (oT3 && lim >= 4''')
sub('deep_inc.h', 'vector<HC_> hc; int oH = 0;', 'vector<HC_> hc; int oHy = 0; ll nHyS = 0; int oH = 0;')
sub('gc_inc.h', 'oH = (int)c.get("h", 0);', 'oH = (int)c.get("h", 0); oHy = (int)c.get("hy", 0);')
# meter: time and valid plans (affordable, not the old way) per kind of deep rebuild
sub('deep_inc.h', 'int oH = 0; int oFar', 'int oH = 0; u64 kT[10] = {}, kLast = 0; ll kOff[10] = {}; int kNow = 0; void kt(int k) { u64 t = __rdtsc(); kT[kNow] += t - kLast; kLast = t; kNow = k; } struct KG { Walker& w; ~KG() { w.kt(0); } }; int oFar')
sub('deep_inc.h', '    nc.clear(); kind = 3; {', '    kLast = __rdtsc(); kNow = 3; KG kg{*this}; nc.clear(); kind = 3; {')
for k in (4, 5, 7, 8, 9): sub('deep_inc.h', f'kind = {k};', f'kind = {k}; kt({k});')
sub('walk.h', '// too expensive, or the old way', '\n            kOff[kind]++;')
sub('gc_inc.h', 'printf(" far lookups', 'printf(" valid/Mcycles"); for (int k = 3; k < 10; k++) printf(" %d:%lld/%.0f", k, kOff[k], kT[k] / 1e6); printf(" far lookups')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(D / 'gcg.cpp'), '-o', 'bin/gcfar'], check=True); print('built gcfar')

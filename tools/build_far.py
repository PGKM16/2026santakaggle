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
sub('gc_inc.h', 'for (int k = 1; k < 8; k++) printf(" %d:%lld/%lld/%lld"', 'printf(" far lookups %lld solutions %lld", nFarL, nFarS); for (int k = 1; k < 9; k++) printf(" %d:%lld/%lld/%lld"')
# meter: time and valid plans (affordable, not the old way) per kind of deep rebuild
sub('deep_inc.h', 'int oH = 0; int oFar', 'int oH = 0; u64 kT[10] = {}, kLast = 0; ll kOff[10] = {}; int kNow = 0; void kt(int k) { u64 t = __rdtsc(); kT[kNow] += t - kLast; kLast = t; kNow = k; } struct KG { Walker& w; ~KG() { w.kt(0); } }; int oFar')
sub('deep_inc.h', '    nc.clear(); kind = 3; {', '    kLast = __rdtsc(); kNow = 3; KG kg{*this}; nc.clear(); kind = 3; {')
for k in (4, 5, 7, 8): sub('deep_inc.h', f'kind = {k};', f'kind = {k}; kt({k});')
sub('walk.h', '// too expensive, or the old way', '\n            kOff[kind]++;')
sub('gc_inc.h', 'printf(" far lookups', 'printf(" valid/Mcycles"); for (int k = 3; k < 9; k++) printf(" %d:%lld/%.0f", k, kOff[k], kT[k] / 1e6); printf(" far lookups')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(D / 'gcg.cpp'), '-o', 'bin/gcfar'], check=True); print('built gcfar')

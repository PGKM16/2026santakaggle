"""Slow-cooling engine + rebuilds with 5-7 new values (exp M2). usage: python3 tools/build_six.py ENGINE_DIR -> bin/gc6
Near-miss X = P +- R where the remainder is a sum or difference of two simple values, R = s +- t with s, t in S1 u K (S1 = K o K).
P = w o k (total 5 new values) or P = A * B (total 6). cfg: six = remainders tried per rebuild (0 = off, engine unchanged), sixf = smallest private cone."""
import shutil, subprocess, sys
from pathlib import Path
d = Path('runs/gc6_src'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(Path(sys.argv[1]) / 'engine', d)
def patch(f, *R):
    s = (d / f).read_text()
    for a, b in R: assert s.count(a) == 1, (f, s.count(a), a); s = s.replace(a, b)
    (d / f).write_text(s)
patch('deep_inc.h',
  ('struct HY { u64 y, z, d; };', '''int oSix = 0, oSixF = 5; vector<u64> nlH; ll sTry = 0, sHit = 0, sCyc = 0;
// R = s + t or |s - t| with s, t in S1 u K: up to mx pairs. Only pairs whose larger member lies in R/2 .. 8R (others are rare), from a random place
template <class F> int splitTwo(u64 R, int mx, F f) {
    const auto& S = nl.v; size_t n = S.size(); if (nlH.size() < n + 8) { nlH.assign(n + 8, 0); for (size_t i = 0; i < n; i++) nlH[i] = S[i] * HC; }
    auto ok = [&](u64 a) { return inKv(a) || inS1x(a); };
    const size_t i0 = nl.lb(max<u64>(1, R / 2)); n = R > L / 8 ? n : nl.lb(8 * R); if (n <= i0) return 0;
    const Z HR = zset(R * HC); const size_t blk = (n - i0 + 7) / 8, o = rng(blk); int got = 0;
    for (size_t q = 0; q < blk && got < mx; q++) { const size_t i = i0 + (q + o < blk ? q + o : q + o - blk) * 8; const unsigned t = tailMask((int)min<size_t>(8, n - i)); const Z h = _mm512_loadu_si512(nlH.data() + i);
        unsigned m = flt16(sf, fw, _mm512_sub_epi64(HR, h), _mm512_add_epi64(HR, h)) & (t | t << 8);
        for (; m && got < mx; m &= m - 1) { const int l = __builtin_ctz(m); const u64 a = S[i + (l & 7)], b = l >= 8 ? a + R : R > a ? R - a : 0;
            if (!b || b == a || b > L || (l < 8 && b > a) || a == R || b == R || !ok(b) || !ok(a)) continue; f(a, b); got++; } }
    return got;
}
struct HY { u64 y, z, d; };'''),
  ('    nl.build(o, n);\n', '    nl.build(o, n); nlH.clear();\n'),
  ('nc.resize(M); }\n        for (auto& z : nc)', '''nc.resize(M); }
        if (oSix && f >= oSixF && lim >= nc6(nc)) for (auto& z : nc) if (z.c >= 2) six.push_back(z);
        for (auto& z : nc)'''),
  ('    nc.clear(); kind = 3;', '    six.clear(); nc.clear(); kind = 3;'),
  ('    if (oT3 && lim >= 4 && bestC > 4 - f) {', '''    if (!six.empty()) { kind = 8; const u64 c0 = __rdtsc();
        // cheapest total first, inside it the smallest remainders
        for (int c = 2; c <= 3; c++) { if (c + 3 > lim || bestC < c + 3 - f || (bestC == c + 3 - f && bestC < 0)) continue;
            auto e = partition(six.begin(), six.end(), [&](const NC& z) { return z.c == c; }); const size_t M = min<size_t>(oSix, e - six.begin()); if (!M) continue;
            nth_element(six.begin(), six.begin() + (M - 1), e, [](const NC& x, const NC& y) { return x.R < y.R; }); int found = 0;
            for (size_t i = 0; i < M && found < 2; i++) { NC z = six[i]; if (z.R < 2 || !okS(z.a) || !okS(z.b)) continue; strip(z); sTry++;
                int g = splitTwo(z.R, 1, [&](u64 s, u64 t) { u64 p[8]; int n = 0; auto put = [&](u64 v) { if (!v || inKv(v)) return; for (int j = 0; j < n; j++) if (p[j] == v) return; p[n++] = v; };
                    put(z.a); put(z.b); put(s); put(t); put(z.P); put(z.R); offer(p, n); });
                found += g; sHit += g; } }
        sCyc += __rdtsc() - c0; }
    if (oT3 && lim >= 4 && bestC > 4 - f) {'''),
  ('template <class OF> void deepNear(', '''vector<NC> six; static int nc6(const vector<NC>& v) { return v.empty() ? 99 : v[0].c + 3; }
template <class OF> void deepNear('''))
patch('gc_inc.h', ('for (int k = 1; k < 8; k++) printf(" %d:%lld/%lld/%lld"', 'for (int k = 1; k < 9; k++) printf(" %d:%lld/%lld/%lld"'),
  ('oH = (int)c.get("h", 0);', 'oH = (int)c.get("h", 0); oSix = (int)c.get("six", 0); oSixF = (int)c.get("sixf", 5);'),
  ('    void extra() {', '    void extra() {\n        if (oSix) printf("  SIX tried %lld hit %lld cyc/try %.0f\\n", sTry, sHit, (double)sCyc / max(1ll, sTry));'))
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(d / 'gcg.cpp'), '-o', 'bin/gc6'], check=True)

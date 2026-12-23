// conefast: rebuild a value X whose private cone has f helpers from the rest of the program with <= f-1 new helpers. Same job and output
// format as src/cone.cpp (engine session), but a lottery at full speed instead of an exact sweep.
// Notation: V = kept values, C1 = V op V, C2 = C1 op V (values with 1 / 2 new helpers). Shapes with 5 new helpers, partner y always in C2:
//   A  X = +-a +-c +-o     (a, c in C2, o in V)            many ways to split the same sum -> a random share FRAC of the o is enough
//   B  X = +-y +- c*o      (c in C2, o in V)
//   C  X = +-y +- d1*d2    (d1, d2 in C1)
// and with 4 new helpers X = +-a +-c. One of the terms must have the size of X, so only that term is enumerated and the partner looked up.
// Lists are sorted, so partners are monotone and a bitmap over the leading bits of the value is read almost sequentially; survivors go
// to a hash bitmap, then to an exact search. Expected hits ~ lookups * density of C2 near X (about 1e-11 on register-full puzzles).
// Job types: J (as cone.cpp) and JL (pool_cone, E30): header 'JL id X f limit nkept nforb nleaf', then kept, forbidden and LEAF values; leaf values
// are used only as the outer leaf o of shape A and the multiplier of shape B (no tables), so a large pool costs one sweep per value, not a bigger C2.
// usage: conefast JOBS OUT [FRAC=0.35] [SEED=1] [SLACK=0] [PROD=1]      build: g++ -O3 -march=native -std=c++20 -w src/conefast.cpp -o bin/conefast
#include <bits/stdc++.h>
#include <immintrin.h>
using namespace std; typedef unsigned long long u64; typedef __int128 i128; typedef __m512i Z;
static u64 L, X; static vector<u64> V, F, C1, C2, tmp;
static const int BB = 28, HB = 29; static int SH; static vector<unsigned> bm, hb; static const u64 HC = 0x9E3779B97F4A7C15ULL;
static inline bool in(const vector<u64>& s, u64 v) { return binary_search(s.begin(), s.end(), v); }
struct Step { u64 v; char op; u64 a, b; };
template <class Fn> static inline void fwd(u64 a, u64 b, Fn f) { if (a + b <= L) f(a + b, '+', a, b); if (a > b) f(a - b, '-', a, b); if (b > a) f(b - a, '-', b, a); if (a > 1 && b > 1) { if ((i128)a * b <= L) f(a * b, '*', a, b); if (a > b && a % b == 0) f(a / b, '/', a, b); if (b > a && b % a == 0) f(b / a, '/', b, a); } }
template <class Fn> static inline void inv(u64 t, u64 a, Fn f) { if (t > a) f(t - a, '+', a, t - a); if (a > t) f(a - t, '-', a, a - t); if (t + a <= L) f(t + a, '-', t + a, a); if (a > 1) { if (t % a == 0 && t / a > 1) f(t / a, '*', a, t / a); if (t > 1 && a % t == 0 && a / t > 1) f(a / t, '/', a, a / t); if ((i128)t * a <= L) f(t * a, '/', t * a, a); } }
static vector<u64> OLS;                                   // JL leaf-only values (sorted), available as leaves
static bool derive(u64 v, vector<Step>& out) {
    if (in(V, v) || in(OLS, v)) return true; bool hit = false;
    for (u64 o : V) { inv(v, o, [&](u64 c, char op, u64 a, u64 b) { if (!hit && in(V, c)) { out.push_back({v, op, a, b}); hit = true; } }); if (hit) return true; }
    for (u64 o : V) { inv(v, o, [&](u64 c, char op, u64 a, u64 b) { if (!hit && in(C1, c)) { vector<Step> s; if (derive(c, s)) { out.insert(out.end(), s.begin(), s.end()); out.push_back({v, op, a, b}); hit = true; } } }); if (hit) return true; }
    return false;
}
static void radix(vector<u64>& a) { size_t n = a.size(); tmp.resize(n); static vector<unsigned> c(6 << 11); fill(c.begin(), c.end(), 0); for (u64 v : a) for (int k = 0; k < 6; k++) c[(k << 11) + (v >> (11 * k) & 2047)]++;
    for (int k = 0; k < 6; k++) { unsigned* p = &c[k << 11], s = 0; for (int i = 0; i < 2048; i++) { unsigned t = p[i]; p[i] = s; s += t; } for (u64 v : a) tmp[p[v >> (11 * k) & 2047]++] = v; a.swap(tmp); } }
static u64 nLook, nP1; struct Hit { u64 v, y; }; static vector<Hit> hits;
// for v in arr[lo, hi): p = v * mul; partner y = t - p (mode 0), p - t (1), p + t (2)
static void scan(const u64* arr, size_t lo, size_t hi, u64 mul, u64 t, int mode) {
    if (hi <= lo) return; nLook += hi - lo; const Z M = _mm512_set1_epi64(mul), T = _mm512_set1_epi64(t), S31 = _mm512_set1_epi64(31), one = _mm512_set1_epi64(1), H = _mm512_set1_epi64(HC); const bool m1 = mul == 1; const __m128i shc = _mm_cvtsi32_si128(SH);
    for (size_t i = lo; i < hi; i += 8) { __mmask8 k = hi - i >= 8 ? 255 : (1 << (hi - i)) - 1; Z v = _mm512_maskz_loadu_epi64(k, arr + i), p = m1 ? v : _mm512_mullo_epi64(v, M); Z y = mode == 0 ? _mm512_sub_epi64(T, p) : mode == 1 ? _mm512_sub_epi64(p, T) : _mm512_add_epi64(p, T);
        Z b = _mm512_srl_epi64(y, shc); Z w = _mm512_cvtepu32_epi64(_mm512_mask_i64gather_epi32(_mm256_setzero_si256(), k, _mm512_srli_epi64(b, 5), bm.data(), 4)); k = _mm512_mask_test_epi64_mask(k, w, _mm512_sllv_epi64(one, _mm512_and_si512(b, S31))); if (!k) continue;
        nP1 += __builtin_popcount(k); b = _mm512_srli_epi64(_mm512_mullo_epi64(y, H), 64 - HB); w = _mm512_cvtepu32_epi64(_mm512_mask_i64gather_epi32(_mm256_setzero_si256(), k, _mm512_srli_epi64(b, 5), hb.data(), 4)); k = _mm512_mask_test_epi64_mask(k, w, _mm512_sllv_epi64(one, _mm512_and_si512(b, S31)));
        if (k) { alignas(64) u64 ya[8], va[8]; _mm512_store_si512(ya, y); _mm512_store_si512(va, v); for (; k; k &= k - 1) { int l = __builtin_ctz(k); if (in(C2, ya[l])) hits.push_back({va[l], ya[l]}); } } }
}
int main(int argc, char** argv) {
    ifstream f_(argv[1]); FILE* fo = fopen(argv[2], "a"); double frac = argc > 3 ? atof(argv[3]) : 0.35; mt19937_64 rg(argc > 4 ? atoll(argv[4]) : 1); int slack = argc > 5 ? atoi(argv[5]) : 0, prod = argc > 6 ? atoi(argv[6]) : 1; string tag; bm.resize(1u << (BB - 5)); hb.resize(1u << (HB - 5));
    while (f_ >> tag) {
        string id; int f; size_t nv, nf, nl = 0; f_ >> id >> X >> f >> L >> nv >> nf; if (tag == "JL") f_ >> nl; V.resize(nv); F.resize(nf); vector<u64> OL(nl); for (auto& v : V) f_ >> v; for (auto& v : F) f_ >> v; for (auto& v : OL) f_ >> v; sort(V.begin(), V.end()); sort(F.begin(), F.end());
        vector<u64> VO = V; for (u64 o : OL) if (o != X && !in(V, o) && !in(F, o)) VO.push_back(o); OLS.clear(); for (u64 o : VO) if (!in(V, o)) OLS.push_back(o); sort(OLS.begin(), OLS.end());   // outer leaves: kept values + leaf-only pool values
        auto t0 = chrono::steady_clock::now(); auto el = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
        C1.clear(); for (size_t i = 0; i < nv; i++) for (size_t j = i; j < nv; j++) fwd(V[i], V[j], [&](u64 w, char, u64, u64) { C1.push_back(w); }); for (u64 v : V) C1.push_back(v); sort(C1.begin(), C1.end()); C1.erase(unique(C1.begin(), C1.end()), C1.end());
        vector<u64> D; for (u64 c : C1) if (c != X && !in(F, c)) D.push_back(c); C1.swap(D);
        C2.clear(); C2.reserve(C1.size() * nv * 5 / 2 + 16); for (u64 o : V) { u64 q = o > 1 ? L / o : 0; for (u64 c : C1) { if (c + o <= L) C2.push_back(c + o); if (c != o) C2.push_back(c > o ? c - o : o - c); if (c > 1 && c <= q) C2.push_back(c * o); }
            if (o > 1) { double io = 1.0 / o; for (u64 c : C1) if (c > o) { double r = c * io; if (fabs(r - nearbyint(r)) < 1e-6 * r + 1e-9 && c % o == 0) C2.push_back(c / o); } } }
        for (u64 v : C1) C2.push_back(v); radix(C2); C2.erase(unique(C2.begin(), C2.end()), C2.end()); double tg = el();
        SH = max(0, 64 - __builtin_clzll(L) - BB); fill(bm.begin(), bm.end(), 0); fill(hb.begin(), hb.end(), 0); for (u64 v : C2) { u64 b = v >> SH; bm[b >> 5] |= 1u << (b & 31); b = v * HC >> (64 - HB); hb[b >> 5] |= 1u << (b & 31); }
        nLook = nP1 = 0; int found = 0, bh = 99; auto LB = [&](const vector<u64>& A, u64 v) { return (size_t)(lower_bound(A.begin(), A.end(), v) - A.begin()); };
        set<vector<u64>> seen; auto rec = [&](vector<Step> s) {   // complete derivation ending in X: check it exactly, count distinct new helpers
            set<u64> have(VO.begin(), VO.end()), nw; vector<Step> o; for (auto& z : s) { if (have.count(z.v)) continue; u64 r = z.op == '+' ? z.a + z.b : z.op == '-' ? z.a - z.b : z.op == '*' ? z.a * z.b : z.a / z.b; if (!have.count(z.a) || !have.count(z.b) || r != z.v || z.v < 1 || z.v > L || (z.op == '/' && z.a % z.b) || (z.op == '-' && z.a <= z.b) || (z.op == '*' && (i128)z.a * z.b > L) || (z.v != X && in(F, z.v))) return; have.insert(z.v); if (z.v != X) nw.insert(z.v); o.push_back(z); if (z.v == X) break; }
            if (o.empty() || o.back().v != X || (int)nw.size() > f - 1 + slack || !seen.insert(vector<u64>(nw.begin(), nw.end())).second || found >= 200) return; found++; bh = min(bh, (int)nw.size());
            fprintf(fo, "H %s %llu %d %d\n", id.c_str(), X, f, (int)nw.size()); for (auto& z : o) fprintf(fo, "%llu %c %llu %llu\n", z.v, z.op, z.a, z.b); };
        auto two = [&](u64 a, u64 y, vector<Step>& s) { return derive(a, s) && derive(y, s); };
        // X = a op y directly (<= 4 new helpers)
        auto drain = [&](auto fin) { for (auto& h : hits) fin(h.v, h.y); hits.clear(); }; const u64* c2 = C2.data();
        scan(c2, LB(C2, X / 2), LB(C2, X), 1, X, 0); drain([&](u64 a, u64 y) { vector<Step> s; if (two(a, y, s)) { s.push_back({X, '+', a, y}); rec(s); } });
        scan(c2, LB(C2, X + 1), C2.size(), 1, X, 1); drain([&](u64 a, u64 y) { vector<Step> s; if (two(a, y, s)) { s.push_back({X, '-', a, y}); rec(s); } });
        if (f - 1 + slack >= 5) {
            for (u64 o : VO) { if ((rg() >> 11) * 0x1.0p-53 >= frac) continue;     // shape A
                auto ends = [&](u64 a, u64 y, u64 w, char o1, u64 l, u64 r, char o2, u64 l2, u64 r2) { vector<Step> s; if (!two(a, y, s)) return; s.push_back({w, o1, l, r}); s.push_back({X, o2, l2, r2}); rec(s); };
                if (X > o) { u64 t = X - o; scan(c2, LB(C2, t / 2), LB(C2, t), 1, t, 0); drain([&](u64 a, u64 y) { ends(a, y, y + o, '+', y, o, '+', a, y + o); });
                    scan(c2, LB(C2, t + 1), C2.size(), 1, t, 1); drain([&](u64 a, u64 y) { if (y > o) ends(a, y, y - o, '-', y, o, '-', a, y - o); else if (o > y) ends(a, y, o - y, '-', o, y, '+', a, o - y); }); }
                u64 t = X + o; if (t < (1ULL << 62)) { scan(c2, LB(C2, t / 2), min(C2.size(), LB(C2, t)), 1, t, 0); drain([&](u64 a, u64 y) { if (y > o) ends(a, y, y - o, '-', y, o, '+', a, y - o); else if (a > o) ends(a, y, a - o, '-', a, o, '+', a - o, y); });
                    scan(c2, LB(C2, t + 1), C2.size(), 1, t, 1); drain([&](u64 a, u64 y) { if (y + o <= L) ends(a, y, y + o, '+', y, o, '-', a, y + o); }); }
                if (o > X) { u64 t = o - X; scan(c2, LB(C2, t / 2), LB(C2, t), 1, t, 0); drain([&](u64 a, u64 y) { ends(a, y, o - a, '-', o, a, '-', o - a, y); });
                    scan(c2, LB(C2, t + 1), C2.size(), 1, t, 1); drain([&](u64 a, u64 y) { if (y + o <= L) ends(a, y, y + o, '+', y, o, '-', y + o, a); }); } }   // X = (y + o) - a with o > X (gap found in E29)
            auto products = [&](const vector<u64>& A, u64 m, size_t from) {        // X = y + p, p - y, y - p with p = v * m
                auto fin = [&](int md) { drain([&](u64 v, u64 y) { vector<Step> s; if (!derive(v, s) || !derive(m, s) || !derive(y, s)) return; u64 p = v * m; s.push_back({p, '*', v, m}); if (md == 0) s.push_back({X, '+', y, p}); else if (md == 1) s.push_back({X, '-', p, y}); else s.push_back({X, '-', y, p}); rec(s); }); };
                size_t e1 = LB(A, (X - 1) / m + 1), e2 = LB(A, L / m + 1), e3 = L > X ? LB(A, (L - X) / m + 1) : 0; from = max(from, LB(A, 2)); scan(A.data(), from, e1, m, X, 0); fin(0); scan(A.data(), max(from, LB(A, X / m + 1)), e2, m, X, 1); fin(1); scan(A.data(), from, e3, m, X, 2); fin(2); };
            if (prod) { for (u64 o : VO) if (o > 1) products(C2, o, 0); for (size_t i = 0; i < C1.size(); i++) { u64 d = C1[i]; if (d < 2) continue; if ((i128)d * d > L) break; products(C1, d, i); } }   // shapes B, C
        }
        if (!found) fprintf(fo, "N %s %llu %d\n", id.c_str(), X, f); fflush(fo);
        fprintf(stderr, "%s X %llu f %d | kept %zu C1 %zu C2 %zu | best h %d | %.1f s (lists %.1f s, %.2fe9 lookups, %.1f %% pass, %d hits)\n", id.c_str(), X, f, nv, C1.size(), C2.size(), bh, el(), tg, nLook / 1e9, 100.0 * nP1 / max<u64>(1, nLook), found);
    }
}

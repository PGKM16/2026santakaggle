// Exact ending of depth 6 over fixed values: is t reachable from the values V with 6 instructions (5 new helpers)?
// Meet in the middle at a helper y that is itself made with 3 instructions: y in F3 (3 steps from V) and y in B3 (t is 3 steps from y).
// F3 is enumerated (about 1e10) against B3 (sorted, about 1e8) in value ranges that fit the cache.
// Then the trees without a subtree of 3 operations: y in F2 (2 steps) and t = 4 steps from y through a one-step value (y o x in B2, x in F1) or another two-step value (y o x in B1, x in F2).
// Covered: all trees of 6 operations; helpers used twice only as x+x, x*x. Not covered: a quotient of two new helpers where neither step is found from the other side.
// depth=5: y in F2 against B3 and y in F3 against B2, all trees of 5 operations.
// stdin: L n v1..vn t ; argv: threads depth(6|5) maxhits ; output "HIT y : new values ... " lines, "DONE" with counts and seconds
#include <bits/stdc++.h>
#include <parallel/algorithm>
#include <omp.h>
using namespace std; typedef unsigned long long u64; typedef unsigned __int128 u128; typedef vector<u64> V64;
u64 L; static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
static void uniq(V64& a) { __gnu_parallel::sort(a.begin(), a.end()); a.erase(unique(a.begin(), a.end()), a.end()); }
template <class F> static inline void fwd(u64 x, u64 v, F f) { if (x + v <= L) f(x + v); if (x > v) f(x - v); else if (v > x) f(v - x); if (x <= L / v) f(x * v); if (v > 1 && x % v == 0) f(x / v); if (x > 1 && v > x && v % x == 0) f(v / x); }
// y with y o x = b for some operation and order
template <class F> static inline void inv(u64 b, u64 x, F f) { if (b > x) f(b - x); if (b + x <= L) f(b + x); if (x > b) f(x - b); if (x > 1 && b % x == 0) f(b / x); if (b <= L / x) f(b * x); if (b > 1 && x % b == 0) f(x / b); }
template <class G> static V64 par(size_t n, G g) {   // g(i, out) for all i, results joined, sorted, unique (sorted per thread first to save memory)
    int T = omp_get_max_threads(); vector<V64> o(T);
#pragma omp parallel
    { V64& q = o[omp_get_thread_num()]; size_t lim = 1 << 25;
#pragma omp for schedule(dynamic, 256)
      for (size_t i = 0; i < n; i++) { g(i, q); if (q.size() > lim) { sort(q.begin(), q.end()); q.erase(unique(q.begin(), q.end()), q.end()); lim = max<size_t>(1 << 25, 2 * q.size()); } }
      sort(q.begin(), q.end()); q.erase(unique(q.begin(), q.end()), q.end()); }
    while (o.size() > 1) { V64 a = move(o.back()); o.pop_back(); V64 b = move(o.back()); o.pop_back(); V64 c(a.size() + b.size()); __gnu_parallel::merge(a.begin(), a.end(), b.begin(), b.end(), c.begin()); V64().swap(a); V64().swap(b); c.erase(unique(c.begin(), c.end()), c.end()); o.insert(o.begin(), move(c)); }
    return move(o[0]); }
// t from the set S in at most k steps: new values (without t); plain recursion, only for tracing hits
struct Reach { V64 S; unordered_set<u64> H; V64 F1; map<u64, array<u64, 2>> how;
    Reach(V64 s) : S(s), H(s.begin(), s.end()) { set<u64> f; for (size_t i = 0; i < S.size(); i++) for (size_t j = i; j < S.size(); j++) fwd(S[i], S[j], [&](u64 r) { if (!H.count(r)) f.insert(r); }); F1.assign(f.begin(), f.end()); }
    bool r1(u64 t) { bool ok = H.count(t); for (size_t i = 0; i < S.size() && !ok; i++) inv(t, S[i], [&](u64 y) { ok |= H.count(y); }); return ok; }
    bool r2(u64 t, V64& o) { if (r1(t)) return true; bool ok = false; for (u64 v : S) { inv(t, v, [&](u64 y) { if (!ok && r1(y)) { ok = true; o.push_back(y); } }); if (ok) return true; }
        if (t % 2 == 0 && r1(t / 2)) { o.push_back(t / 2); return true; } u64 q = sqrtl((long double)t); while (q * q > t) q--; while ((q + 1) * (q + 1) <= t) q++; if (q * q == t && r1(q)) { o.push_back(q); return true; } return false; }
    bool r3(u64 t, V64& o) { if (r2(t, o)) return true; for (u64 v : S) { bool ok = false; inv(t, v, [&](u64 y) { if (ok) return; V64 p; if (r2(y, p)) { ok = true; o.insert(o.end(), p.begin(), p.end()); o.push_back(y); } }); if (ok) return true; }
        for (u64 x : F1) { bool ok = false; inv(t, x, [&](u64 y) { if (!ok && r1(y)) { ok = true; o.push_back(x); o.push_back(y); } }); if (ok) return true; } return false; } };
int main(int argc, char** argv) {
    int T = argc > 1 ? atoi(argv[1]) : 1, D = argc > 2 ? atoi(argv[2]) : 6; size_t mh = argc > 3 ? atoi(argv[3]) : 20; omp_set_num_threads(T); double t0 = now();
    size_t n; u64 t; cin >> L >> n; V64 V(n); for (auto& v : V) cin >> v; cin >> t; sort(V.begin(), V.end()); V.erase(unique(V.begin(), V.end()), V.end()); n = V.size();
    V64 P, S; for (size_t i = 0; i < n; i++) for (size_t j = i; j < n; j++) { u64 a = V[i], b = V[j]; if (a + b <= L) S.push_back(a + b); if (b > a) S.push_back(b - a); if (a <= L / b) P.push_back(a * b); if (a > 1 && b % a == 0) P.push_back(b / a); }
    uniq(P); uniq(S); V64 F1(P); F1.insert(F1.end(), S.begin(), S.end()); uniq(F1);
    V64 F2 = par(F1.size(), [&](size_t i, V64& o) { u64 x = F1[i]; for (u64 v : V) fwd(x, v, [&](u64 r) { o.push_back(r); }); fwd(x, x, [&](u64 r) { o.push_back(r); }); });
    V64 B1; for (u64 v : V) inv(t, v, [&](u64 y) { B1.push_back(y); }); uniq(B1);
    auto lift = [&](const V64& B, const V64& X) { return B.size() >= X.size() ? par(B.size(), [&](size_t i, V64& o) { for (u64 x : X) inv(B[i], x, [&](u64 y) { o.push_back(y); }); }) : par(X.size(), [&](size_t i, V64& o) { for (u64 b : B) inv(b, X[i], [&](u64 y) { o.push_back(y); }); }); };
    auto join = [&](V64 a, V64 b) { V64 c(a.size() + b.size()); __gnu_parallel::merge(a.begin(), a.end(), b.begin(), b.end(), c.begin()); c.erase(unique(c.begin(), c.end()), c.end()); return c; };
    V64 B2 = join(lift(B1, V), lift({t}, F1)); V64 B3 = join(join(lift(B2, V), lift(B1, F1)), lift({t}, F2));
    double t1 = now(); fprintf(stderr, "values %zu F1 %zu (sums %zu) F2 %zu B1 %zu B2 %zu B3 %zu, %.1f s\n", n, F1.size(), S.size(), F2.size(), B1.size(), B2.size(), B3.size(), t1 - t0);
    vector<u64> hit, hitA, hitB, hit5; u64 tests = 0; double t15 = now(); const bool full = argc <= 4 || atoi(argv[4]);
    {
        const int BB = 21, HB = 16; const u64 K = 0x9E3779B97F4A7C15ull; const size_t C = 1 << 14;
        auto walk = [&](const V64& G, vector<u64>& hit, auto body) {   // body(lo, hi, sums, prods) enumerates candidates in [lo, hi]; those in G are hits
#pragma omp parallel reduction(+ : tests)
        { vector<u64> bits(1 << (BB - 6)), tab(1 << HB); vector<u64> my; const size_t nc = (G.size() + C - 1) / C;
#pragma omp for schedule(dynamic, 8)
          for (size_t c = 0; c < nc; c++) {
            size_t a = c * C, e = min(G.size(), a + C); u64 lo = G[a], hi = G[e - 1]; fill(bits.begin(), bits.end(), 0); fill(tab.begin(), tab.end(), 0);
            for (size_t i = a; i < e; i++) { u64 h = G[i] * K; bits[h >> (64 - BB + 6)] |= 1ull << ((h >> (64 - BB)) & 63); size_t s = h >> (64 - HB); while (tab[s]) s = (s + 1) & ((1 << HB) - 1); tab[s] = G[i]; }
            auto test = [&](u64 y) { u64 h = y * K; if (bits[h >> (64 - BB + 6)] >> ((h >> (64 - BB)) & 63) & 1) { size_t s = h >> (64 - HB); while (tab[s]) { if (tab[s] == y) { my.push_back(y); break; } s = (s + 1) & ((1 << HB) - 1); } } };
            auto rng = [&](const V64& X, u64 l, u64 h) { auto b = lower_bound(X.begin(), X.end(), l); auto f = b; size_t st = 1; while (f + 0 < X.end() && *f <= h) { if ((size_t)(X.end() - f) <= st) { f = X.end(); break; } f += st; st *= 2; } auto g = upper_bound(b, f, h); return make_pair(&*X.begin() + (b - X.begin()), &*X.begin() + (g - X.begin())); };
            auto sums = [&](const V64& X, u64 v) {   // x+v, x-v, v-x in [lo, hi]
                if (hi > v) { auto r = rng(X, lo > v ? lo - v : 1, hi - v); for (auto p = r.first; p < r.second; p++) test(*p + v); tests += r.second - r.first; }
                { auto r = rng(X, lo + v, hi + v); for (auto p = r.first; p < r.second; p++) test(*p - v); tests += r.second - r.first; }
                if (v > lo) { auto r = rng(X, v > hi ? v - hi : 1, v - lo); for (auto p = r.first; p < r.second; p++) test(v - *p); tests += r.second - r.first; } };
            auto prods = [&](const V64& X, u64 v) { auto r = rng(X, (lo + v - 1) / v, hi / v); for (auto p = r.first; p < r.second; p++) test(*p * v); tests += r.second - r.first; };
            body(lo, hi, rng, test, sums, prods, tests);
          }
#pragma omp critical
          hit.insert(hit.end(), my.begin(), my.end()); } };
        auto f3 = [&](u64 lo, u64 hi, auto& rng, auto& test, auto& sums, auto& prods, u64& tests) {
            for (u64 v : V) { sums(F2, v); if (v > 1) prods(F2, v); if (v > 1 && v <= 4096 && lo <= L / v) { auto r = rng(F2, lo * v, hi > L / v ? L : hi * v); for (auto p = r.first; p < r.second; p++) if (*p % v == 0) test(*p / v); tests += r.second - r.first; } }
            for (u64 x : P) sums(P, x);                    // P+-P, S*S, S*P: the pairs of one-step values that are not already F2 o V
            for (u64 x : S) { if (x > hi / x + 1) break; prods(S, x); } };   // smaller factor first
        if (D == 5) { walk(B2, hit, f3); t15 = now(); set_intersection(F2.begin(), F2.end(), B3.begin(), B3.end(), back_inserter(hit5)); }
        else { walk(B3, hit, f3); t15 = now(); }
        if (full && D == 6) {
            walk(F2, hitA, [&](u64 lo, u64 hi, auto& rng, auto& test, auto& sums, auto& prods, u64& tests) { for (u64 x : P) sums(B2, x); for (u64 x : F1) { if (x > hi) break; if (x > 1) prods(B2, x); } });
            walk(F2, hitB, [&](u64 lo, u64 hi, auto& rng, auto& test, auto& sums, auto& prods, u64& tests) { for (u64 b : B1) { sums(F2, b); if (b > 1) prods(F2, b); } });
            // y = b / x: exact division tested by multiplying with the inverse of the odd part of x
            auto divs = [&](const V64& X, const V64& B, vector<u64>& out) {
#pragma omp parallel
              { vector<u64> my, iv(1 << 14), od(1 << 14), mx(1 << 14), z(1 << 14);
#pragma omp for schedule(dynamic, 1)
                for (size_t c = 0; c < (X.size() >> 14) + 1; c++) { size_t a = c << 14, m = min(X.size(), a + (1 << 14)); if (a >= m) continue; m -= a; const u64* q = &X[a];
                    for (size_t i = 0; i < m; i++) { z[i] = __builtin_ctzll(q[i]); od[i] = q[i] >> z[i]; u64 v = od[i]; for (int r = 0; r < 5; r++) v *= 2 - od[i] * v; iv[i] = v; mx[i] = ~0ull / q[i]; }
                    for (u64 b : B) { if (q[0] > b) continue; u64 any = 0;
                        for (size_t i = 0; i < m; i++) { u64 w = b * iv[i]; w = w >> z[i] | w << ((64 - z[i]) & 63); any += w <= mx[i]; }
                        if (any) for (size_t i = 0; i < m; i++) if (q[i] > 1 && b % q[i] == 0 && binary_search(F2.begin(), F2.end(), b / q[i])) my.push_back(b / q[i]); } }
#pragma omp critical
                out.insert(out.end(), my.begin(), my.end()); } };
            divs(F1, B2, hitA); divs(F2, B1, hitB);
        }
    }
    hit.insert(hit.end(), hit5.begin(), hit5.end()); uniq(hit); uniq(hitA); uniq(hitB); double t2 = now(); size_t k = 0, n3 = hit.size(), nA = hitA.size(); hit.insert(hit.end(), hitA.begin(), hitA.end()); hit.insert(hit.end(), hitB.begin(), hitB.end());
    vector<size_t> pick; for (size_t i = 0; i < hit.size(); i++) if (i < mh || (i >= n3 && i < n3 + mh) || (i >= n3 + nA && i < n3 + nA + mh)) pick.push_back(i);
    vector<V64> R(hit.size());
#pragma omp parallel
    { unique_ptr<Reach> A;
#pragma omp for schedule(dynamic, 1)
      for (size_t g = 0; g < pick.size(); g++) { size_t i = pick[g]; if (!A) A.reset(new Reach(V)); u64 y = hit[i]; V64 o, q; auto with = [&](u64 z, int st) { V64 W = V; W.push_back(z); Reach Z(W); q.clear(); return st == 3 ? Z.r3(t, q) : st == 2 ? Z.r2(t, q) : Z.r1(t); };
        if (i < n3) { if (!A->r3(y, o) || !with(y, 3)) continue; o.push_back(y); o.insert(o.end(), q.begin(), q.end()); R[i] = o; continue; }
        if (!A->r2(y, o)) continue; o.push_back(y); const bool a = i < n3 + nA; const V64 &X = a ? F1 : F2, &B = a ? B2 : B1; bool done = false;
        for (u64 x : X) { if (done) break; fwd(y, x, [&](u64 b) { if (done || !binary_search(B.begin(), B.end(), b)) return; V64 e; if (!a && !A->r2(x, e)) return; if (!with(b, a ? 2 : 1)) return; done = true; o.insert(o.end(), e.begin(), e.end()); o.push_back(x); o.push_back(b); o.insert(o.end(), q.begin(), q.end()); }); }
        if (done) R[i] = o; } }
    for (size_t i = 0; i < R.size(); i++) if (!R[i].empty()) { k++; printf("HIT %llu :", hit[i]); for (u64 x : R[i]) printf(" %llu", x); printf("\n"); }
    printf("DONE hits %zu + %zu + %zu traced %zu tests %.2e build %.1f search %.1f + %.1f trace %.1f s\n", n3, nA, hit.size() - n3 - nA, k, (double)tests, t1 - t0, t15 - t1, t2 - t15, now() - t2);
}

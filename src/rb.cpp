// rb: rebuild a value X whose private cone has f helpers from the rest of the program with <= f-1 new helpers (E31).
// Same job and output format as src/conefast.cpp (J and JL jobs, H / N lines), different search: recursive top-down instead of fixed shapes.
//   cost(t) = number of new values needed to make t (t itself included); V = kept values (cost 0), C1 = V op V (1), C2 = C1 op V (2): tables.
//   t = P * Q    every divisor pair of t (Pollard rho), cost(P) + cost(Q) + 1        -> products of two composite values, which the fixed
//                                                                                     shapes of cone4/5 and conefast never build
//   t = P op o   o a kept (or JL leaf) value, P = t - o, t + o, o - t, t * o, o / t  -> a "peel", at most PEEL of them in the whole rebuild
// Why: on the bank's own programs cone5 rediscovers only 34 % of the existing 4-helper constructions and conefast 62 % of the 5-helper ones
// (E31); most misses are leaves around a product of two composite values, e.g. X = o + (o + o) * (o + o * o).
// Every complete derivation is replayed exactly (operands available, results in range, not forbidden) and its distinct new values counted.
//   t = A op B   A, B table values (C1 / C2), found by scanning C1 (and C2 when 4+ are left), only near the top (MEETPL peels above at most)
// usage: rb JOBS OUT [PEEL=2] [K=50] [MAXDIV=4000] [MEETPL=1]          build: g++ -O3 -march=native -std=c++20 -w src/rb.cpp -o bin/rb
#include <bits/stdc++.h>
using namespace std; typedef unsigned long long u64; typedef unsigned __int128 u128;
static u64 L, X; static vector<u64> V, VL, F, C1, C2;
static const int BB = 28, HB = 29; static int SH; static vector<unsigned> bm, hb; static const u64 HC = 0x9E3779B97F4A7C15ULL;
static inline bool in(const vector<u64>& s, u64 v) { return binary_search(s.begin(), s.end(), v); }
static inline bool inC2(u64 v) { u64 b = v >> SH; if (!(bm[b >> 5] >> (b & 31) & 1)) return false; b = v * HC >> (64 - HB); if (!(hb[b >> 5] >> (b & 31) & 1)) return false; return in(C2, v); }
struct Step { u64 v; char op; u64 a, b; };
template <class Fn> static inline void fwd(u64 a, u64 b, Fn f) { if (a + b <= L) f(a + b); if (a > b) f(a - b); if (b > a) f(b - a); if (a > 1 && b > 1) { if ((u128)a * b <= L) f(a * b); if (a > b && a % b == 0) f(a / b); if (b > a && b % a == 0) f(b / a); } }
// all (c, step) with t = c op a or t = a op c, for a fixed a
template <class Fn> static inline void inv(u64 t, u64 a, Fn f) { if (t > a) f(t - a, Step{t, '+', a, t - a}); if (a > t) f(a - t, Step{t, '-', a, a - t}); if (t + a <= L) f(t + a, Step{t, '-', t + a, a});
    if (a > 1) { if (t % a == 0 && t / a > 1) f(t / a, Step{t, '*', a, t / a}); if (t > 1 && a % t == 0 && a / t > 1) f(a / t, Step{t, '/', a, a / t}); if ((u128)t * a <= L) f(t * a, Step{t, '/', t * a, a}); } }
static inline bool leaf(u64 v) { return in(VL, v); }
// a derivation of a C1 / C2 value from the kept values (first one found)
static bool derive(u64 v, int b, vector<Step>& out) {
    if (leaf(v)) return true; if (b < 1) return false; bool hit = false;
    for (u64 o : V) { inv(v, o, [&](u64 c, Step s) { if (!hit && leaf(c)) { out.push_back(s); hit = true; } }); if (hit) return true; }
    if (b < 2) return false;
    for (u64 o : V) { inv(v, o, [&](u64 c, Step s) { if (!hit && in(C1, c)) { size_t n = out.size(); if (derive(c, 1, out)) { out.push_back(s); hit = true; } else out.resize(n); } }); if (hit) return true; }
    return false;
}
// ---- factorization (deterministic Miller-Rabin + Pollard-Brent) ----
static inline u64 mulm(u64 a, u64 b, u64 m) { return (u128)a * b % m; }
static u64 powm(u64 a, u64 e, u64 m) { u64 r = 1; a %= m; while (e) { if (e & 1) r = mulm(r, a, m); a = mulm(a, a, m); e >>= 1; } return r; }
static bool prime(u64 n) { if (n < 2) return false; for (u64 p : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { if (n % p == 0) return n == p; }
    u64 d = n - 1; int s = 0; while (!(d & 1)) d >>= 1, s++;
    for (u64 a : {2ULL, 325ULL, 9375ULL, 28178ULL, 450775ULL, 9780504ULL, 1795265022ULL}) { if (a % n == 0) continue; u64 x = powm(a, d, n); if (x == 1 || x == n - 1) continue; bool c = true; for (int r = 1; r < s && c; r++) { x = mulm(x, x, n); if (x == n - 1) c = false; } if (c) return false; }
    return true; }
static mt19937_64 rg(7);
static u64 rho(u64 n) { if (n % 2 == 0) return 2; for (;;) { u64 c = rg() % (n - 1) + 1, y = rg() % n, m = 128, g = 1, r = 1, q = 1, x = 0, ys = 0; auto f = [&](u64 v) { return (mulm(v, v, n) + c) % n; };
        do { x = y; for (u64 i = 0; i < r; i++) y = f(y); u64 k = 0; do { ys = y; for (u64 i = 0; i < min(m, r - k); i++) { y = f(y); q = mulm(q, x > y ? x - y : y - x, n); } g = __gcd(q, n); k += m; } while (k < r && g == 1); r <<= 1; } while (g == 1);
        if (g == n) { do { ys = f(ys); g = __gcd(x > ys ? x - ys : ys - x, n); } while (g == 1); } if (g != n) return g; } }
static void factor(u64 n, vector<u64>& out) { if (n == 1) return; for (u64 p : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47}) while (n % p == 0) out.push_back(p), n /= p; if (n == 1) return;
    if (prime(n)) { out.push_back(n); return; } u64 d = rho(n); factor(d, out); factor(n / d, out); }
static int MAXDIV = 4000; static unordered_map<u64, vector<u64>> divc;
static const vector<u64>& divisors(u64 n) {     // divisors 2 <= d <= sqrt(n), at most MAXDIV
    auto it = divc.find(n); if (it != divc.end()) return it->second; vector<u64> pf; factor(n, pf); sort(pf.begin(), pf.end());
    vector<u64> ds = {1}; for (size_t i = 0; i < pf.size();) { size_t j = i; while (j < pf.size() && pf[j] == pf[i]) j++; size_t m = ds.size(); u64 pk = 1; for (size_t e = i; e < j; e++) { pk *= pf[i]; for (size_t q = 0; q < m; q++) { if ((u128)ds[q] * pk <= n) ds.push_back(ds[q] * pk); } } i = j; if (ds.size() > 200000) break; }
    vector<u64> r; for (u64 d : ds) if (d >= 2 && (u128)d * d <= n) r.push_back(d); sort(r.begin(), r.end()); if ((int)r.size() > MAXDIV) r.resize(MAXDIV);
    if (divc.size() > 300000) divc.clear(); return divc[n] = r; }
// ---- search ----
static int PEEL = 2, K = 50; static vector<Step> st; static u64 nodes;
struct KH { size_t operator()(const u128& k) const { u64 a = (u64)k, b = (u64)(k >> 64); return a * 0x9E3779B97F4A7C15ULL ^ (b + 0x7F4A7C15ULL) * 0xBF58476D1CE4E5B9ULL; } };
static unordered_set<u128, KH> fail;               // (t, budget, peels left) with no derivation at all
typedef function<bool(int, int)> Cont;             // called with the cost and the number of peels used; returns true to stop everything
static bool gen(u64 t, int b, int pl, const Cont& k);
static inline int tcost(u64 v) { return leaf(v) ? 0 : in(C1, v) ? 1 : inC2(v) ? 2 : 3; }   // table cost, 3 = more than the tables give
static int MEETPL = 1;                             // sums of two table values only where at most this many peels were used above
static u64 nMeet;
// t = A op B with A, B table values (C1 / C2, cost 1-2 each): scan the smaller table, look the partner up
template <class Fn> static bool meet(u64 t, int b, bool full, Fn emit) {
    auto try1 = [&](u64 A, int ca) -> bool {             // all B with t = A op B or B op A, additive and division (products are divisor splits)
        bool stop = false; u64 cand[3]; char ops[3]; int n = 0;
        if (t > A) cand[n] = t - A, ops[n++] = 'a'; if (A > t) cand[n] = A - t, ops[n++] = 's'; if (t + A <= L) cand[n] = t + A, ops[n++] = 'r';
        for (int i = 0; i < n && !stop; i++) { u64 B = cand[i]; if (B == A && ops[i] != 'a') continue; int cb = leaf(B) ? 0 : in(C1, B) ? 1 : (b - 1 - ca >= 2 && inC2(B)) ? 2 : 9;
            if (cb < 1 || ca + cb > b - 1) continue;      // cb == 0 is a peel, done elsewhere
            Step s = ops[i] == 'a' ? Step{t, '+', A, B} : ops[i] == 's' ? Step{t, '-', A, B} : Step{t, '-', B, A}; if (emit(A, ca, B, cb, s)) stop = true; }
        return stop; };
    nMeet++;
    for (u64 A : C1) if (try1(A, 1)) return true;        // (1, 1) and (1, 2)
    if (full && b - 1 >= 4) for (u64 A : C2) if (try1(A, 2)) return true;   // (2, 2): one full scan of C2, only where no peel was used above
    return false;
}
static bool gen(u64 t, int b, int pl, const Cont& k) {
    if (t < 1 || t > L) return false;
    if (leaf(t)) return k(0, 0);
    if (b < 1 || in(F, t)) return false;
    u128 key = (u128)t << 8 | (u128)(b << 4 | pl); if (fail.count(key)) return false; nodes++;
    bool called = false; auto kk = [&](int c, int q) { called = true; return k(c, q); };
    size_t n0 = st.size();
    if (t != X && in(C1, t)) { if (derive(t, 1, st)) { bool r = kk(1, 0); st.resize(n0); if (r) return true; } st.resize(n0); }
    else if (b >= 2 && t != X && inC2(t)) { if (derive(t, 2, st)) { bool r = kk(2, 0); st.resize(n0); if (r) return true; } st.resize(n0); }
    if (b >= 3) {                                  // (b <= 2: products and peels of cheap values are in the tables already)
        // products t = a * c: one factor from the tables, the other searched (both searched only when 6+ new values are allowed)
        const vector<u64> ds = divisors(t);       // a copy: the cache may be cleared further down the recursion
        for (u64 p : ds) { u64 q = t / p;
            for (int sw = 0; sw < 2; sw++) { u64 a = sw ? q : p, c = sw ? p : q; if (sw && a == c) break;
                int ta = tcost(a);
                if (ta <= 2 && ta <= b - 1) { size_t n1 = st.size(); if (!derive(a, ta, st)) { st.resize(n1); continue; }
                    bool r = gen(c, b - 1 - ta, pl, [&](int cc, int qc) { st.push_back({t, '*', a, c}); bool r2 = kk(ta + cc + 1, qc); st.pop_back(); return r2; });
                    st.resize(n1); if (r) return true; }
                else if (ta > 2 && b - 1 >= 6 && sw == 0 && tcost(c) > 2) {
                    if (gen(a, b - 1, pl, [&](int ca, int qa) { return gen(c, b - 1 - ca, pl - qa, [&](int cc, int qc) { st.push_back({t, '*', a, c}); bool r = kk(ca + cc + 1, qa + qc); st.pop_back(); return r; }); })) return true; } } }
        // sums and differences of two table values (the most common construction in the bank's programs)
        if (PEEL - pl <= MEETPL) {
            bool r = meet(t, b, pl == PEEL, [&](u64 A, int ca, u64 B, int cb, Step s) { size_t n1 = st.size(); bool ok = derive(A, ca, st) && derive(B, cb, st);
                bool r2 = false; if (ok) { st.push_back(s); r2 = kk(ca + cb + 1, 0); } st.resize(n1); return r2; });
            if (r) return true; }
        // peels: t = P op o with a kept value o
        if (pl > 0) for (u64 o : VL) {
            bool stop = false;
            inv(t, o, [&](u64 c, Step s) { if (stop || c == t) return; if (gen(c, b - 1, pl - 1, [&](int cc, int qc) { st.push_back(s); bool r = kk(cc + 1, qc + 1); st.pop_back(); return r; })) stop = true; });
            if (stop) return true; }
    }
    if (!called) { if (fail.size() > 4000000) fail.clear(); fail.insert(key); }
    return false;
}
int main(int argc, char** argv) {
    ifstream f_(argv[1]); FILE* fo = fopen(argv[2], "a"); if (argc > 3) PEEL = atoi(argv[3]); if (argc > 4) K = atoi(argv[4]); if (argc > 5) MAXDIV = atoi(argv[5]); if (argc > 6) MEETPL = atoi(argv[6]);
    bm.resize(1u << (BB - 5)); hb.resize(1u << (HB - 5)); string tag;
    while (f_ >> tag) {
        string id; int f; size_t nv, nf, nl = 0; f_ >> id >> X >> f >> L >> nv >> nf; if (tag == "JL") f_ >> nl;
        V.resize(nv); F.resize(nf); vector<u64> OL(nl); for (auto& v : V) f_ >> v; for (auto& v : F) f_ >> v; for (auto& v : OL) f_ >> v; sort(V.begin(), V.end()); sort(F.begin(), F.end());
        auto t0 = chrono::steady_clock::now(); auto el = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
        VL = V; for (u64 o : OL) if (o != X && !in(F, o)) VL.push_back(o); sort(VL.begin(), VL.end()); VL.erase(unique(VL.begin(), VL.end()), VL.end());
        C1.clear(); for (size_t i = 0; i < nv; i++) for (size_t j = i; j < nv; j++) fwd(V[i], V[j], [&](u64 w) { C1.push_back(w); }); sort(C1.begin(), C1.end()); C1.erase(unique(C1.begin(), C1.end()), C1.end());
        { vector<u64> D; for (u64 c : C1) if (c != X && !in(F, c) && !in(V, c)) D.push_back(c); C1.swap(D); }
        C2.clear(); C2.reserve(C1.size() * nv * 3 + 16); for (u64 o : V) for (u64 c : C1) fwd(c, o, [&](u64 w) { C2.push_back(w); });
        sort(C2.begin(), C2.end()); C2.erase(unique(C2.begin(), C2.end()), C2.end()); double tg = el();
        SH = max(0, 64 - __builtin_clzll(L) - BB); fill(bm.begin(), bm.end(), 0); fill(hb.begin(), hb.end(), 0); for (u64 v : C2) { u64 b = v >> SH; bm[b >> 5] |= 1u << (b & 31); b = v * HC >> (64 - HB); hb[b >> 5] |= 1u << (b & 31); }
        fail.clear(); st.clear(); nodes = 0; nMeet = 0; int found = 0, bh = 99; set<vector<u64>> seen;
        // exact replay of the derivation in st; count distinct new values (X excluded)
        auto rec = [&]() {
            set<u64> have(VL.begin(), VL.end()), nw; vector<Step> o;
            for (auto& z : st) { if (have.count(z.v)) continue; u64 r = z.op == '+' ? z.a + z.b : z.op == '-' ? z.a - z.b : z.op == '*' ? z.a * z.b : (z.b && z.a % z.b == 0 ? z.a / z.b : 0);
                if (!have.count(z.a) || !have.count(z.b) || r != z.v || z.v < 1 || z.v > L || (z.v != X && in(F, z.v)) || (z.v == X && &z != &st.back())) return false;
                have.insert(z.v); if (z.v != X) nw.insert(z.v); o.push_back(z); }
            if (o.empty() || o.back().v != X || (int)nw.size() > f - 1 || !seen.insert(vector<u64>(nw.begin(), nw.end())).second) return false;
            found++; bh = min(bh, (int)nw.size()); fprintf(fo, "H %s %llu %d %d\n", id.c_str(), X, f, (int)nw.size()); for (auto& z : o) fprintf(fo, "%llu %c %llu %llu\n", z.v, z.op, z.a, z.b);
            return found >= K; };
        gen(X, f, PEEL, [&](int c, int q) { return rec(); });
        if (!found) fprintf(fo, "N %s %llu %d\n", id.c_str(), X, f); fflush(fo);
        fprintf(stderr, "%s X %llu f %d | kept %zu leaves %zu C1 %zu C2 %zu | best h %d | %.1f s (tables %.1f s, %llu nodes, %llu meets, %d hits)\n", id.c_str(), X, f, nv, VL.size(), C1.size(), C2.size(), bh, el(), tg, nodes, nMeet, found);
    }
}

// Cone rebuild: a value X whose private cone (helpers used only for X) has f values is rebuilt from the rest of the program with h <= f - 1 new
// helpers, so the program gets f - h instructions shorter. Exact search over these shapes (o = kept value, Ck = value needing k new helpers):
//   h <= 4:  X = a op b with cost(a) + cost(b) = h, a, b in C0..C2   (C1 = o op o, C2 = C1 op o, chains)
//   h = 5 :  X = a op (c op o) with a, c in C2 (two chains, one of them one step longer), ops + - on the outer two, * on the inner one too
//   h <= 5:  X = y op o with op in * /, y = a op b as above (multiplicative tail)
// Jobs from experiments/cone_search.py. usage: cone JOBS OUT [H5=1] [SLACK=0]
// job:  J id X f limit n_kept n_forbidden \n kept values \n forbidden values (cone, X's descendants)
// out:  H id X f h  then h lines "v op a b" (v = a op b), or N id X f
// cone6 = cone5 with the same results and faster tables (radix sort, linear merges instead of binary searches) and a small bit filter in front of V and C1.
// Three kinds of block, by the largest number h of new helpers its jobs may use: "b" h <= 2 (no C2), "m" h <= 3 (C2 as a bit filter + exact check, never sorted), "B" any h.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef __int128 i128;
static u64 L, X; static vector<u64> V, F, C1, C2;
static inline bool in(const vector<u64>& s, u64 v) { return binary_search(s.begin(), s.end(), v); }
static inline bool okv(u64 v) { return v >= 1 && v <= L && v != X && !in(F, v); }
static vector<u64> FB;                                       // bit filter over C2 (2^29 bits): most misses cost one memory access
static inline u64 hb(u64 v) { return (v * 0x9E3779B97F4A7C15ull) >> 35; }
static vector<u64> F1(1 << 14); static inline bool f1(u64 v) { u64 h = (v * 0x9E3779B97F4A7C15ull) >> 44; return F1[h >> 6] >> (h & 63) & 1; }   // V and C1
static inline bool f2(u64 v) { u64 h = hb(v); return FB[h >> 6] >> (h & 63) & 1; }
static bool noC2 = false, bitC2 = false;                                    // "b" block (cone5): no C2 table, C2 membership by inverse lookup (jobs with f <= 3)
template <class Fn> static inline void inv(u64 t, u64 a, Fn f);
static vector<u64> VB;                                       // values of the block ("m": C2 = one step from C1 and a BLOCK value, as in the sorted table)
static bool inC2(u64 v);
static inline bool okv(u64 v);
static inline int cost(u64 v) { if (f1(v)) { if (in(V, v)) return 0; if (in(C1, v)) return 1; }
    if (noC2) { if (!okv(v)) return 9; bool h = false; for (u64 o : V) { inv(v, o, [&](u64 c, char, u64, u64) { if (!h && in(C1, c) && okv(c)) h = true; }); if (h) return 2; } return 9; }
    if (f2(v) && inC2(v)) return 2; return 9; }
static inline int cost1(u64 v) { if (f1(v)) { if (in(V, v)) return 0; if (in(C1, v)) return 1; } return noC2 ? 9 : cost(v); }
struct Step { u64 v; char op; u64 a, b; };
// all (op, b) with t = a op b or t = b op a; returns t's recipe operands in order
template <class Fn> static inline void inv(u64 t, u64 a, Fn f) {
    if (t > a) f(t - a, '+', a, t - a);                       // t = a + b
    if (a > t) f(a - t, '-', a, a - t);                       // t = a - b
    if ((i128)t + a <= L) f(t + a, '-', t + a, a);            // t = b - a
    if (a > 1 && t % a == 0 && t / a > 1) f(t / a, '*', a, t / a);   // t = a * b
    if (t > 1 && a % t == 0 && a / t > 1) f(a / t, '/', a, a / t);   // t = a / b
    if (a > 1 && (i128)t * a <= L) f(t * a, '/', t * a, a);   // t = b / a
}
template <class Fn> static void fwd(u64 a, u64 b, Fn f) {     // all a op b
    f(a + b, '+', a, b); if (a > b) f(a - b, '-', a, b); if (b > a) f(b - a, '-', b, a);
    if (a > 1 && b > 1 && (i128)a * b <= L) f(a * b, '*', a, b);
    if (b > 1 && a % b == 0) f(a / b, '/', a, b); if (a > 1 && b % a == 0) f(b / a, '/', b, a);
}
static bool inC2(u64 v) { if (!bitC2) return in(C2, v); if (!okv(v) || in(VB, v) || in(C1, v)) return false; bool h = false; for (u64 o : VB) { inv(v, o, [&](u64 c, char, u64, u64) { if (!h && f1(c) && in(C1, c)) h = true; }); if (h) return true; } return false; }
// derivation of v with cost <= 2 (v in V, C1 or C2); appends the new steps
static bool derive(u64 v, vector<Step>& out, int depth = 2) {
    if (in(V, v)) return true;
    for (u64 a : V) { bool hit = false; inv(v, a, [&](u64 b, char op, u64 x, u64 y) { if (!hit && in(V, b)) { out.push_back({v, op, x, y}); hit = true; } }); if (hit) return true; }
    if (depth < 2) return false;
    for (u64 o : V) { bool hit = false; inv(v, o, [&](u64 c, char op, u64 a, u64 b) { if (!hit && in(C1, c)) { vector<Step> s; if (okv(c) && derive(c, s, 1)) { out.insert(out.end(), s.begin(), s.end()); out.push_back({v, op, a, b}); hit = true; } } }); if (hit) return true; }
    return false;
}
static bool emitPair(u64 t, char op, u64 a, u64 b, vector<Step>& out) { vector<Step> s; if (!derive(a, s) || !derive(b, s)) return false; out = s; out.push_back({t, op, a, b}); return true; }
// pairs p, q in C2 with p + q = t (sum) or p - q = t (diff); first hit
static bool sum2(const vector<u64>& A, const vector<u64>& B, u64 t, u64& p, u64& q) {
    if (A.empty() || B.empty()) return false; size_t i = 0; long j = (long)B.size() - 1;
    while (i < A.size() && j >= 0) { u64 s = A[i] + B[j]; if (s == t) { p = A[i]; q = B[j]; return true; } if (s < t) i++; else j--; }
    return false;
}
static bool diff2(const vector<u64>& A, const vector<u64>& B, u64 t, u64& p, u64& q) {   // A[i] - B[j] = t
    size_t i = 0, j = 0;
    while (i < A.size() && j < B.size()) { if (A[i] < B[j] + t) i++; else if (A[i] > B[j] + t) j++; else { p = A[i]; q = B[j]; return true; } }
    return false;
}
// E27b (cone5): 3-helper shapes beyond C1 op C2: v in C3 = C2 op o (chain of three) and v in D = C1 op C1 (needs the C2 table)
static bool derive3(u64 v, vector<Step>& out) {
    if (!okv(v)) return false;
    for (u64 o : V) { bool hit = false; inv(v, o, [&](u64 c, char op, u64 a, u64 b) { if (!hit && okv(c) && f2(c) && inC2(c)) { vector<Step> s; if (derive(c, s)) { out.insert(out.end(), s.begin(), s.end()); out.push_back({v, op, a, b}); hit = true; } } }); if (hit) return true; }
    u64 p, q; auto two = [&](u64 a, u64 b, char op) { vector<Step> s; if (okv(a) && okv(b) && derive(a, s) && derive(b, s)) { out.insert(out.end(), s.begin(), s.end()); out.push_back({v, op, a, b}); return true; } return false; };
    if (sum2(C1, C1, v, p, q) && two(p, q, '+')) return true;
    if (diff2(C1, C1, v, p, q) && two(p, q, '-')) return true;
    for (u64 c : C1) { if (c > 1 && v % c == 0 && v / c > 1 && in(C1, v / c)) { if (two(c, v / c, '*')) return true; } if ((i128)v * c <= L && in(C1, v * c) && two(v * c, c, '/')) return true; }
    return false; }
static vector<u64> tmp;
static void radix(vector<u64>& a) { tmp.resize(a.size()); static vector<unsigned> c(6 << 11); fill(c.begin(), c.end(), 0); for (u64 v : a) for (int k = 0; k < 6; k++) c[(k << 11) + (v >> (11 * k) & 2047)]++;
    for (int k = 0; k < 6; k++) { unsigned *p = &c[k << 11], s = 0; if (*max_element(p, p + 2048) == a.size()) continue; for (int i = 0; i < 2048; i++) { unsigned t = p[i]; p[i] = s; s += t; } for (u64 v : a) tmp[p[v >> (11 * k) & 2047]++] = v; a.swap(tmp); } }
int main(int argc, char** argv) {
    ifstream in_(argv[1]); FILE* fo = fopen(argv[2], "a"); bool h5 = argc <= 3 || atoi(argv[3]); int slack = argc > 4 ? atoi(argv[4]) : 0; int K = argc > 5 ? atoi(argv[5]) : 1;   // K > 1: report up to K different derivations with h <= f - 1 + slack (h <= 3 shapes)   // slack 1: also report ties (self-test: the cone itself)
    string tag; vector<u64> BASE;
    auto build = [&]() {   // X and F are never in the lists; duplicates, V and C1 are dropped by merging sorted lists
        C1.clear(); for (size_t i = 0; i < V.size(); i++) for (size_t j = i; j < V.size(); j++) fwd(V[i], V[j], [&](u64 w, char, u64, u64) { if (w <= L) C1.push_back(w); });
        radix(C1); C1.erase(unique(C1.begin(), C1.end()), C1.end()); vector<u64> D; for (u64 w : C1) if (okv(w) && !in(V, w)) D.push_back(w); C1.swap(D);
        fill(F1.begin(), F1.end(), 0); for (auto* q : {&V, &C1}) for (u64 v : *q) { u64 h = (v * 0x9E3779B97F4A7C15ull) >> 44; F1[h >> 6] |= 1ull << (h & 63); }
        C2.clear(); if (noC2) return; VB = V;
        if (bitC2) { FB.assign((1ull << 29) / 64, 0); auto put = [&](u64 v) { u64 h = hb(v); FB[h >> 6] |= 1ull << (h & 63); };
            for (u64 o : V) { const u64 q = L / o; const double io = 1.0 / o; for (u64 c : C1) { put(c + o); put(c > o ? c - o : o - c); if (o > 1 && c > 1) { if (c <= q) put(c * o); if (c > o) { double r = c * io; if (fabs(r - nearbyint(r)) <= 1e-6 * r + 1e-9 && c % o == 0) put(c / o); } else if (o % c == 0) put(o / c); } else if (o > 1) put(o); } } return; }
        C2.reserve(C1.size() * V.size() * 5 / 2 + 64);
        for (u64 o : V) { const u64 q = L / o; const double io = 1.0 / o; for (u64 c : C1) { C2.push_back(c + o); C2.push_back(c > o ? c - o : o - c); if (o > 1 && c > 1) { if (c <= q) C2.push_back(c * o); if (c > o) { double r = c * io; if (fabs(r - nearbyint(r)) <= 1e-6 * r + 1e-9 && c % o == 0) C2.push_back(c / o); } else if (o % c == 0) C2.push_back(o / c); } else if (o > 1 && c == 1) C2.push_back(o); } }
        size_t m = 0; for (u64 v : C2) if (v && v <= L) C2[m++] = v; C2.resize(m); radix(C2); size_t iv = 0, i1 = 0, iF = 0; m = 0; u64 last = 0; vector<u64> G(F); G.push_back(X); sort(G.begin(), G.end());
        for (u64 v : C2) { if (v == last) continue; last = v; while (iv < V.size() && V[iv] < v) iv++; while (i1 < C1.size() && C1[i1] < v) i1++; while (iF < G.size() && G[iF] < v) iF++;
            if ((iv < V.size() && V[iv] == v) || (i1 < C1.size() && C1[i1] == v) || (iF < G.size() && G[iF] == v)) continue; C2[m++] = v; }
        C2.resize(m); FB.assign((1ull << 29) / 64, 0); for (u64 v : C2) { u64 h = hb(v); FB[h >> 6] |= 1ull << (h & 63); }
        if (getenv("CONE_SUM")) { u64 z = 0; for (u64 v : C1) z = z * 1000003 + v; for (u64 v : C2) z = z * 1000003 + v; fprintf(stderr, "SUM %zu %zu %llu\n", C1.size(), C2.size(), z); } };
    // shared-base mode: "B id limit n" + n values builds C1, C2 once; then "Q id X f limit nE nF" + excluded values (not usable) + forbidden new values
    // runs a job on base minus excluded with the shared tables (derivations are re-checked against the job's values, so nothing invalid is reported)
    while (in_ >> tag) {
        if (tag == "B" || tag == "b" || tag == "m") { noC2 = tag == "b"; bitC2 = tag == "m"; string bid; size_t n; in_ >> bid >> L >> n; BASE.resize(n); for (auto& v : BASE) in_ >> v; sort(BASE.begin(), BASE.end()); V = BASE; F.clear(); X = 0; build(); continue; }
        if (tag == "J") noC2 = bitC2 = false;
        string id; int f; size_t nv, nf; in_ >> id >> X >> f >> L >> nv >> nf; auto t0 = chrono::steady_clock::now();
        if (tag == "Q") { vector<u64> E(nv); for (auto& v : E) in_ >> v; F.resize(nf); for (auto& v : F) in_ >> v; sort(E.begin(), E.end()); sort(F.begin(), F.end());
            V.clear(); for (u64 v : BASE) if (!binary_search(E.begin(), E.end(), v)) V.push_back(v); }
        else { V.resize(nv); F.resize(nf); for (auto& v : V) in_ >> v; for (auto& v : F) in_ >> v; sort(V.begin(), V.end()); sort(F.begin(), F.end()); build(); }
        vector<Step> best; int bh = 99; const int lim = f - 1 + slack; vector<vector<Step>> alts; set<vector<u64>> altKey;
        auto rec = [&](int h, vector<Step>& s) {   // keep only arithmetic-checked, in-range, well-ordered derivations; h = distinct new helpers
            if (s.empty() || s.back().v != X) return; set<u64> have(V.begin(), V.end()); set<u64> nw; bool good = true;
            for (auto& z : s) { u64 r = z.op == '+' ? z.a + z.b : z.op == '-' ? z.a - z.b : z.op == '*' ? z.a * z.b : (z.b ? z.a / z.b : 0);
                good &= have.count(z.a) && have.count(z.b) && r == z.v && (z.op != '/' || z.a % z.b == 0) && (z.op != '-' || z.a > z.b) && (z.op != '*' || (i128)z.a * z.b <= L) && z.v >= 1 && z.v <= L && (z.v == X || okv(z.v));
                if (!have.count(z.v)) { have.insert(z.v); if (z.v != X) nw.insert(z.v); } }
            h = (int)nw.size(); if (good && K > 1 && h <= lim && (int)alts.size() < K) { vector<u64> kk(nw.begin(), nw.end()); if (altKey.insert(kk).second) alts.push_back(s); }
            if (good && h < bh) { bh = h; best = s; } };
        auto P2 = [&](int c) { return K > 1 ? c <= lim : c < bh; };
        auto opts = [&](u64 v) {   // all ways to make v with its own new helpers (2-step values: every inner value)
            vector<vector<Step>> o; if (in(V, v)) { o.push_back({}); return o; }
            if (in(C1, v)) { vector<Step> s; if (derive(v, s)) o.push_back(s); return o; }
            for (u64 w : V) inv(v, w, [&](u64 c, char op2, u64 x2, u64 y2) { if ((int)o.size() < 64 && in(C1, c) && okv(c)) { vector<Step> s; if (derive(c, s)) { s.push_back({v, op2, x2, y2}); o.push_back(s); } } });
            return o; };
        auto emitAll = [&](u64 t, char op, u64 x, u64 y) {
            if ((int)alts.size() >= K) return;
            auto ox = opts(x), oy = opts(y);
            for (auto& sx : ox) for (auto& sy : oy) { vector<Step> s = sx; s.insert(s.end(), sy.begin(), sy.end()); s.push_back({t, op, x, y}); rec((int)s.size() - 1, s); } };
        // h <= 4: X = a op b
        for (u64 a : V) inv(X, a, [&](u64 b, char op, u64 x, u64 y) { int c = cost(b); if (c <= 2 && P2(c)) { if (K > 1) emitAll(X, op, x, y); else { vector<Step> s; if (emitPair(X, op, x, y, s)) rec((int)s.size() - 1, s); } } });
        for (u64 a : C1) if (K > 1 ? lim >= 2 && (int)alts.size() < K : bh > 2) inv(X, a, [&](u64 b, char op, u64 x, u64 y) { int c = cost1(b); if (c >= 1 && c <= 2 && P2(1 + c)) { if (K > 1) emitAll(X, op, x, y); else { vector<Step> s; if (emitPair(X, op, x, y, s)) rec((int)s.size() - 1, s); } } });
        if (!noC2 && lim >= 3 && (K > 1 ? (int)alts.size() < K : bh > 3)) for (u64 a : V) inv(X, a, [&](u64 b, char op, u64 x, u64 y) {   // X = o op (C3 or D)
            if ((K > 1 ? (int)alts.size() >= K : bh <= 3) || cost(b) <= 2) return; vector<Step> s; if (derive3(b, s)) { s.push_back({X, op, x, y}); rec((int)s.size() - 1, s); } });
        if (!noC2 && bh > 4 && lim >= 4) { u64 p, q; vector<Step> s;
            if (sum2(C2, C2, X, p, q) && emitPair(X, '+', p, q, s)) rec((int)s.size() - 1, s);
            else if (diff2(C2, C2, X, p, q) && emitPair(X, '-', p, q, s)) rec((int)s.size() - 1, s);
            else for (u64 a : C2) { if (a > 1 && X % a == 0 && in(C2, X / a) && emitPair(X, '*', a, X / a, s)) { rec((int)s.size() - 1, s); break; } if ((i128)X * a <= L && in(C2, X * a) && emitPair(X, '/', X * a, a, s)) { rec((int)s.size() - 1, s); break; } } }
        double tq = chrono::duration<double>(chrono::steady_clock::now() - t0).count(); long sweeps = 0;
        // h = 5: X = a op (c op o), a, c in C2
        auto go5 = [&]() { return K > 1 ? (int)alts.size() < K : bh > 5; };
        if (!noC2 && !bitC2 && h5 && go5() && f - 1 + slack >= 5) {
            vector<u64> sc;   // K > 1 (list mode): every pair of each sum / difference, not only the first
            auto S2 = [&](const vector<u64>& A, const vector<u64>& B, u64 t, auto fn) { if (K <= 1) { u64 p, q; if (sum2(A, B, t, p, q)) fn(p, q); return; }
                if (A.empty() || B.empty()) return; size_t i = 0; long j = (long)B.size() - 1;
                while (i < A.size() && j >= 0 && go5()) { u64 z = A[i] + B[j]; if (z == t) { fn(A[i], B[j]); i++; j--; } else if (z < t) i++; else j--; } };
            auto D2 = [&](const vector<u64>& A, const vector<u64>& B, u64 t, auto fn) { if (K <= 1) { u64 p, q; if (diff2(A, B, t, p, q)) fn(p, q); return; }
                size_t i = 0, j = 0; while (i < A.size() && j < B.size() && go5()) { if (A[i] < B[j] + t) i++; else if (A[i] > B[j] + t) j++; else { fn(A[i], B[j]); i++; j++; } } };
            for (u64 o : V) { if (!go5()) break;
                // additive: a + c = t or a - c = t, t = X -+ o (see the table in PLAN.md, E20)
                u64 ts[3] = {X - min(X, o), X + o <= L ? X + o : 0, o > X ? o - X : 0};
                for (int k = 0; k < 3 && go5(); k++) { u64 t = ts[k]; if (!t) continue; sweeps++;
                    S2(C2, C2, t, [&](u64 p, u64 q) {   // p + q = X - o: X = p + (q + o); = X + o: X = p + (q - o) or (p - o) + q; = o - X: X = (o - q) - p
                        vector<Step> s; if (derive(p, s) && derive(q, s)) {
                            if (k == 0) { s.push_back({q + o, '+', q, o}); s.push_back({X, '+', p, q + o}); }
                            else if (k == 1) { if (q > o) { s.push_back({q - o, '-', q, o}); s.push_back({X, '+', p, q - o}); } else if (p > o) { s.push_back({p - o, '-', p, o}); s.push_back({X, '+', p - o, q}); } }
                            else if (o > q) { s.push_back({o - q, '-', o, q}); s.push_back({X, '-', o - q, p}); }
                            rec((int)s.size() - 1, s); } });
                    if (k < 2 && go5()) { sweeps++; D2(C2, C2, t, [&](u64 p, u64 q) {   // p - q = X - o: X = (p + o) - q; p - q = X + o: X = p - (q + o)
                        vector<Step> s; if (derive(p, s) && derive(q, s)) {
                            if (k == 0) { s.push_back({p + o, '+', p, o}); s.push_back({X, '-', p + o, q}); } else { s.push_back({q + o, '+', q, o}); s.push_back({X, '-', p, q + o}); }
                            rec((int)s.size() - 1, s); } }); }
                    if (k == 2 && go5()) { sweeps++; D2(C2, C2, t, [&](u64 p, u64 q) {   // E29: p - q = o - X: X = (q + o) - p (o > X; missing before)
                        vector<Step> s; if (q + o <= L && derive(p, s) && derive(q, s)) { s.push_back({q + o, '+', q, o}); s.push_back({X, '-', q + o, p}); rec((int)s.size() - 1, s); } }); } }
                // multiplicative inner step: X = a +- o * c, or o * c - a
                if (go5() && o > 1) { sc.clear(); for (u64 c : C2) { if ((i128)c * o > L) break; sc.push_back(c * o); } sweeps += 3;
                    auto fin = [&](u64 a, u64 cs, char outer, bool rev) { u64 c = cs / o; vector<Step> s; if (!derive(a, s) || !derive(c, s) || !okv(cs)) return; s.push_back({cs, '*', c, o});
                        if (outer == '+') s.push_back({X, '+', a, cs}); else if (!rev) s.push_back({X, '-', a, cs}); else s.push_back({X, '-', cs, a}); rec((int)s.size() - 1, s); };
                    if (K > 1) { S2(C2, sc, X, [&](u64 p, u64 q) { fin(p, q, '+', false); }); D2(C2, sc, X, [&](u64 p, u64 q) { fin(p, q, '-', false); }); D2(sc, C2, X, [&](u64 p, u64 q) { fin(q, p, '-', true); }); }
                    else { u64 p, q; if (sum2(C2, sc, X, p, q)) fin(p, q, '+', false); else if (diff2(C2, sc, X, p, q)) fin(p, q, '-', false); else if (diff2(sc, C2, X, p, q)) fin(q, p, '-', true); } } }
        }
        double tt = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        if (K > 1) { for (auto& al : alts) { int hh = 0; set<u64> nn; for (auto& z : al) if (z.v != X && !in(V, z.v)) nn.insert(z.v); fprintf(fo, "H %s %llu %d %zu\n", id.c_str(), X, f, nn.size()); for (auto& z : al) fprintf(fo, "%llu %c %llu %llu\n", z.v, z.op, z.a, z.b); } if (alts.empty()) fprintf(fo, "N %s %llu %d\n", id.c_str(), X, f); }
        else if (bh <= f - 1 + slack) { fprintf(fo, "H %s %llu %d %d\n", id.c_str(), X, f, bh); for (auto& s : best) fprintf(fo, "%llu %c %llu %llu\n", s.v, s.op, s.a, s.b); }
        else fprintf(fo, "N %s %llu %d\n", id.c_str(), X, f);
        fflush(fo); fprintf(stderr, "%s X %llu f %d | kept %zu C1 %zu C2 %zu | best h %d | %.1f s (h<=4 %.1f s, %ld sweeps)\n", id.c_str(), X, f, V.size(), C1.size(), C2.size(), bh, tt, tq, sweeps);
    }
}

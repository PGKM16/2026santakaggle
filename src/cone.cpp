// Cone rebuild: a value X whose private cone (helpers used only for X) has f values is rebuilt from the rest of the program with h <= f - 1 new
// helpers, so the program gets f - h instructions shorter. Exact search over these shapes (o = kept value, Ck = value needing k new helpers):
//   h <= 4:  X = a op b with cost(a) + cost(b) = h, a, b in C0..C2   (C1 = o op o, C2 = C1 op o, chains)
//   h = 5 :  X = a op (c op o) with a, c in C2 (two chains, one of them one step longer), ops + - on the outer two, * on the inner one too
//   h <= 5:  X = y op o with op in * /, y = a op b as above (multiplicative tail)
// Jobs from experiments/cone_search.py. usage: cone JOBS OUT [H5=1] [SLACK=0]
// job:  J id X f limit n_kept n_forbidden \n kept values \n forbidden values (cone, X's descendants)
// out:  H id X f h  then h lines "v op a b" (v = a op b), or N id X f
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef __int128 i128;
static u64 L, X; static vector<u64> V, F, C1, C2;
static inline bool in(const vector<u64>& s, u64 v) { return binary_search(s.begin(), s.end(), v); }
static inline bool okv(u64 v) { return v >= 1 && v <= L && v != X && !in(F, v); }
static inline int cost(u64 v) { if (in(V, v)) return 0; if (in(C1, v)) return 1; if (in(C2, v)) return 2; return 9; }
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
// derivation of v with cost <= 2 (v in V, C1 or C2); appends the new steps
static bool derive(u64 v, vector<Step>& out) {
    if (in(V, v)) return true;
    for (size_t i = 0; i < V.size(); i++) for (size_t j = i; j < V.size(); j++) { bool hit = false; fwd(V[i], V[j], [&](u64 w, char op, u64 a, u64 b) { if (!hit && w == v) { out.push_back({v, op, a, b}); hit = true; } }); if (hit) return true; }
    for (u64 o : V) { bool hit = false; inv(v, o, [&](u64 c, char op, u64 a, u64 b) { if (!hit && in(C1, c)) { vector<Step> s; if (derive(c, s)) { out.insert(out.end(), s.begin(), s.end()); out.push_back({v, op, a, b}); hit = true; } } }); if (hit) return true; }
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
int main(int argc, char** argv) {
    ifstream in_(argv[1]); FILE* fo = fopen(argv[2], "a"); bool h5 = argc <= 3 || atoi(argv[3]); int slack = argc > 4 ? atoi(argv[4]) : 0;   // slack 1: also report ties (self-test: the cone itself)
    string tag;
    while (in_ >> tag) {
        string id; int f; size_t nv, nf; in_ >> id >> X >> f >> L >> nv >> nf; V.resize(nv); F.resize(nf); for (auto& v : V) in_ >> v; for (auto& v : F) in_ >> v;
        sort(V.begin(), V.end()); sort(F.begin(), F.end()); auto t0 = chrono::steady_clock::now();
        C1.clear(); for (size_t i = 0; i < V.size(); i++) for (size_t j = i; j < V.size(); j++) fwd(V[i], V[j], [&](u64 w, char, u64, u64) { if (okv(w) && !in(V, w)) C1.push_back(w); });
        sort(C1.begin(), C1.end()); C1.erase(unique(C1.begin(), C1.end()), C1.end());
        C2.clear(); for (u64 c : C1) for (u64 o : V) fwd(c, o, [&](u64 w, char, u64, u64) { if (okv(w) && !in(V, w) && !in(C1, w)) C2.push_back(w); });
        sort(C2.begin(), C2.end()); C2.erase(unique(C2.begin(), C2.end()), C2.end());
        vector<Step> best; int bh = 99;
        auto rec = [&](int h, vector<Step>& s) {   // keep only arithmetic-checked, in-range, well-ordered derivations; h = distinct new helpers
            if (s.empty() || s.back().v != X) return; set<u64> have(V.begin(), V.end()); set<u64> nw; bool good = true;
            for (auto& z : s) { u64 r = z.op == '+' ? z.a + z.b : z.op == '-' ? z.a - z.b : z.op == '*' ? z.a * z.b : (z.b ? z.a / z.b : 0);
                good &= have.count(z.a) && have.count(z.b) && r == z.v && (z.op != '/' || z.a % z.b == 0) && (z.op != '-' || z.a > z.b) && (z.op != '*' || (i128)z.a * z.b <= L) && z.v >= 1 && z.v <= L && (z.v == X || okv(z.v));
                if (!have.count(z.v)) { have.insert(z.v); if (z.v != X) nw.insert(z.v); } }
            h = (int)nw.size(); if (good && h < bh) { bh = h; best = s; } };
        // h <= 4: X = a op b
        for (u64 a : V) inv(X, a, [&](u64 b, char op, u64 x, u64 y) { int c = cost(b); if (c <= 2 && c < bh) { vector<Step> s; if (emitPair(X, op, x, y, s)) rec((int)s.size() - 1, s); } });
        for (u64 a : C1) if (bh > 2) inv(X, a, [&](u64 b, char op, u64 x, u64 y) { int c = cost(b); if (c >= 1 && c <= 2 && 1 + c < bh) { vector<Step> s; if (emitPair(X, op, x, y, s)) rec((int)s.size() - 1, s); } });
        if (bh > 4) { u64 p, q; vector<Step> s;
            if (sum2(C2, C2, X, p, q) && emitPair(X, '+', p, q, s)) rec((int)s.size() - 1, s);
            else if (diff2(C2, C2, X, p, q) && emitPair(X, '-', p, q, s)) rec((int)s.size() - 1, s);
            else for (u64 a : C2) { if (a > 1 && X % a == 0 && in(C2, X / a) && emitPair(X, '*', a, X / a, s)) { rec((int)s.size() - 1, s); break; } if ((i128)X * a <= L && in(C2, X * a) && emitPair(X, '/', X * a, a, s)) { rec((int)s.size() - 1, s); break; } } }
        double tq = chrono::duration<double>(chrono::steady_clock::now() - t0).count(); long sweeps = 0;
        // h = 5: X = a op (c op o), a, c in C2
        if (h5 && bh > 5 && f - 1 + slack >= 5) {
            vector<u64> sc;
            for (u64 o : V) { if (bh <= 5) break; u64 p, q;
                // additive: a + c = t or a - c = t, t = X -+ o (see the table in PLAN.md, E20)
                u64 ts[3] = {X - min(X, o), X + o <= L ? X + o : 0, o > X ? o - X : 0};
                for (int k = 0; k < 3 && bh > 5; k++) { u64 t = ts[k]; if (!t) continue; sweeps++;
                    if (sum2(C2, C2, t, p, q)) {   // p + q = X - o: X = p + (q + o); = X + o: X = p + (q - o) or (p - o) + q; = o - X: X = (o - q) - p
                        vector<Step> s; if (derive(p, s) && derive(q, s)) {
                            if (k == 0) { s.push_back({q + o, '+', q, o}); s.push_back({X, '+', p, q + o}); }
                            else if (k == 1) { if (q > o) { s.push_back({q - o, '-', q, o}); s.push_back({X, '+', p, q - o}); } else if (p > o) { s.push_back({p - o, '-', p, o}); s.push_back({X, '+', p - o, q}); } }
                            else if (o > q) { s.push_back({o - q, '-', o, q}); s.push_back({X, '-', o - q, p}); }
                            rec((int)s.size() - 1, s); } }
                    if (k < 2 && bh > 5) { sweeps++; if (diff2(C2, C2, t, p, q)) {   // p - q = X - o: X = (p + o) - q; p - q = X + o: X = p - (q + o)
                        vector<Step> s; if (derive(p, s) && derive(q, s)) {
                            if (k == 0) { s.push_back({p + o, '+', p, o}); s.push_back({X, '-', p + o, q}); } else { s.push_back({q + o, '+', q, o}); s.push_back({X, '-', p, q + o}); }
                            rec((int)s.size() - 1, s); } } } }
                // multiplicative inner step: X = a +- o * c, or o * c - a
                if (bh > 5 && o > 1) { sc.clear(); for (u64 c : C2) { if ((i128)c * o > L) break; sc.push_back(c * o); } sweeps += 3;
                    auto fin = [&](u64 a, u64 cs, char outer, bool rev) { u64 c = cs / o; vector<Step> s; if (!derive(a, s) || !derive(c, s) || !okv(cs)) return; s.push_back({cs, '*', c, o});
                        if (outer == '+') s.push_back({X, '+', a, cs}); else if (!rev) s.push_back({X, '-', a, cs}); else s.push_back({X, '-', cs, a}); rec((int)s.size() - 1, s); };
                    if (sum2(C2, sc, X, p, q)) fin(p, q, '+', false); else if (diff2(C2, sc, X, p, q)) fin(p, q, '-', false); else if (diff2(sc, C2, X, p, q)) fin(q, p, '-', true); } }
        }
        double tt = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        if (bh <= f - 1 + slack) { fprintf(fo, "H %s %llu %d %d\n", id.c_str(), X, f, bh); for (auto& s : best) fprintf(fo, "%llu %c %llu %llu\n", s.v, s.op, s.a, s.b); }
        else fprintf(fo, "N %s %llu %d\n", id.c_str(), X, f);
        fflush(fo); fprintf(stderr, "%s X %llu f %d | kept %zu C1 %zu C2 %zu | best h %d | %.1f s (h<=4 %.1f s, %ld sweeps)\n", id.c_str(), X, f, V.size(), C1.size(), C2.size(), bh, tt, tq, sweeps);
    }
}

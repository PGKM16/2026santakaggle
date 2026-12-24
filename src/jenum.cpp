// jenum: enumerate cheap expression trees (<= 3 new values) for several targets over a fixed pool, for joint selection.
// stdin:  limit npool p1..pn ntargets t1..tm slack cap
// stdout: per target "O t c n" (c = min cost, 9 if none), then n lines "v op a b ; v op a b ..." (bottom-up), cost <= c + slack.
// Shapes: c1 t=a.b | c2 t=a.w, w=b.c | c3 t=a.w, w=b.u, u=c.d ; t=w1.w2, w1,w2 in L1. a,b,c,d in pool; L1 = pool.pool \ pool.
#include <bits/stdc++.h>
using namespace std; typedef unsigned long long u64; typedef __int128 i128;
u64 L;
struct R { char op; u64 a, b; };
static bool ap(char op, u64 a, u64 b, u64& r) {
    i128 v; if (op == '+') v = (i128)a + b; else if (op == '-') { if (a <= b) return false; v = a - b; }
    else if (op == '*') v = (i128)a * b; else { if (b == 0 || a % b) return false; v = a / b; }
    if (v < 1 || v > (i128)L) return false; r = (u64)v; return true; }
// all (op, x) with t = a op x or t = x op a, x unknown: yields x
template <class F> static void inv(u64 t, u64 a, F f) {
    if (t > a) f('+', t - a, true);          // t = a + x
    if (a > t) f('-', a - t, true);          // t = a - x
    if ((i128)t + a <= (i128)L) f('-', t + a, false); // t = x - a
    if (a > 1 && t % a == 0) f('*', t / a, true);     // t = a * x
    if (t > 0 && a % t == 0 && a / t > 1) f('/', a / t, true);   // t = a / x
    if ((i128)t * a <= (i128)L && a > 1) f('/', t * a, false);   // t = x / a
}
int main() {
    int n, m, slack, cap; cin >> L >> n; vector<u64> P(n); for (auto& x : P) cin >> x; cin >> m; vector<u64> T(m); for (auto& x : T) cin >> x; cin >> slack >> cap;
    unordered_set<u64> inP(P.begin(), P.end());
    unordered_map<u64, vector<R>> L1; L1.reserve(n * n * 3);
    const char ops[4] = {'+', '-', '*', '/'};
    for (u64 a : P) for (u64 b : P) for (char o : ops) { if ((o == '+' || o == '*') && a > b) continue; u64 r; if (ap(o, a, b, r) && !inP.count(r)) { auto& v = L1[r]; if (v.size() < 3) v.push_back({o, a, b}); } }
    auto mk = [](u64 t, char op, u64 a, u64 x, bool aFirst) { return aFirst ? R{op, a, x} : R{op, x, a}; };
    for (u64 t : T) {
        vector<vector<pair<u64, R>>> out[4];
        auto push = [&](int c, vector<pair<u64, R>> tr) { if ((int)out[c].size() < cap) out[c].push_back(tr); };
        // c1
        for (u64 a : P) inv(t, a, [&](char op, u64 x, bool af) { if (inP.count(x)) push(1, {{t, mk(t, op, a, x, af)}}); });
        int best = out[1].empty() ? 9 : 1;
        // c2: t = a . w, w in L1
        if (best + slack >= 2) for (u64 a : P) inv(t, a, [&](char op, u64 w, bool af) { auto it = L1.find(w); if (it != L1.end()) for (auto& r : it->second) push(2, {{w, r}, {t, mk(t, op, a, w, af)}}); });
        if (best == 9 && !out[2].empty()) best = 2;
        if (best + slack >= 3) {
            // t = a . w, w = b . u, u in L1
            for (u64 a : P) inv(t, a, [&](char op, u64 w, bool af) { if (inP.count(w) || L1.count(w) || w == t) return;
                for (u64 b : P) inv(w, b, [&](char op2, u64 u, bool bf) { auto it = L1.find(u); if (it != L1.end() && u != t) for (auto& r : it->second) { push(3, {{u, r}, {w, mk(w, op2, b, u, bf)}, {t, mk(t, op, a, w, af)}}); break; } }); });
            // t = w1 . w2, both in L1
            for (auto& [w1, rs] : L1) { if (w1 == t) continue; inv(t, w1, [&](char op, u64 w2, bool af) { auto it = L1.find(w2); if (it != L1.end() && w2 != w1 && w2 != t) push(3, {{w1, rs[0]}, {w2, it->second[0]}, {t, mk(t, op, w1, w2, af)}}); }); }
            if (best == 9 && !out[3].empty()) best = 3;
        }
        int tot = 0; for (int c = best; c <= min(3, best + slack); c++) tot += out[c].size(); if (best == 9) tot = 0;
        printf("O %llu %d %d\n", t, best, tot);
        if (best < 9) for (int c = best; c <= min(3, best + slack); c++) for (auto& tr : out[c]) { for (size_t i = 0; i < tr.size(); i++) printf("%s%llu %c %llu %llu", i ? " ; " : "", tr[i].first, tr[i].second.op, tr[i].second.a, tr[i].second.b); printf("\n"); }
    }
}

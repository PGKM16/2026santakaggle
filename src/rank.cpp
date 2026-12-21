// rank: can an exact multi-target distance score recognise the scaffold values the best programs chose?
//
// Input (stdin), one job per program step:
//   R limit npool p1..pn ntargets t1..tm chosen nsample seed
// pool = the register contents before the step, targets = targets not yet produced, chosen = the value the
// best program computes at this step (one op over the pool). Candidates = all one-op values over the pool.
//
// For a candidate v and an open target t:
//   cS(t)  = exact min ops from the pool (<= 5; 6 means >= 6)
//   cv(t)  = remaining ops once v is in the set (Hcub: distance after adding v), v an operand of t's final op
//            or one level below:
//            top:    t = v op X                   1 + c(X),          c(X) in {0,1,2} exact, 3 via bitset
//            second: t = (v op Y) op X            2 + c(Y) + c(X),   X, Y in L0 u L1
// Scores: ben(v) = sum_t max(0, cS(t) - cv(t)),  hc(v) = sum_t 2^-(cv(t)) over targets with cv < cS.
// Output: S chosen_ben chosen_hc ncand nsample nvis(open targets with cS <= 5)  then the sample scores "b:h" (sample excludes chosen).
#define main mitm_main
#include "mitm.cpp"
#undef main

static int costS(u64 x) {           // 0..2 exact, 3 if in bitset, 9 otherwise
    if (x < 1 || x > LIM) return 9;
    if (const Rec* r = TB.get(x)) return r->cost;
    return btest(x) ? ML + 1 : 9;
}

int main() {
    ios::sync_with_stdio(false);
    string tag;
    while (cin >> tag) {
        size_t np, nt; cin >> LIM >> np; vector<u64> pool(np); for (auto& v : pool) cin >> v;
        cin >> nt; vector<u64> tg(nt); for (auto& v : tg) cin >> v;
        u64 chosen; int ns; u64 seed; cin >> chosen >> ns >> seed;
        build(pool);
        // exact cost of each open target from the pool
        vector<int> cS(nt);
        for (size_t i = 0; i < nt; i++) { cS[i] = 6; for (int k = 0; k <= 5; k++) if (solve(tg[i], k, nullptr)) { cS[i] = k; break; } }
        // second-level cloud: Z = t op^-1 X for X in L0 u L1  ->  (target index, c(X))
        unordered_map<u64, vector<pair<int, int>>> cloud; cloud.reserve(nt * 60000);
        Inv iv[6];
        for (size_t i = 0; i < nt; i++) for (int a = 0; a <= 1; a++) for (u64 X : LV[a]) {
            int n = inverses(tg[i], X, iv);
            for (int j = 0; j < n; j++) { auto& e = cloud[iv[j].b];
                bool dup = false; for (auto& p : e) if (p.first == (int)i) { p.second = min(p.second, a); dup = true; }
                if (!dup) e.push_back({(int)i, a}); }
        }
        auto score = [&](u64 v, double& ben, double& hc) {
            vector<int> cv(nt, 99);
            for (size_t i = 0; i < nt; i++) {
                int n = inverses(tg[i], v, iv);
                for (int j = 0; j < n; j++) { int c = costS(iv[j].b); if (iv[j].b == v) c = 0; cv[i] = min(cv[i], 1 + c); }
            }
            for (int a = 0; a <= 1; a++) for (u64 Y : LV[a]) for (char op : OPS) for (int sw = 0; sw < 2; sw++) {
                u64 W; if (!(sw ? app(op, Y, v, W) : app(op, v, Y, W)) || W < 1) continue;
                if ((op == '+' || op == '*') && sw) continue;
                auto it = cloud.find(W); if (it == cloud.end()) continue;
                for (auto& p : it->second) cv[p.first] = min(cv[p.first], 2 + a + p.second);
            }
            ben = 0; hc = 0;
            for (size_t i = 0; i < nt; i++) if (cv[i] < cS[i]) { ben += cS[i] - cv[i]; hc += ldexp(1.0, -cv[i]); }
        };
        double cb, ch; score(chosen, cb, ch);
        vector<u64> cand; for (u64 v : LV[1]) if (v != chosen) cand.push_back(v);
        mt19937_64 rg(seed); shuffle(cand.begin(), cand.end(), rg);
        if ((int)cand.size() > ns) cand.resize(ns);
        int nvis = 0; for (int c : cS) nvis += c <= 5;
        cout << "S " << cb << " " << ch << " " << LV[1].size() << " " << cand.size() << " " << nvis;
        for (u64 v : cand) { double b, h; score(v, b, h); cout << " " << b << ":" << h; }
        cout << "\n" << flush;
    }
}

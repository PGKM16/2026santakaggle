// regsa (exp Q30): simulated annealing over the instruction list itself (STOKE shape), written from the puzzle rules.
// State: L instructions [op, i, j, d] over the real registers. An instruction with an invalid result is dead (no write).
// Cost = #instructions in the cones of the first target hits + LAMBDA * sum over missing targets of dist(t).
// Dead and unused instructions are free: they are pruned at output, so L is only a capacity.
// usage: regsa SECS SEED SLACK LAMBDA < P-blocks   (P-block = tools/run_engine.encode: puzzle + start program)
// output: "R id start_len best_len" + program lines (op i j d), and a stats line "# id moves acc ..." on stderr
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef __int128 i128;

struct Ins { char op; int8_t i, j, d; };
struct Puz { string id; vector<u64> st, tg; u64 lim; int R; vector<Ins> prog; };

static bool readP(istream& in, Puz& p) {
    string tag; if (!(in >> tag)) return false;
    int n; in >> p.id >> n; p.st.resize(n); for (auto& x : p.st) in >> x;
    in >> n; p.tg.resize(n); for (auto& x : p.tg) in >> x;
    in >> p.lim >> p.R >> n; p.prog.resize(n);
    for (auto& x : p.prog) { string op; int a, b, c; in >> op >> a >> b >> c; x = {op[0], (int8_t)a, (int8_t)b, (int8_t)c}; }
    return true;
}

static inline bool apply(char op, u64 a, u64 b, u64 lim, u64& r) {
    switch (op) {
        case '+': r = a + b; break;
        case '-': if (a <= b) return false; r = a - b; break;
        case '*': { i128 x = (i128)a * b; if (x > (i128)lim) return false; r = (u64)x; break; }
        default: if (b == 0 || a % b) return false; r = a / b;
    }
    return r >= 1 && r <= lim;
}

struct Eng {
    const Puz& p; int L, R; u64 lim; double lambda; mt19937_64 rng;
    vector<Ins> I; vector<array<u64, 48>> S; vector<array<int16_t, 48>> W;   // register values / last writer before position k
    vector<u64> val; vector<char> dead; vector<array<int16_t, 2>> prod; vector<int> tgAt;
    unordered_map<u64, int> tix; int nT;
    vector<int> hit; vector<char> live; int liveN = 0, missN = 0; double cost = 0;

    Eng(const Puz& P, int slack, double lam, u64 seed) : p(P), R(P.R), lim(P.lim), lambda(lam), rng(seed) {
        for (u64 t : p.tg) if (!count(p.st.begin(), p.st.end(), t) && !tix.count(t)) { int k = tix.size(); tix[t] = k; }
        nT = tix.size(); I = p.prog;
        int ns = p.st.size();
        for (int s = 0; s < slack; s++) I.push_back({"+-*/"[rng() % 4], (int8_t)(rng() % ns), (int8_t)(rng() % ns), (int8_t)(rng() % R)});
        L = I.size(); S.resize(L + 1); W.resize(L + 1); val.resize(L); dead.resize(L); prod.resize(L); tgAt.resize(L); live.resize(L);
        S[0].fill(0); W[0].fill(-2);
        for (int r = 0; r < ns; r++) { S[0][r] = p.st[r]; W[0][r] = -1; }
        replay(0); evaluate();
    }
    void replay(int k) {
        for (int q = k; q < L; q++) {
            S[q + 1] = S[q]; W[q + 1] = W[q]; const Ins& x = I[q]; u64 a = S[q][x.i], b = S[q][x.j], r;
            prod[q] = {W[q][x.i], W[q][x.j]};
            if (a && b && apply(x.op, a, b, lim, r)) { dead[q] = 0; val[q] = r; S[q + 1][x.d] = r; W[q + 1][x.d] = q;
                auto it = tix.find(r); tgAt[q] = it == tix.end() ? -1 : it->second; }
            else { dead[q] = 1; val[q] = 0; tgAt[q] = -1; }
        }
    }
    vector<u64> paid;   // values already paid for: starts and live results (register availability ignored: an estimate)
    double dist(u64 t) {
        const u64* v = paid.data(); int n = paid.size();
        auto has = [&](u64 x) { return binary_search(v, v + n, x); };
        int best = 64;
        for (int i = 0; i < n; i++) { u64 a = v[i];
            if ((t > a && has(t - a)) || (a > t && has(a - t)) || (t + a <= lim && has(t + a))) return 1;
            if ((t % a == 0 && has(t / a)) || ((i128)t * a <= (i128)lim && has(t * a))) return 1;
            u64 d = t > a ? t - a : a - t; best = min(best, 64 - __builtin_clzll(d | 1)); }
        return 1.0 + best / 12.0;
    }
    void evaluate() {
        hit.assign(nT, -1); for (int q = 0; q < L; q++) if (tgAt[q] >= 0 && hit[tgAt[q]] < 0) hit[tgAt[q]] = q;
        fill(live.begin(), live.end(), 0); missN = 0; double miss = 0;
        for (int t = 0; t < nT; t++) if (hit[t] >= 0) live[hit[t]] = 1; else missN++;
        for (int q = L - 1; q >= 0; q--) if (live[q]) for (int s = 0; s < 2; s++) if (prod[q][s] >= 0) live[prod[q][s]] = 1;
        liveN = 0; for (int q = 0; q < L; q++) liveN += live[q];
        if (missN) {
            paid.assign(p.st.begin(), p.st.end()); for (int q = 0; q < L; q++) if (live[q]) paid.push_back(val[q]);
            sort(paid.begin(), paid.end()); paid.erase(unique(paid.begin(), paid.end()), paid.end());
            for (auto& [t, k] : tix) if (hit[k] < 0) miss += dist(t); }
        cost = liveN + lambda * miss;
    }
    int deps(int q) {          // targets whose first-hit cone contains instruction q (0 if q is not live)
        if (!live[q]) return 0; vector<char> D(L, 0); D[q] = 1; int n = 0;
        for (int z = q; z < L; z++) { if (z > q && live[z] && ((prod[z][0] >= 0 && D[prod[z][0]]) || (prod[z][1] >= 0 && D[prod[z][1]]))) D[z] = 1;
            if (D[z] && tgAt[z] >= 0 && hit[tgAt[z]] == z) n++; }
        return n; }
    vector<Ins> output() { vector<Ins> o; for (int q = 0; q < L; q++) if (live[q]) o.push_back(I[q]); return o; }
    int defReg(int q) { for (int t = 0; t < 64; t++) { int r = rng() % R; if (S[q][r]) return r; } return 0; }
    int pos() { double u = uniform_real_distribution<double>(0, 1)(rng); return rng() % 3 ? (int)(L * u) : L - 1 - (int)(L * u * u); }

    // aim: a missing target t made in one op at a non-live position q from the register file before q
    bool aim(int& q0, Ins& old0) {
        vector<int> miss; for (auto& [t, k] : tix) if (hit[k] < 0) miss.push_back(k);
        if (miss.empty()) return false;
        u64 t = 0; int km = miss[rng() % miss.size()]; for (auto& [v, k] : tix) if (k == km) t = v;
        for (int tries = 0; tries < 8; tries++) {
            int q = pos(); if (live[q]) continue;
            const auto& F = S[q];
            for (int i = 0; i < R; i++) if (F[i]) for (int j = 0; j < R; j++) if (F[j]) for (char op : {'+', '-', '*', '/'}) {
                u64 r; if (!apply(op, F[i], F[j], lim, r) || r != t) continue;
                // destination: a register not read before its next write after q
                vector<int> ok;
                for (int d = 0; d < R; d++) { bool rd = false;
                    for (int z = q + 1; z < L; z++) { if (live[z] && (I[z].i == d || I[z].j == d)) { rd = true; break; } if (!dead[z] && I[z].d == d) break; }
                    if (!rd) ok.push_back(d); }
                if (ok.empty()) return false;
                q0 = q; old0 = I[q]; I[q] = {op, (int8_t)i, (int8_t)j, (int8_t)ok[rng() % ok.size()]}; return true;
            }
        }
        return false;
    }
};

int main(int argc, char** argv) {
    double secs = atof(argv[1]); u64 seed = atoll(argv[2]); int slack = atoi(argv[3]); double lam = atof(argv[4]);
    double T0 = argc > 5 ? atof(argv[5]) : 2.0, T1 = argc > 6 ? atof(argv[6]) : 0.05;
    Puz p;
    while (readP(cin, p)) {
        Eng E(p, slack, lam, seed * 0x9E3779B97F4A7C15ULL ^ hash<string>{}(p.id));
        vector<Ins> best; if (!E.missN) best = E.output();
        long moves = 0, acc = 0; bool diag = getenv("DIAG"); long prop[5] = {0}, ac[5] = {0}, imp[5] = {0}; auto t0 = chrono::steady_clock::now(); double el = 0, T = T0;
        uniform_real_distribution<double> U(0, 1);
        while (true) {
            if ((moves & 255) == 0) { el = chrono::duration<double>(chrono::steady_clock::now() - t0).count(); if (el > secs) break; T = T0 * pow(T1 / T0, el / secs); }
            moves++;
            int m = E.rng() % 100, q = 0, q2 = -1; Ins o1{}, o2{};
            if (m < 8 && E.missN) { if (!E.aim(q, o1)) continue; }
            else {
                q = E.pos(); o1 = E.I[q]; Ins& x = E.I[q];
                if (m < 40) { if (E.rng() & 1) x.i = E.defReg(q); else x.j = E.defReg(q); }
                else if (m < 55) x.op = "+-*/"[E.rng() % 4];
                else if (m < 70) x.d = E.rng() % E.R;
                else if (m < 82) { if (q + 1 >= E.L) continue; q2 = q + 1; o2 = E.I[q2]; swap(E.I[q], E.I[q2]); }
                else { if (E.live[q]) continue; x = {"+-*/"[E.rng() % 4], (int8_t)E.defReg(q), (int8_t)E.defReg(q), (int8_t)(E.rng() % E.R)}; }
            }
            int bk = 4; if (diag && !(m < 8)) { int d = E.deps(q); if (q2 >= 0) d = max(d, E.deps(q2)); bk = d == 0 ? 0 : d == 1 ? 1 : d <= 4 ? 2 : 3; }
            prop[bk]++;
            double c0 = E.cost; E.replay(q); E.evaluate();
            double dc = E.cost - c0;
            if (dc <= 0 || U(E.rng) < exp(-dc / T)) {
                acc++; ac[bk]++; if (dc < 0) imp[bk]++;
                if (!E.missN && (best.empty() || E.liveN < (int)best.size())) best = E.output();
            } else {
                E.I[q] = o1; if (q2 >= 0) E.I[q2] = o2; E.replay(q); E.evaluate();
            }
        }
        printf("R %s %zu %zu\n", p.id.c_str(), p.prog.size(), best.size());
        for (auto& x : best) printf("%c %d %d %d\n", x.op, x.i, x.j, x.d);
        fflush(stdout);
        if (diag) { const char* nm[5] = {"0", "1", "2-4", "5+", "aim"}; for (int b = 0; b < 5; b++) fprintf(stderr, "  deps %s: proposed %ld accepted %ld (%.4f) improving %ld\n", nm[b], prop[b], ac[b], prop[b] ? (double)ac[b] / prop[b] : 0, imp[b]); }
        fprintf(stderr, "# %s moves %ld (%.0f/s) acc %.3f final live %d miss %d best %zu\n", p.id.c_str(), moves, moves / max(el, 1e-9), (double)acc / moves, E.liveN, E.missN, best.size());
    }
}

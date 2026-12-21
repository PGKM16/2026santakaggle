// elf.cpp — C++ core for Santa 2026 (The Elf Calculator).
//
// Model: a program is a set of values, each derived once by a recipe (op, a, b) from values that exist before it.
// Pieces:
//   HMap         open-addressing u64 -> Rec table (values are >= 1, so key 0 = empty)
//   State        current value set R with recipes + incremental pair table D1 (every a∘b not yet in R)
//   complete()   bidirectional search: fewest new values (<= 3) that derive target t from R.
//                forward side = D1 (one step from R); backward side = inverses of t w.r.t. members of R / D1.
//   greedy()     complete all remaining targets, cheapest first, randomised tie-breaks.
//   schedule()   list scheduler: value DAG -> program in <= 48 registers (randomised restarts).
//
// I/O (same format as the public triwalk engine, so drivers are interchangeable):
//   in : "P id ns s.. nt t.. limit regs n" followed by n lines "op i j d"
//   out: "R id old new" + program lines when shorter; "V id old new" + lines when equal (variant)
//
// Modes:
//   --mode recomplete : keep the shared scaffold of the input program, drop every target's private chain,
//                       re-complete all targets greedily with depth <= --depth; repeat --iters times, keep best.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
typedef __uint128_t u128;

struct Rec { char op; u64 a, b; };

// ── hash table ──────────────────────────────────────────────────────────────────────────────────
static inline u64 mix(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }

struct HMap {
    vector<u64> K; vector<Rec> V; size_t mask = 0, n = 0;
    HMap(size_t cap = 1024) { init(cap); }
    void init(size_t cap) { size_t c = 16; while (c < cap * 2) c <<= 1; K.assign(c, 0); V.assign(c, Rec{0, 0, 0}); mask = c - 1; n = 0; }
    void clear() { fill(K.begin(), K.end(), 0); n = 0; }
    const Rec* find(u64 k) const { size_t i = mix(k) & mask; while (K[i]) { if (K[i] == k) return &V[i]; i = (i + 1) & mask; } return nullptr; }
    bool has(u64 k) const { return find(k) != nullptr; }
    bool insert(u64 k, const Rec& r) {            // false if present
        if ((n + 1) * 2 > K.size()) grow();
        size_t i = mix(k) & mask; while (K[i]) { if (K[i] == k) return false; i = (i + 1) & mask; }
        K[i] = k; V[i] = r; n++; return true;
    }
    void grow() { vector<u64> k2 = K; vector<Rec> v2 = V; init(K.size()); for (size_t i = 0; i < k2.size(); i++) if (k2[i]) insert(k2[i], v2[i]); }
    template <class F> void each(F f) const { for (size_t i = 0; i < K.size(); i++) if (K[i]) f(K[i], V[i]); }
};

// ── arithmetic ──────────────────────────────────────────────────────────────────────────────────
static inline bool apply(char op, u64 a, u64 b, u64 lim, u64& v) {
    switch (op) {
        case '+': v = a + b; return v <= lim;
        case '-': if (a <= b) return false; v = a - b; return true;
        case '*': { u128 p = (u128)a * b; if (p > lim) return false; v = (u64)p; return true; }
        case '/': if (b == 0 || a % b) return false; v = a / b; return v >= 1;
    }
    return false;
}

// all (w, recipe-of-t) such that t = x ∘ w or t = w ∘ x
struct Inv { u64 w; Rec r; };
static inline int inverses(u64 t, u64 x, u64 lim, Inv* out) {
    int n = 0;
    if (t > x) out[n++] = {t - x, {'+', x, t - x}};                     // t = x + w
    if (x > t) out[n++] = {x - t, {'-', x, x - t}};                     // t = x - w
    if (t + x <= lim && t + x > t) out[n++] = {t + x, {'-', t + x, x}}; // t = w - x
    if (t % x == 0) out[n++] = {t / x, {'*', x, t / x}};                // t = x * w
    if (x % t == 0) out[n++] = {x / t, {'/', x, x / t}};                // t = x / w
    { u128 p = (u128)t * x; if (p <= lim) out[n++] = {(u64)p, {'/', (u64)p, x}}; }  // t = w / x
    return n;
}

// ── puzzle / IO ─────────────────────────────────────────────────────────────────────────────────
struct Puzzle { string id; vector<u64> starts, targets; u64 lim; int regs; vector<array<int, 4>> prog; vector<u64> extra; };

static bool readPuzzle(istream& in, Puzzle& p) {
    string tag; if (!(in >> tag)) return false;
    if (tag != "P") return false;
    int ns, nt, n; in >> p.id >> ns; p.starts.assign(ns, 0); for (auto& x : p.starts) in >> x;
    in >> nt; p.targets.assign(nt, 0); for (auto& x : p.targets) in >> x;
    in >> p.lim >> p.regs >> n; p.prog.assign(n, {0, 0, 0, 0});
    for (auto& x : p.prog) { string op; in >> op >> x[1] >> x[2] >> x[3]; x[0] = op[0]; }
    p.extra.clear(); in >> ws;
    if (in.peek() == 'C') { string c; int m; in >> c >> m; p.extra.assign(m, 0); for (auto& x : p.extra) in >> x; }   // optional "C m v1..vm"
    return true;
}

static vector<pair<u64, Rec>> recipesOf(const Puzzle& p) {   // first producer of each non-start value, in program order
    vector<u64> R(p.regs, 0); for (size_t i = 0; i < p.starts.size(); i++) R[i] = p.starts[i];
    unordered_set<u64> seen(p.starts.begin(), p.starts.end()); vector<pair<u64, Rec>> out;
    for (auto& x : p.prog) { u64 a = R[x[1]], b = R[x[2]], v = 0; apply((char)x[0], a, b, p.lim, v); R[x[3]] = v; if (seen.insert(v).second) out.push_back({v, {(char)x[0], a, b}}); }
    return out;
}

// ── state: value set + pair table ───────────────────────────────────────────────────────────────
struct State {
    u64 lim; HMap rec{512};       // value -> recipe (starts: op 0)
    vector<u64> vals;             // insertion order = a valid topological order
    HMap d1{1 << 16};             // pair results not in R -> recipe
    explicit State(u64 L) : lim(L) {}
    bool has(u64 v) const { return rec.has(v); }
    void addPairs(u64 v) {        // pair results of v with every member (incl. itself)
        for (u64 x : vals) {
            u64 r;
            const char ops[4] = {'+', '-', '*', '/'};
            for (char op : ops) {
                if (apply(op, v, x, lim, r) && !rec.has(r)) d1.insert(r, {op, v, x});
                if (x != v && op != '+' && op != '*' && apply(op, x, v, lim, r) && !rec.has(r)) d1.insert(r, {op, x, v});
            }
        }
    }
    void add(u64 v, Rec r) { if (rec.has(v)) return; rec.insert(v, r); vals.push_back(v); addPairs(v); }
    const unordered_set<u64>* ban = nullptr;   // values this tour may not create (ACO taboo)
    bool banned(u64 w) const { return ban && ban->count(w); }
    const Rec* inD1(u64 w) const { if (rec.has(w) || banned(w)) return nullptr; return d1.find(w); }   // stale entries (now in R) ignored
};

// ── completion search ──────────────────────────────────────────────────────────────────────────
// returns the new values (in derivation order) needed for t; empty + ok=false if none within maxDepth
struct Plan { int cost = 99; vector<pair<u64, Rec>> steps; };

static Plan complete(const State& S, u64 t, int maxDepth, mt19937_64& rng) {
    Plan best;
    if (S.has(t)) { best.cost = 0; return best; }
    if (const Rec* r = S.inD1(t)) { best.cost = 1; best.steps = {{t, *r}}; return best; }
    if (maxDepth < 2) return best;
    Inv iv[6], iv2[6];
    // depth 2: t = x ∘ w, w in D1
    vector<Plan> cands;
    for (u64 x : S.vals) {
        int n = inverses(t, x, S.lim, iv);
        for (int i = 0; i < n; i++) if (const Rec* rw = S.inD1(iv[i].w)) { Plan p; p.cost = 2; p.steps = {{iv[i].w, *rw}, {t, iv[i].r}}; cands.push_back(p); }
    }
    if (t % 2 == 0) if (const Rec* rw = S.inD1(t / 2)) { Plan p; p.cost = 2; p.steps = {{t / 2, *rw}, {t, {'+', t / 2, t / 2}}}; cands.push_back(p); }
    { u64 s = (u64)sqrtl((long double)t); while (s * s > t) s--; while ((s + 1) * (s + 1) <= t) s++;
      if (s * s == t) if (const Rec* rw = S.inD1(s)) { Plan p; p.cost = 2; p.steps = {{s, *rw}, {t, {'*', s, s}}}; cands.push_back(p); } }
    if (!cands.empty()) return cands[rng() % cands.size()];
    if (maxDepth < 3) return best;
    // depth 3a: t = w1 ∘ w2, both in D1
    S.d1.each([&](u64 w1, const Rec& r1) {
        if (S.rec.has(w1) || cands.size() > 64) return;
        int n = inverses(t, w1, S.lim, iv);
        for (int i = 0; i < n; i++) { u64 w2 = iv[i].w; if (w2 == w1) continue;
            if (const Rec* r2 = S.inD1(w2)) { Plan p; p.cost = 3; p.steps = {{w1, r1}, {w2, *r2}, {t, iv[i].r}}; cands.push_back(p); } }
    });
    // depth 3b: t = x ∘ w, w = y ∘ u, u in D1
    if (cands.size() < 64) for (u64 x : S.vals) {
        int n = inverses(t, x, S.lim, iv);
        for (int i = 0; i < n; i++) { u64 w = iv[i].w; if (S.has(w) || w == t || S.banned(w)) continue;
            for (u64 y : S.vals) { int m = inverses(w, y, S.lim, iv2);
                for (int j = 0; j < m; j++) { u64 u = iv2[j].w; if (u == t || u == w) continue;
                    if (const Rec* ru = S.inD1(u)) { Plan p; p.cost = 3; p.steps = {{u, *ru}, {w, iv2[j].r}, {t, iv[i].r}}; cands.push_back(p); } } } }
        if (cands.size() > 64) break;
    }
    if (!cands.empty()) return cands[rng() % cands.size()];
    return best;
}


// deep completion by near-factorisation (recursive Horner / mixed radix):
//   t = x·q + r  or  t = x·q - r   with x in R, q = floor/ceil(t/x), remainder r in R ∪ D1 ∪ {0} ("residue hit"),
//   q completed with depth <= 3 or recursively. Cost = cost(q) + cost(r) + 1 (product) + [r > 0] (adjust).
static Plan completeDeep(const State& S, u64 t, int K, int levels, mt19937_64& rng, bool top = true) {
    Plan best = complete(S, t, top ? 3 : 2, rng); if (best.cost <= 2 || levels <= 0 || K <= 0) return best;
    struct C { u64 x, q, r; bool plus; int c0; };
    vector<C> cand;
    for (u64 x : S.vals) { if (x < 2 || x > t / 2) continue; u64 q0 = t / x;
        for (int s = 0; s < 2; s++) { u64 q = q0 + s; if (q < 2) continue; u128 pr = (u128)x * q; if (pr > S.lim) continue;
            u64 P = (u64)pr; bool plus = P <= t; u64 r = plus ? t - P : P - t;
            int rc; if (r == 0) rc = 0; else if (S.has(r)) rc = 0; else if (S.inD1(r)) rc = 1; else continue;
            if (S.banned(q) || S.banned(P) || q == t || P == t) continue;
            cand.push_back({x, q, r, plus, rc + 1 + (r > 0)}); } }
    // cheaper adjust first, then smaller q (fewer bits left to build)
    sort(cand.begin(), cand.end(), [](const C& a, const C& b) { return a.c0 != b.c0 ? a.c0 < b.c0 : a.q < b.q; });
    for (int i = 0; i < (int)cand.size() && i < K; i++) { auto& c = cand[i];
        if (c.c0 + 1 >= best.cost) continue;
        Plan sub; if (S.has(c.q)) sub.cost = 0; else sub = levels > 1 ? completeDeep(S, c.q, max(4, K / 3), levels - 1, rng, false) : complete(S, c.q, 2, rng);
        if (sub.cost >= 99 || sub.cost + c.c0 >= best.cost) continue;
        u64 P = (u64)((u128)c.x * c.q);
        if (c.r > 0 && !S.has(c.r)) { const Rec* rr = S.inD1(c.r); sub.steps.push_back({c.r, *rr}); }
        if (c.r == 0) sub.steps.push_back({t, {'*', c.x, c.q}});
        else { sub.steps.push_back({P, {'*', c.x, c.q}}); sub.steps.push_back({t, c.plus ? Rec{'+', P, c.r} : Rec{'-', P, c.r}}); }
        sub.cost += c.c0; best = sub;
    }
    return best;
}

// ── scheduler: value DAG -> program in <= regs registers ────────────────────────────────────────
// 1) greedy topological order (fewest net registers, randomised), 2) anneal the order on register overflow,
// 3) assign registers along a feasible order (dying operand's register first, else a free one).
struct Sched {
    int R, base, N, M; vector<array<int, 2>> opd; vector<int> nusers; vector<vector<int>> users; vector<int> startUsed;
    vector<u64> val; vector<char> opc; vector<int> startReg;   // startReg[i] for i < base
    Sched(const Puzzle& p, const vector<pair<u64, Rec>>& nodes) {
        R = p.regs; N = nodes.size(); unordered_map<u64, int> id;
        for (size_t r = 0; r < p.starts.size(); r++) if (!id.count(p.starts[r])) { id[p.starts[r]] = val.size(); val.push_back(p.starts[r]); startReg.push_back(r); }
        base = val.size(); for (auto& [v, r] : nodes) { id[v] = val.size(); val.push_back(v); opc.push_back(r.op); }
        M = val.size(); opd.resize(N); nusers.assign(M, 0); users.assign(M, {});
        for (int k = 0; k < N; k++) { int a = id.at(nodes[k].second.a), b = id.at(nodes[k].second.b); opd[k] = {a, b};
            users[a].push_back(k); nusers[a]++; if (b != a) { users[b].push_back(k); nusers[b]++; } }
    }
    vector<int> greedy(double noise, mt19937_64& rng) {
        uniform_real_distribution<double> U(0, 1); vector<int> rem = nusers, pend(N), ready, order; int live = 0;
        for (int i = 0; i < base; i++) live += rem[i] > 0;
        for (int k = 0; k < N; k++) { pend[k] = (opd[k][0] >= base) + (opd[k][1] != opd[k][0] && opd[k][1] >= base); if (!pend[k]) ready.push_back(k); }
        while (!ready.empty()) {
            int bi = 0; double bk = 1e18;
            for (int q = 0; q < (int)ready.size(); q++) { int k = ready[q], a = opd[k][0], b = opd[k][1];
                int dying = (rem[a] == 1) + (b != a && rem[b] == 1);
                double key = ((rem[base + k] > 0) - dying) * 4.0 + (live - dying >= R ? 100 : 0)
                             - (1.0 / max(rem[a], 1)) - (b != a ? 1.0 / max(rem[b], 1) : 0) + noise * 4 * U(rng);
                if (key < bk) { bk = key; bi = q; } }
            int k = ready[bi]; ready[bi] = ready.back(); ready.pop_back(); order.push_back(k);
            int a = opd[k][0], b = opd[k][1]; if (--rem[a] == 0) live--; if (b != a && --rem[b] == 0) live--; if (rem[base + k] > 0) live++;
            for (int w : users[base + k]) if (--pend[w] == 0) ready.push_back(w);
        }
        return order;
    }
    int cost(const vector<int>& order) const {     // total register overflow (0 = feasible)
        static thread_local vector<int> rem; rem = nusers; int live = 0, over = 0;
        for (int i = 0; i < base; i++) live += rem[i] > 0;
        for (int k : order) { int a = opd[k][0], b = opd[k][1]; int dying = 0;
            if (--rem[a] == 0) dying++; if (b != a && --rem[b] == 0) dying++;
            live -= dying; if (live >= R) over += live - R + 1; if (rem[base + k] > 0) live++; }
        return over;
    }
    bool anneal(vector<int>& order, int iters, mt19937_64& rng) {
        vector<int> pos(N); auto setpos = [&] { for (int i = 0; i < N; i++) pos[order[i]] = i; }; setpos();
        int c = cost(order); if (!c) return true; uniform_real_distribution<double> U(0, 1);
        for (int it = 0; it < iters && c; it++) {
            int i = rng() % N, k = order[i], lo = 0, hi = N - 1;
            for (int o : {opd[k][0], opd[k][1]}) if (o >= base) lo = max(lo, pos[o - base] + 1);
            for (int w : users[base + k]) hi = min(hi, pos[w] - 1);
            if (hi <= lo) continue; int j = lo + rng() % (hi - lo + 1); if (j == i) continue;
            vector<int> o2 = order; o2.erase(o2.begin() + i); o2.insert(o2.begin() + j, k);
            int c2 = cost(o2); double T = 0.6 * (1.0 - (double)it / iters) + 0.05;
            if (c2 <= c || U(rng) < exp((c - c2) / T)) { order.swap(o2); c = c2; setpos(); }
        }
        return c == 0;
    }
    // lazy order: finish sinks in the given sequence, each by a depth-first post-order of its missing cone
    vector<int> lazy(const vector<int>& sinks, mt19937_64& rng, bool flip) const {
        vector<char> done(N, 0); vector<int> order; order.reserve(N);
        vector<pair<int, int>> st;                         // (node, state)
        for (int s : sinks) { st.push_back({s, 0});
            while (!st.empty()) { auto [k, stt] = st.back(); st.pop_back(); if (done[k]) continue;
                if (stt == 0) { st.push_back({k, 1}); int a = opd[k][0] - base, b = opd[k][1] - base;
                    bool sw = flip ? (rng() & 1) : (depthOf[a < 0 ? 0 : a] < depthOf[b < 0 ? 0 : b]);
                    if (sw) swap(a, b);
                    if (b >= 0 && !done[b]) st.push_back({b, 0}); if (a >= 0 && !done[a]) st.push_back({a, 0}); }
                else { done[k] = 1; order.push_back(k); } } }
        return order;
    }
    vector<int> depthOf;   // cone size proxy, for Sethi–Ullman-style operand order
    vector<int> sinkList() { vector<int> s; for (int k = 0; k < N; k++) if (users[base + k].empty()) s.push_back(k);
        depthOf.assign(N, 1); for (int k = 0; k < N; k++) for (int o : {opd[k][0], opd[k][1]}) if (o >= base) depthOf[k] = max(depthOf[k], depthOf[o - base] + 1);
        return s; }
    bool annealSinks(vector<int>& order, int iters, mt19937_64& rng) {
        vector<int> sinks = sinkList(); shuffle(sinks.begin(), sinks.end(), rng);
        vector<int> cur = lazy(sinks, rng, false); int c = cost(cur); order = cur; int bc = c;
        uniform_real_distribution<double> U(0, 1);
        for (int it = 0; it < iters && bc; it++) {
            vector<int> s2 = sinks; int i = rng() % s2.size(), j = rng() % s2.size();
            if (rng() & 1) swap(s2[i], s2[j]); else { int x = s2[i]; s2.erase(s2.begin() + i); s2.insert(s2.begin() + j, x); }
            auto o2 = lazy(s2, rng, (rng() % 4) == 0); int c2 = cost(o2); double T = 1.0 * (1.0 - (double)it / iters) + 0.05;
            if (c2 <= c || U(rng) < exp((c - c2) / T)) { sinks = s2; c = c2; if (c < bc) { bc = c; order = o2; } }
        }
        return bc == 0;
    }
    // topological order that follows per-node hints (Kahn with a priority queue)
    vector<int> hinted(const vector<double>& h) const {
        vector<int> pend(N), order; priority_queue<pair<double, int>, vector<pair<double, int>>, greater<>> pq;
        for (int k = 0; k < N; k++) { pend[k] = (opd[k][0] >= base) + (opd[k][1] != opd[k][0] && opd[k][1] >= base); if (!pend[k]) pq.push({h[k], k}); }
        while (!pq.empty()) { int k = pq.top().second; pq.pop(); order.push_back(k); for (int w : users[base + k]) if (--pend[w] == 0) pq.push({h[w], w}); }
        return order;
    }
    vector<array<int, 4>> assign(const vector<int>& order) const {
        vector<int> rem = nusers, regOf(M, -1), freeR; vector<char> used(R, 0); vector<array<int, 4>> prog;
        for (int i = 0; i < base; i++) { regOf[i] = startReg[i]; used[startReg[i]] = 1; if (rem[i] == 0) freeR.push_back(startReg[i]); }
        for (int r = R - 1; r >= 0; r--) if (!used[r]) freeR.push_back(r);
        for (int k : order) { int a = opd[k][0], b = opd[k][1], ra = regOf[a], rb = regOf[b]; vector<int> dy;
            if (--rem[a] == 0) dy.push_back(ra); if (b != a && --rem[b] == 0) dy.push_back(rb);
            int d; if (!dy.empty()) { d = dy[0]; for (size_t z = 1; z < dy.size(); z++) freeR.push_back(dy[z]); } else { d = freeR.back(); freeR.pop_back(); }
            prog.push_back({opc[k], ra, rb, d}); regOf[base + k] = d; if (rem[base + k] == 0) freeR.push_back(d); }
        return prog;
    }
};

// hint: value -> position in a reference program (values without a hint go right after their latest operand)
static bool schedule(const Puzzle& p, const vector<pair<u64, Rec>>& nodes, vector<array<int, 4>>& out, int tries, mt19937_64& rng,
                     const unordered_map<u64, double>* hint = nullptr) {
    Sched S(p, nodes); vector<int> best; int bc = INT_MAX;
    if (hint) {
        unordered_map<u64, double> h; vector<double> hv(S.N);
        for (int k = 0; k < S.N; k++) { u64 v = nodes[k].first; auto it = hint->find(v);
            if (it != hint->end()) hv[k] = it->second;
            else { double m = -1; for (u64 o : {nodes[k].second.a, nodes[k].second.b}) { auto j = h.find(o); if (j != h.end()) m = max(m, j->second); else { auto q = hint->find(o); if (q != hint->end()) m = max(m, q->second); } }
                hv[k] = m + 0.001; }
            h[v] = hv[k]; }
        best = S.hinted(hv); bc = S.cost(best);
        if (bc && S.anneal(best, 100 * tries, rng)) bc = 0;
        if (!bc) { out = S.assign(best); return true; }
        bc = INT_MAX; best.clear();
    }
    for (int t = 0; t < max(1, tries / 8); t++) { auto o = S.greedy(t == 0 ? 0.0 : 0.3 + 0.7 * t * 8.0 / tries, rng); int c = S.cost(o);
        if (c < bc) { bc = c; best = o; } if (!c) break; }
    if (bc) { vector<int> o2; if (S.annealSinks(o2, 60 * tries, rng)) best = o2; else { if (S.cost(o2) < bc) best = o2; if (!S.anneal(best, 200 * tries, rng)) return false; } }
    out = S.assign(best); return true;
}

// keep only values in the cone of the targets
static vector<pair<u64, Rec>> prune(const Puzzle& p, const vector<pair<u64, Rec>>& nodes) {
    unordered_map<u64, Rec> m; for (auto& [v, r] : nodes) m[v] = r;
    unordered_set<u64> S(p.starts.begin(), p.starts.end()), need; vector<u64> st;
    for (u64 t : p.targets) if (!S.count(t)) st.push_back(t);
    while (!st.empty()) { u64 v = st.back(); st.pop_back(); if (S.count(v) || need.count(v)) continue; need.insert(v); auto& r = m.at(v); st.push_back(r.a); st.push_back(r.b); }
    vector<pair<u64, Rec>> out; for (auto& n : nodes) if (need.count(n.first)) out.push_back(n);
    return out;
}

// ── mode: recomplete ────────────────────────────────────────────────────────────────────────────
// scaffold = values of the input program that serve >= 2 targets; private chains are re-searched.
static vector<pair<u64, Rec>> recomplete(const Puzzle& p, const vector<pair<u64, Rec>>& prog, int depth, mt19937_64& rng, int& fallbacks) {
    unordered_map<u64, Rec> m; for (auto& [v, r] : prog) m[v] = r;
    unordered_set<u64> S(p.starts.begin(), p.starts.end()), T;
    for (u64 t : p.targets) if (!S.count(t)) T.insert(t);
    unordered_map<u64, int> serves;   // number of targets whose cone contains v
    unordered_map<u64, vector<u64>> cone;
    for (u64 t : T) { unordered_set<u64> seen; vector<u64> st{t};
        while (!st.empty()) { u64 v = st.back(); st.pop_back(); if (S.count(v) || seen.count(v)) continue; seen.insert(v); st.push_back(m[v].a); st.push_back(m[v].b); }
        for (u64 v : seen) { serves[v]++; }
        cone[t] = vector<u64>(seen.begin(), seen.end()); }
    State st(p.lim); for (u64 s : p.starts) st.add(s, {0, 0, 0});
    vector<pair<u64, Rec>> out;
    for (auto& [v, r] : prog) if (serves[v] >= 2) { st.add(v, r); out.push_back({v, r}); }
    vector<u64> left; for (u64 t : T) if (!st.has(t)) left.push_back(t);
    fallbacks = 0;
    while (!left.empty()) {
        // cheapest target first: probe depth 1, then 2, then 3
        int bi = -1; Plan bp;
        for (int d = 1; d <= depth && bi < 0; d++) {
            vector<int> order(left.size()); iota(order.begin(), order.end(), 0); shuffle(order.begin(), order.end(), rng);
            for (int i : order) { Plan pl = complete(st, left[i], d, rng); if (pl.cost <= d) { bi = i; bp = pl; break; } }
        }
        if (bi < 0) {   // fallback: original private chain of some target, in program order
            bi = 0; fallbacks++; u64 t = left[0];
            unordered_set<u64> c(cone[t].begin(), cone[t].end());
            for (auto& [v, r] : prog) if (c.count(v) && !st.has(v)) bp.steps.push_back({v, r});
        }
        for (auto& [v, r] : bp.steps) if (!st.has(v)) { st.add(v, r); out.push_back({v, r}); }
        left.erase(left.begin() + bi);
        left.erase(remove_if(left.begin(), left.end(), [&](u64 t) { return st.has(t); }), left.end());
    }
    return prune(p, out);
}


// ── number theory: Pollard–rho factorisation for candidate generation ───────────────────────────
static u64 mulmod(u64 a, u64 b, u64 m) { return (u128)a * b % m; }
static u64 powmod(u64 a, u64 e, u64 m) { u64 r = 1; a %= m; while (e) { if (e & 1) r = mulmod(r, a, m); a = mulmod(a, a, m); e >>= 1; } return r; }
static bool isPrime(u64 n) {
    if (n < 2) return false; for (u64 q : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { if (n % q == 0) return n == q; }
    u64 d = n - 1; int s = 0; while (!(d & 1)) { d >>= 1; s++; }
    for (u64 a : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { u64 x = powmod(a, d, n); if (x == 1 || x == n - 1) continue; bool ok = false;
        for (int r = 1; r < s; r++) { x = mulmod(x, x, n); if (x == n - 1) { ok = true; break; } } if (!ok) return false; }
    return true;
}
static u64 rho(u64 n, mt19937_64& rng) {
    if (n % 2 == 0) return 2;
    while (true) { u64 x = rng() % n, c = rng() % (n - 1) + 1, y = x, g = 1, q = 1, ys = 0; int m = 128, r = 1;
        auto f = [&](u64 v) { return (mulmod(v, v, n) + c) % n; };
        do { x = y; for (int i = 0; i < r; i++) y = f(y); int k = 0;
            do { ys = y; for (int i = 0; i < min(m, r - k); i++) { y = f(y); q = mulmod(q, x > y ? x - y : y - x, n); } g = __gcd(q, n); k += m; } while (k < r && g == 1);
            r <<= 1; } while (g == 1);
        if (g == n) { do { ys = f(ys); g = __gcd(x > ys ? x - ys : ys - x, n); } while (g == 1); }
        if (g != n) return g; }
}
static void factor(u64 n, vector<u64>& f, mt19937_64& rng) {
    if (n == 1) return; if (isPrime(n)) { f.push_back(n); return; }
    for (u64 q : {2, 3, 5, 7, 11, 13}) if (n % q == 0) { f.push_back(q); factor(n / q, f, rng); return; }
    u64 d = rho(n, rng); factor(d, f, rng); factor(n / d, f, rng);
}
static vector<u64> divisors(u64 n, mt19937_64& rng, size_t cap) {
    vector<u64> f; factor(n, f, rng); sort(f.begin(), f.end()); vector<u64> d{1};
    for (size_t i = 0; i < f.size();) { size_t j = i; while (j < f.size() && f[j] == f[i]) j++; size_t m = d.size(); u64 pw = 1;
        for (size_t e = i; e < j; e++) { pw *= f[i]; for (size_t k = 0; k < m; k++) d.push_back(d[k] * pw); } i = j; if (d.size() > 4 * cap) break; }
    sort(d.begin(), d.end()); d.erase(unique(d.begin(), d.end()), d.end());
    vector<u64> out; for (u64 x : d) if (x > 1 && x < n) out.push_back(x);
    if (out.size() > cap) { shuffle(out.begin(), out.end(), rng); out.resize(cap); }
    return out;
}

// ── ACO over scaffold values (binary MAX–MIN ant system) ───────────────────────────────────────
// pheromone tau[c] = probability that an ant requests candidate value c. A tour completes every target and every
// requested candidate, cheapest first (bidirectional completion, depth <= 3); targets beyond depth fall back to the
// reference chain. Unused values are pruned; tour cost = number of values. Pheromone follows the best tours.
struct ACO {
    const Puzzle& p; mt19937_64& rng; int depthT, depthC; double rho_, tmin, tmax;
    vector<u64> pool; unordered_map<u64, int> idx; vector<double> tau;
    unordered_map<u64, Rec> refRec; unordered_map<u64, vector<u64>> refCone; unordered_map<u64, double> hint;
    unordered_set<u64> starts, targets;
    long tours = 0, scheds = 0, feas = 0; bool banMode = true; double banMin = 0.0;

    ACO(const Puzzle& P, const vector<pair<u64, Rec>>& ref, mt19937_64& R, int dT, int dC, double rh) : p(P), rng(R), depthT(dT), depthC(dC), rho_(rh) {
        starts.insert(p.starts.begin(), p.starts.end());
        for (u64 t : p.targets) if (!starts.count(t)) targets.insert(t);
        for (size_t i = 0; i < ref.size(); i++) { refRec[ref[i].first] = ref[i].second; hint[ref[i].first] = i; }
        for (u64 t : targets) { unordered_set<u64> seen; vector<u64> st{t};
            while (!st.empty()) { u64 v = st.back(); st.pop_back(); if (starts.count(v) || seen.count(v)) continue; seen.insert(v); st.push_back(refRec[v].a); st.push_back(refRec[v].b); }
            for (auto& [v, r] : ref) if (seen.count(v)) refCone[t].push_back(v); }
    }
    int addCand(u64 v, double t0) {
        if (v < 1 || v > p.lim || starts.count(v) || targets.count(v)) return -1;
        auto it = idx.find(v); if (it != idx.end()) return it->second;
        idx[v] = pool.size(); pool.push_back(v); tau.push_back(t0); return pool.size() - 1;
    }
    void buildPool(const vector<pair<u64, Rec>>& ref, double tauRef) {
        for (auto& [v, r] : ref) addCand(v, tauRef);
        vector<u64> nt; for (u64 v : p.extra) nt.push_back(v);
        vector<u64> T(targets.begin(), targets.end());
        for (u64 t : T) for (u64 d : divisors(t, rng, 24)) nt.push_back(d);
        for (size_t i = 0; i < T.size(); i++) for (size_t j = i + 1; j < T.size(); j++) {
            u64 g = __gcd(T[i], T[j]); if (g > 1) nt.push_back(g);
            nt.push_back(T[i] > T[j] ? T[i] - T[j] : T[j] - T[i]); }
        size_t n0 = pool.size(); for (u64 v : nt) addCand(v, -1);
        size_t nn = pool.size() - n0; tmin = 1.0 / max<size_t>(pool.size(), 1); tmax = 0.98;
        double tNew = min(0.05, 4.0 / max<size_t>(nn, 1));
        for (size_t i = n0; i < pool.size(); i++) tau[i] = tNew;
    }
    // one ant
    vector<pair<u64, Rec>> tour(int& fallbacks) {
        State st(p.lim); for (u64 s : p.starts) st.add(s, {0, 0, 0});
        vector<pair<u64, Rec>> out; uniform_real_distribution<double> U(0, 1);
        vector<u64> left(targets.begin(), targets.end()), want; unordered_set<u64> ban;
        for (size_t i = 0; i < pool.size(); i++) { if (U(rng) < tau[i]) want.push_back(pool[i]); else if (banMode && tau[i] > banMin) ban.insert(pool[i]); }
        st.ban = &ban;
        unordered_map<u64, int> failAt;      // item -> |R| when depth search last failed
        fallbacks = 0;
        auto addPlan = [&](const Plan& pl) { for (auto& [v, r] : pl.steps) if (!st.has(v)) { st.add(v, r); out.push_back({v, r}); } };
        while (!left.empty()) {
            bool done = false;
            // depth 1 for everything (cheap hash lookups): targets first, then requested scaffold
            for (int pass = 0; pass < 2 && !done; pass++) { auto& L = pass ? want : left; shuffle(L.begin(), L.end(), rng);
                for (u64 v : L) if (const Rec* r = st.inD1(v)) { st.add(v, *r); out.push_back({v, *r}); done = true; break; } }
            for (int d = 2; d <= max(depthT, depthC) && !done; d++)
                for (int pass = 0; pass < 2 && !done; pass++) { if (d > (pass ? depthC : depthT)) continue; auto& L = pass ? want : left;
                    for (u64 v : L) { auto f = failAt.find(v); if (f != failAt.end() && (int)st.vals.size() < f->second + (d == 2 ? 1 : 3)) continue;
                        Plan pl = complete(st, v, d, rng); if (pl.cost <= d) { addPlan(pl); done = true; break; } failAt[v] = st.vals.size(); } }
            if (!done) {   // fallback: reference chain of one remaining target (taboo lifted for it)
                u64 t = left[rng() % left.size()]; fallbacks++; for (u64 v : refCone[t]) ban.erase(v);
                for (u64 v : refCone[t]) if (!st.has(v)) { st.add(v, refRec[v]); out.push_back({v, refRec[v]}); }
            }
            left.erase(remove_if(left.begin(), left.end(), [&](u64 v) { return st.has(v); }), left.end());
            want.erase(remove_if(want.begin(), want.end(), [&](u64 v) { return st.has(v); }), want.end());
        }
        return prune(p, out);
    }
    void reinforce(const vector<pair<u64, Rec>>& sol) {
        unordered_set<u64> in; for (auto& [v, r] : sol) { in.insert(v); addCand(v, tmin); }
        for (size_t i = 0; i < pool.size(); i++) tau[i] = clamp((1 - rho_) * tau[i] + rho_ * (in.count(pool[i]) ? 1.0 : 0.0), tmin, tmax);
    }
};

static bool runACO(const Puzzle& p, const vector<pair<u64, Rec>>& ref, double secs, int ants, int depthT, int depthC, double rho_, double tauRef,
                   int tries, mt19937_64& rng, vector<array<int, 4>>& bestProg, int verbose, int banMode, double banMin) {
    ACO A(p, ref, rng, depthT, depthC, rho_); A.banMode = banMode; A.banMin = banMin; A.buildPool(ref, tauRef);
    int L0 = p.prog.size(), best = L0; vector<pair<u64, Rec>> gb = ref; bool improved = false;
    auto t0 = chrono::steady_clock::now(); auto el = [&] { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
    long fbs = 0; int iter = 0; map<int, int> hist;
    while (el() < secs) {
        vector<pair<u64, Rec>> ib; int ibL = INT_MAX;
        for (int a = 0; a < ants; a++) { int fb; auto sol = A.tour(fb); fbs += fb; A.tours++; hist[(int)sol.size() - L0]++;
            if ((int)sol.size() < ibL || ((int)sol.size() == ibL && rng() % 2)) { ibL = sol.size(); ib = sol; } }
        if (ibL <= best) { vector<array<int, 4>> o; A.scheds++;
            if (schedule(p, ib, o, tries, rng, &A.hint)) { A.feas++;
                if (ibL < best) { improved = true; if (verbose) cerr << "  " << p.id << " " << best << " -> " << ibL << " at " << fixed << setprecision(1) << el() << "s\n"; }
                if (ibL < best || !improved) { best = ibL; bestProg = o; gb = ib; }
                if (ibL == best) gb = ib; } }
        A.reinforce(iter++ % 3 == 2 ? ib : gb);
    }
    if (verbose) { cerr << p.id << " " << L0 << " -> " << best << "  tours " << A.tours << " pool " << A.pool.size() << " fb/tour " << fixed << setprecision(1) << (double)fbs / max(1L, A.tours)
                        << " sched " << A.feas << "/" << A.scheds << "  tour-len - ref:"; int shown = 0; for (auto& [d, c] : hist) if (shown++ < 8) cerr << " " << d << ":" << c; cerr << "\n"; }
    return !bestProg.empty();
}


// ── GROW: cut & regrow with a sharing-aware constructor, steered by pheromone ─────────────────────
// Tour: keep a random prefix of the reference program (early scaffold), then regrow:
//   1. any target one step away -> add it
//   2. a value w one step away that puts >= 2 remaining targets one step away (bitmask of targets per w) -> add w
//   3. a value w (popcount >= 3) reachable in 2 steps -> add its plan
//   4. depth-2 completion of one target (choose w by pheromone)   5. depth-3 completion   6. reference chain fallback
// mask[w] = targets t with w in inverses(t, x) for some x in R  (maintained incrementally as R grows)
struct Grow {
    const Puzzle& p; mt19937_64& rng; vector<pair<u64, Rec>> ref; unordered_map<u64, Rec> refRec; unordered_map<u64, vector<u64>> refCone;
    unordered_map<u64, double> hint, tau; double tau0 = 0.1, rho_ = 0.1, pmin = 0.1, pmax = 0.5, alpha = 1.0;
    vector<u64> T; unordered_set<u64> starts; long tours = 0, fbs = 0, deeps = 0; int deepK = 24, deepLevels = 2, deepTargets = 3;
    Grow(const Puzzle& P, const vector<pair<u64, Rec>>& R, mt19937_64& g) : p(P), rng(g), ref(R) {
        starts.insert(p.starts.begin(), p.starts.end());
        for (u64 t : p.targets) if (!starts.count(t) && find(T.begin(), T.end(), t) == T.end()) T.push_back(t);
        for (size_t i = 0; i < ref.size(); i++) { refRec[ref[i].first] = ref[i].second; hint[ref[i].first] = i; }
        for (u64 t : T) { unordered_set<u64> seen; vector<u64> st{t};
            while (!st.empty()) { u64 v = st.back(); st.pop_back(); if (starts.count(v) || seen.count(v)) continue; seen.insert(v); st.push_back(refRec[v].a); st.push_back(refRec[v].b); }
            for (auto& [v, r] : ref) if (seen.count(v)) refCone[t].push_back(v); }
    }
    double tw(u64 v) const { auto it = tau.find(v); return it == tau.end() ? tau0 : it->second; }
    vector<pair<u64, Rec>> tour() {
        State st(p.lim); for (u64 s : p.starts) st.add(s, {0, 0, 0});
        vector<pair<u64, Rec>> out; uniform_real_distribution<double> U(0, 1);
        int m = (int)(ref.size() * (pmin + (pmax - pmin) * U(rng)));
        unordered_map<u64, uint32_t> mask; uint32_t rem = 0; int nT = T.size();
        unordered_map<u64, int> tid; for (int i = 0; i < nT; i++) tid[T[i]] = i;
        auto addMask = [&](u64 x) { Inv iv[6]; for (int i = 0; i < nT; i++) if (rem >> i & 1) { int n = inverses(T[i], x, p.lim, iv);
            for (int j = 0; j < n; j++) if (!st.has(iv[j].w) && iv[j].w != T[i]) mask[iv[j].w] |= 1u << i; } };
        auto addV = [&](u64 v, Rec r) { if (st.has(v)) return; st.add(v, r); out.push_back({v, r}); auto it = tid.find(v); if (it != tid.end()) rem &= ~(1u << it->second); addMask(v); };
        for (int i = 0; i < nT; i++) rem |= 1u << i;
        for (u64 s : p.starts) addMask(s);
        for (int i = 0; i < m; i++) addV(ref[i].first, ref[i].second);
        unordered_map<u64, int> failAt;
        while (rem) {
            // 1. a target one step away
            bool done = false;
            { vector<int> ord; for (int i = 0; i < nT; i++) if (rem >> i & 1) ord.push_back(i); shuffle(ord.begin(), ord.end(), rng);
              for (int i : ord) if (const Rec* r = st.inD1(T[i])) { addV(T[i], *r); done = true; break; } }
            if (done) continue;
            // 2./4. scan helper candidates
            vector<pair<double, u64>> shared1, single1, shared2;
            for (auto& [w, mk] : mask) { uint32_t live = mk & rem; if (!live || st.has(w)) continue; int pc = __builtin_popcount(live);
                bool d1 = st.inD1(w) != nullptr;
                double wt = pow(tw(w), alpha) * pc;
                if (d1 && pc >= 2) shared1.push_back({wt, w}); else if (d1) single1.push_back({wt, w}); else if (pc >= 3) shared2.push_back({wt, w}); }
            auto pick = [&](vector<pair<double, u64>>& c) { double s = 0; for (auto& x : c) s += x.first; double r = U(rng) * s;
                for (auto& x : c) { r -= x.first; if (r <= 0) return x.second; } return c.back().second; };
            if (!shared1.empty()) { u64 w = pick(shared1); addV(w, *st.inD1(w)); continue; }
            if (!shared2.empty()) { u64 w = pick(shared2); Plan pl = complete(st, w, 2, rng); if (pl.cost <= 2) { for (auto& [v, r] : pl.steps) addV(v, r); continue; } mask.erase(w); continue; }
            if (!single1.empty()) { u64 w = pick(single1); addV(w, *st.inD1(w)); continue; }
            // 5. depth-3 completion of some target
            { vector<int> ord; for (int i = 0; i < nT; i++) if (rem >> i & 1) ord.push_back(i); shuffle(ord.begin(), ord.end(), rng);
              for (int i : ord) { auto f = failAt.find(T[i]); if (f != failAt.end() && (int)st.vals.size() < f->second + 3) continue;
                  Plan pl = complete(st, T[i], 3, rng); if (pl.cost <= 3) { for (auto& [v, r] : pl.steps) addV(v, r); done = true; break; } failAt[T[i]] = st.vals.size(); } }
            if (done) continue;
            // 6. deep completion of the target with the cheapest deep plan; 7. reference chain as last resort
            { vector<int> ord; for (int i = 0; i < nT; i++) if (rem >> i & 1) ord.push_back(i); shuffle(ord.begin(), ord.end(), rng);
              Plan bp; int bi = -1;
              if (deepK > 0) for (int q = 0; q < (int)ord.size() && q < deepTargets; q++) { Plan pl = completeDeep(st, T[ord[q]], deepK, deepLevels, rng);
                  if (pl.cost < bp.cost) { bp = pl; bi = ord[q]; } if (bp.cost <= 4) break; }
              if (bi >= 0) { deeps++; for (auto& [v, r] : bp.steps) addV(v, r); continue; }
              int i = ord[0]; fbs++; for (u64 v : refCone[T[i]]) if (!st.has(v)) addV(v, refRec[v]); }
        }
        tours++;
        return prune(p, out);
    }
    void reinforce(const vector<pair<u64, Rec>>& sol) {
        unordered_set<u64> in; for (auto& [v, r] : sol) in.insert(v);
        for (auto& [v, t] : tau) t = (1 - rho_) * t + (in.count(v) ? rho_ : 0.0);
        for (u64 v : in) if (!tau.count(v)) tau[v] = (1 - rho_) * tau0 + rho_;
        for (auto it = tau.begin(); it != tau.end();) { if (it->second < 0.01) it = tau.erase(it); else { it->second = min(it->second, 5.0); ++it; } }
    }
};

static int deepK = 24;
static bool runGrow(const Puzzle& p, const vector<pair<u64, Rec>>& ref, double secs, int ants, double rho_, double pmin, double pmax, double alpha,
                    int tries, mt19937_64& rng, vector<array<int, 4>>& bestProg, int verbose) {
    Grow G(p, ref, rng); G.rho_ = rho_; G.pmin = pmin; G.pmax = pmax; G.alpha = alpha; G.deepK = deepK;
    int L0 = p.prog.size(), best = L0; vector<pair<u64, Rec>> gb = ref; bool improved = false; long scheds = 0, feas = 0;
    auto t0 = chrono::steady_clock::now(); auto el = [&] { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
    map<int, long> hist; int iter = 0;
    while (el() < secs) {
        vector<pair<u64, Rec>> ib; int ibL = INT_MAX;
        for (int a = 0; a < ants && el() < secs; a++) { auto sol = G.tour(); hist[(int)sol.size() - L0]++;
            if ((int)sol.size() < ibL || ((int)sol.size() == ibL && rng() % 2)) { ibL = sol.size(); ib = sol; } }
        if (ibL <= best) { vector<array<int, 4>> o; scheds++;
            if (schedule(p, ib, o, tries, rng, &G.hint)) { feas++;
                if (ibL < best && verbose) cerr << "  " << p.id << " " << best << " -> " << ibL << " at " << fixed << setprecision(1) << el() << "s\n";
                if (ibL < best || !improved) { improved |= ibL < best; best = ibL; bestProg = o; gb = ib; } } }
        G.reinforce(iter++ % 3 == 2 ? ib : gb);
    }
    if (verbose) { cerr << p.id << " " << L0 << " -> " << best << "  tours " << G.tours << " fb/tour " << fixed << setprecision(1) << (double)G.fbs / max(1L, G.tours) << " deep/tour " << (double)G.deeps / max(1L, G.tours)
                        << " sched " << feas << "/" << scheds << "  tour-len - ref:"; int shown = 0; for (auto& [d, c] : hist) if (shown++ < 10) cerr << " " << d << ":" << c; cerr << "\n"; }
    return !bestProg.empty();
}

int main(int argc, char** argv) {
    string mode = "recomplete"; int depth = 3, iters = 20, tries = 64; u64 seed = 1; int verbose = 0;
    double secs = 30, rho_ = 0.1, tauRef = 0.95, banMin = 0.0, pmin = 0.1, pmax = 0.5, alpha = 1.0; int ants = 8, cdepth = 2, banMode = 1;
    for (int i = 1; i < argc; i++) { string a = argv[i];
        if (a == "--mode") mode = argv[++i]; else if (a == "--depth") depth = atoi(argv[++i]); else if (a == "--iters") iters = atoi(argv[++i]);
        else if (a == "--seed") seed = atoll(argv[++i]); else if (a == "--tries") tries = atoi(argv[++i]); else if (a == "--verbose") verbose = 1;
        else if (a == "--time") secs = atof(argv[++i]); else if (a == "--ants") ants = atoi(argv[++i]); else if (a == "--rho") rho_ = atof(argv[++i]);
        else if (a == "--tauref") tauRef = atof(argv[++i]); else if (a == "--cdepth") cdepth = atoi(argv[++i]);
        else if (a == "--pmin") pmin = atof(argv[++i]); else if (a == "--pmax") pmax = atof(argv[++i]); else if (a == "--alpha") alpha = atof(argv[++i]);
        else if (a == "--ban") banMode = atoi(argv[++i]); else if (a == "--deepk") deepK = atoi(argv[++i]); else if (a == "--banmin") banMin = atof(argv[++i]); }
    ios::sync_with_stdio(false);
    Puzzle p;
    while (readPuzzle(cin, p)) {
        mt19937_64 rng(seed * 0x9E3779B97F4A7C15ULL ^ hash<string>{}(p.id));
        auto prog = prune(p, recipesOf(p)); int L0 = p.prog.size();
        unordered_map<u64, double> hint; { auto all = recipesOf(p); for (size_t i = 0; i < all.size(); i++) hint[all[i].first] = i; }
        if (mode == "aco" || mode == "grow") {
            vector<array<int, 4>> bp;
            bool ok = mode == "aco" ? runACO(p, prog, secs, ants, depth, cdepth, rho_, tauRef, tries, rng, bp, verbose, banMode, banMin)
                                    : runGrow(p, prog, secs, ants, rho_, pmin, pmax, alpha, tries, rng, bp, verbose);
            if (ok && (int)bp.size() <= L0) {
                cout << ((int)bp.size() < L0 ? "R " : "V ") << p.id << " " << L0 << " " << bp.size() << "\n";
                for (auto& x : bp) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
                cout.flush(); }
            continue;
        }
        vector<array<int, 4>> best; int bestLen = L0, nfb = 0, nsched = 0, nfeas = 0;
        auto t0 = chrono::steady_clock::now();
        for (int it = 0; it < iters; it++) {
            int fb = 0; auto nodes = mode == "resched" ? prog : recomplete(p, prog, depth, rng, fb); nfb += fb;
            if ((int)nodes.size() > bestLen) continue;
            vector<array<int, 4>> o; nsched++;
            if (schedule(p, nodes, o, tries, rng, &hint)) { nfeas++; if ((int)o.size() < bestLen || best.empty()) { bestLen = o.size(); best = o; } }
        }
        double dt = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        if (verbose) cerr << p.id << " " << L0 << " -> " << (best.empty() ? L0 : bestLen) << "  fallbacks/iter " << (double)nfb / iters << " sched " << nfeas << "/" << nsched << " " << fixed << setprecision(2) << dt << "s\n";
        if (!best.empty() && bestLen <= L0) {
            cout << (bestLen < L0 ? "R " : "V ") << p.id << " " << L0 << " " << bestLen << "\n";
            for (auto& x : best) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            cout.flush();
        }
    }
}

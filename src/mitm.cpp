// mitm: exact minimum tree-expression size of a target over a fixed value pool.
//
// Input (stdin), one job per line:
//   J limit npool p1 .. pn ntargets t1 .. tm K
// Output, per target:
//   T t k  op a b c ... (k = min ops <= K, or K+1 if none; then the steps "op a b result" bottom-up)
//
// Levels: L0 = pool, L1 = one op over L0, L2 = one op between L1 and L0 (all 2-op trees), stored exactly
// with recipes; values reachable in <= 3 ops are kept in a 2^32-bit hashed bitset (false positives are
// re-checked exactly). solve(t, k) splits t = A op B with cost(A) = a <= (k-1)/2 enumerated, and B
// found recursively with budget k-1-a.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
typedef __int128 i128;

static u64 LIM;

struct Rec { u64 v; u64 a, b; signed char op, cost; };
struct Table {  // open addressing
    vector<Rec> t; u64 mask = 0; size_t n = 0;
    void init(size_t cap) { size_t s = 1; while (s < cap * 2) s <<= 1; t.assign(s, Rec{0, 0, 0, 0, 0}); mask = s - 1; n = 0; }
    static u64 h(u64 x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
    const Rec* get(u64 v) const { for (u64 i = h(v) & mask;; i = (i + 1) & mask) { if (t[i].v == v) return &t[i]; if (t[i].v == 0) return nullptr; } }
    bool put(u64 v, char op, u64 a, u64 b, char cost) {
        if (n * 10 > t.size() * 7) return false;   // keep load < 0.7 (never loop on a full table)
        for (u64 i = h(v) & mask;; i = (i + 1) & mask) {
            if (t[i].v == v) return false;
            if (t[i].v == 0) { t[i] = Rec{v, a, b, op, cost}; n++; return true; }
        }
    }
};

static Table TB;
static vector<u64> LV[16];
static vector<u64> bits3;  // 2^32 bits
static inline u64 bh(u64 v) { return Table::h(v * 0x9E3779B97F4A7C15ULL + 7) >> 32; }
static inline void bset(u64 v) { u64 k = bh(v); bits3[k >> 6] |= 1ULL << (k & 63); }
static inline bool btest(u64 v) { u64 k = bh(v); return bits3[k >> 6] >> (k & 63) & 1; }

static inline bool app(char op, u64 a, u64 b, u64& r) {
    switch (op) {
        case '+': r = a + b; return r <= LIM;
        case '-': if (a <= b) return false; r = a - b; return true;
        case '*': { i128 p = (i128)a * b; if (p > LIM) return false; r = (u64)p; return true; }
        default: if (b == 0 || a % b) return false; r = a / b; return r >= 1;
    }
}
static const char OPS[4] = {'+', '-', '*', '/'};

struct Inv { char op; u64 b; bool aLeft; };  // t = a op b (aLeft) or t = b op a
static inline int inverses(u64 t, u64 a, Inv* out) {
    int n = 0;
    if (t > a) out[n++] = {'+', t - a, true};              // a + b = t
    if ((i128)t + a <= LIM) out[n++] = {'-', t + a, false};  // b - a = t
    if (a > t) out[n++] = {'-', a - t, true};              // a - b = t
    if (t % a == 0) out[n++] = {'*', t / a, true};          // a * b = t
    if ((i128)t * a <= LIM) out[n++] = {'/', t * a, false};  // b / a = t
    if (a % t == 0 && a / t >= 1) out[n++] = {'/', a / t, true};  // a / b = t
    return n;
}

static int ML = 2;   // highest exactly stored level (values of cost <= ML are in TB); level ML+1 is in the bitset
static void build(const vector<u64>& pool) {
    size_t n = pool.size(); TB.init(max<size_t>(8'000'000, n * n * n * 20));
    for (auto& L : LV) L.clear();
    for (u64 v : pool) if (TB.put(v, 0, 0, 0, 0)) LV[0].push_back(v);
    auto add = [&](int lvl, u64 a, u64 b) {
        for (char op : OPS) { u64 r; if (app(op, a, b, r) && r >= 1 && TB.put(r, op, a, b, lvl)) LV[lvl].push_back(r); }
    };
    auto est = [&](int l) { double e = 0; for (int i = 0; i <= (l - 1) / 2; i++) e += 8.0 * LV[i].size() * LV[l - 1 - i].size(); return e; };
    ML = 0;
    for (int l = 1; l < 12; l++) {
        if (l > 2 && est(l) > 3e6) break;           // always levels 1, 2; deeper only while small (tiny pools)
        for (int i = 0; i <= (l - 1) / 2; i++) { int j = l - 1 - i;
            for (u64 x : LV[i]) for (u64 y : LV[j]) { add(l, x, y); if (i != j) add(l, y, x); } }
        ML = l;
    }
    bits3.assign((1ULL << 32) / 64, 0);
    for (int l = 0; l <= ML; l++) for (u64 v : LV[l]) bset(v);
    auto addb = [&](u64 x, u64 y) { for (char op : OPS) { u64 r; if (app(op, x, y, r) && r >= 1) bset(r); } };
    for (int i = 0; i <= ML / 2; i++) { int j = ML - i;
        for (u64 x : LV[i]) for (u64 y : LV[j]) { addb(x, y); if (i != j) addb(y, x); } }
}

struct Step { char op; u64 a, b, r; };
static void emitTable(u64 v, vector<Step>& out) {
    const Rec* r = TB.get(v);
    if (r->cost == 0) return;
    emitTable(r->a, out); emitTable(r->b, out);
    out.push_back({r->op, r->a, r->b, v});
}

static long long work;
static bool solve(u64 t, int k, vector<Step>* out) {
    if (t < 1 || t > LIM) return false;
    if (const Rec* r = TB.get(t); r && r->cost <= k) { if (out) emitTable(t, *out); return true; }
    if (k <= ML) return false;
    if (k == ML + 1 && !btest(t)) return false;
    Inv iv[6];
    for (int a = 0; a <= min((k - 1) / 2, ML); a++)
        for (u64 A : LV[a]) {
            int n = inverses(t, A, iv); work += n;
            for (int i = 0; i < n; i++) {
                u64 B = iv[i].b;
                if (!solve(B, k - 1 - a, nullptr)) continue;
                if (out) {
                    emitTable(A, *out); solve(B, k - 1 - a, out);
                    if (iv[i].aLeft) out->push_back({iv[i].op, A, B, t}); else out->push_back({iv[i].op, B, A, t});
                }
                return true;
            }
        }
    return false;
}

// ── pairs mode: collisions between depth-3 backward clouds ────────────────────────────────────────
// cloud(t) = { m : t = m op X, X in L<=2 } with private cost c(X)+1. Values m in >= 2 clouds serve several targets;
// their own cost is found exactly (<= K). Report per-target cost (c(m) + sum private) / k for the best groups.
static void pairsMode(const vector<u64>& tg, int K, int topn) {
    struct E { u64 m; unsigned t; unsigned char c; };
    vector<E> all; all.reserve(tg.size() * 6'000'000ULL);
    Inv iv[6];
    for (unsigned ti = 0; ti < tg.size(); ti++) {
        u64 t = tg[ti];
        for (int a = 0; a <= 2; a++) for (u64 X : LV[a]) {
            int n = inverses(t, X, iv);
            for (int i = 0; i < n; i++) { u64 m = iv[i].b; if (m < 1 || m > LIM || m == t) continue;
                if (const Rec* r = TB.get(m); r) continue;   // m already cheap (<= 2): not a new shared value
                all.push_back({m, ti, (unsigned char)(a + 1)}); }
        }
    }
    sort(all.begin(), all.end(), [](const E& x, const E& y) { return x.m != y.m ? x.m < y.m : (x.t != y.t ? x.t < y.t : x.c < y.c); });
    struct G { u64 m; vector<pair<unsigned, int>> ts; };
    vector<G> groups; long long nmulti[8] = {0};
    for (size_t i = 0; i < all.size();) {
        size_t j = i; G g{all[i].m, {}};
        while (j < all.size() && all[j].m == all[i].m) { if (g.ts.empty() || g.ts.back().first != all[j].t) g.ts.push_back({all[j].t, all[j].c}); j++; }
        if (g.ts.size() >= 2) { nmulti[min<size_t>(g.ts.size(), 7)]++; groups.push_back(move(g)); }
        i = j;
    }
    cerr << "cloud entries " << all.size() << "  multi-target values:"; for (int k = 2; k < 8; k++) cerr << " k" << k << "=" << nmulti[k]; cerr << "\n";
    vector<E>().swap(all);
    // most targets first, then smallest private sum
    sort(groups.begin(), groups.end(), [](const G& a, const G& b) {
        if (a.ts.size() != b.ts.size()) return a.ts.size() > b.ts.size();
        int sa = 0, sb = 0; for (auto& x : a.ts) sa += x.second; for (auto& x : b.ts) sb += x.second; return sa < sb; });
    long long cnt[16] = {0}; int shown = 0;
    for (size_t gi = 0; gi < groups.size() && (int)gi < topn; gi++) {
        auto& g = groups[gi]; int cm = K + 1;
        for (int k = 3; k <= K; k++) if (solve(g.m, k, nullptr)) { cm = k; break; }
        int ps = 0; for (auto& x : g.ts) ps += x.second;
        double per = double(cm + ps) / g.ts.size();
        cnt[min(15, (int)(per * 2))]++;
        if (shown < 12 && cm <= K) { shown++; cout << "G m=" << g.m << " k=" << g.ts.size() << " c(m)=" << cm << " priv=" << ps << " per=" << per << "\n"; }
    }
    cout << "per-target cost histogram (half-units, among top " << topn << " groups):"; for (int i = 0; i < 16; i++) if (cnt[i]) cout << " " << i / 2.0 << ":" << cnt[i]; cout << "\n";
}

// ── enum mode: many cheapest trees per target (for joint selection) ───────────────────────────────
static long long WB = 300'000'000;   // enum mode: work budget per target (solve() steps)
static void enumerate(u64 t, int k, vector<vector<Step>>& out, size_t cap) {
    // all split trees of cost <= k (not only the stored one): t = A op B, A taken from level a (one stored tree),
    // B enumerated recursively. Duplicates (same value set) are removed by the caller.
    if (out.size() >= cap || t < 1 || t > LIM || k < 0) return;
    const Rec* r = TB.get(t);
    if (r && r->cost == 0) { out.push_back({}); return; }
    if (!(r && r->cost <= k)) { if (k <= ML || (k == ML + 1 && !btest(t))) return; }
    if (k == 0) return;
    Inv iv[6];
    for (int a = 0; a <= min((k - 1) / 2, ML); a++)
        for (u64 A : LV[a]) {
            if (work > WB) return;
            int n = inverses(t, A, iv); work += n;
            for (int i = 0; i < n; i++) {
                u64 B = iv[i].b; if (B == t) continue;
                int kb = k - 1 - a;
                const Rec* rb = TB.get(B);
                if (!(rb && rb->cost <= kb) && !solve(B, kb, nullptr)) continue;
                vector<vector<Step>> sub; enumerate(B, kb, sub, max<size_t>(1, min<size_t>(8, cap - out.size())));
                for (auto& sb : sub) {
                    vector<Step> o; emitTable(A, o); o.insert(o.end(), sb.begin(), sb.end());
                    if (iv[i].aLeft) o.push_back({iv[i].op, A, B, t}); else o.push_back({iv[i].op, B, A, t});
                    out.push_back(move(o)); if (out.size() >= cap) return;
                }
            }
        }
}

int main(int argc, char** argv) {
    bool pairs = argc > 1 && string(argv[1]) == "pairs"; int topn = argc > 2 ? atoi(argv[2]) : 2000;
    ios::sync_with_stdio(false);
    string tag;
    while (cin >> tag) {
        size_t np, nt; int K;
        cin >> LIM >> np; vector<u64> pool(np); for (auto& v : pool) cin >> v;
        cin >> nt; vector<u64> tg(nt); for (auto& v : tg) cin >> v; cin >> K;
        auto t0 = chrono::steady_clock::now();
        build(pool);
        double tb = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        cerr << "pool " << np << " levels " << ML << " L1 " << LV[1].size() << " L2 " << LV[2].size() << " Ltop " << LV[ML].size() << " build " << tb << "s\n";
        if (pairs) { pairsMode(tg, K, topn); continue; }
        if (argc > 1 && string(argv[1]) == "enum") {
            int slack = argc > 3 ? atoi(argv[3]) : 1; mt19937_64 rg(12345);
            if (argc > 4) WB = atoll(argv[4]);
            for (int l = 0; l < 3; l++) shuffle(LV[l].begin(), LV[l].end(), rg);
            for (u64 t : tg) {
                int c = K + 1; for (int k = 0; k <= K; k++) if (solve(t, k, nullptr)) { c = k; break; }
                vector<vector<Step>> opts;
                work = 0;
                if (c <= K) for (int k = c; k <= min(K, c + slack); k++) { enumerate(t, k, opts, (size_t)topn * (k - c + 1)); }
                cout << "O " << t << " " << c << " " << opts.size() << "\n";
                for (auto& o : opts) { for (auto& st : o) cout << st.r << " " << st.op << " " << st.a << " " << st.b << " ; "; cout << "\n"; }
            }
            continue;
        }
        for (u64 t : tg) {
            int best = K + 1; vector<Step> steps; work = 0;
            for (int k = 0; k <= K; k++) if (solve(t, k, nullptr)) { best = k; solve(t, k, &steps); break; }
            cout << "T " << t << " " << best;
            for (auto& s : steps) cout << " " << s.op << " " << s.a << " " << s.b << " " << s.r;
            cout << "\n" << flush;
        }
    }
}

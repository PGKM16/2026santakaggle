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
        for (u64 i = h(v) & mask;; i = (i + 1) & mask) {
            if (t[i].v == v) return false;
            if (t[i].v == 0) { t[i] = Rec{v, a, b, op, cost}; n++; return true; }
        }
    }
};

static Table TB;
static vector<u64> LV[3];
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

static void build(const vector<u64>& pool) {
    TB.init(4'000'000);
    for (int l = 0; l < 3; l++) LV[l].clear();
    for (u64 v : pool) if (TB.put(v, 0, 0, 0, 0)) LV[0].push_back(v);
    auto add = [&](int lvl, u64 a, u64 b) {
        for (char op : OPS) { u64 r; if (app(op, a, b, r) && r >= 1 && TB.put(r, op, a, b, lvl)) LV[lvl].push_back(r); }
    };
    for (u64 a : LV[0]) for (u64 b : LV[0]) add(1, a, b);
    for (u64 a : LV[1]) for (u64 b : LV[0]) { add(2, a, b); add(2, b, a); }
    bits3.assign((1ULL << 32) / 64, 0);
    for (int l = 0; l < 3; l++) for (u64 v : LV[l]) bset(v);
    auto add3 = [&](u64 a, u64 b) { for (char op : OPS) { u64 r; if (app(op, a, b, r) && r >= 1) bset(r); } };
    for (u64 a : LV[2]) for (u64 b : LV[0]) { add3(a, b); add3(b, a); }
    for (u64 a : LV[1]) for (u64 b : LV[1]) add3(a, b);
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
    if (k <= 2) return false;
    if (k == 3 && !btest(t)) return false;
    Inv iv[6];
    for (int a = 0; a <= (k - 1) / 2; a++)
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

int main() {
    ios::sync_with_stdio(false);
    string tag;
    while (cin >> tag) {
        size_t np, nt; int K;
        cin >> LIM >> np; vector<u64> pool(np); for (auto& v : pool) cin >> v;
        cin >> nt; vector<u64> tg(nt); for (auto& v : tg) cin >> v; cin >> K;
        auto t0 = chrono::steady_clock::now();
        build(pool);
        double tb = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        cerr << "pool " << np << " L1 " << LV[1].size() << " L2 " << LV[2].size() << " build " << tb << "s\n";
        for (u64 t : tg) {
            int best = K + 1; vector<Step> steps; work = 0;
            for (int k = 0; k <= K; k++) if (solve(t, k, nullptr)) { best = k; solve(t, k, &steps); break; }
            cout << "T " << t << " " << best;
            for (auto& s : steps) cout << " " << s.op << " " << s.a << " " << s.b << " " << s.r;
            cout << "\n" << flush;
        }
    }
}

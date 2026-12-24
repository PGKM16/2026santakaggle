// fresh optimizer: ruin & recreate over a shared value pool (see docs/FRESH_DESIGN.md)
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
typedef unsigned int u32;
typedef __uint128_t u128;

static u64 LIM;
static mt19937_64 rng(1);
static inline double urand() { return (rng() >> 11) * (1.0 / 9007199254740992.0); }

static const char OPC[4] = {'+', '-', '*', '/'};
static inline bool app(int op, u64 a, u64 b, u64 &r) {
  switch (op) {
    case 0: r = a + b; return r <= LIM;
    case 1: if (a <= b) return false; r = a - b; return true;
    case 2: { u128 m = (u128)a * b; if (m > LIM) return false; r = (u64)m; return true; }
    default: if (a % b) return false; r = a / b; return true;
  }
}

struct Nd { u64 v, a, b; int op; };

// ---------------- hash map value -> payload ----------------
struct HMap {
  vector<u64> k; vector<u32> v; u64 mask = 0; int shift = 64; size_t n = 0;
  void init(size_t cap) {
    size_t c = 16; int s = 4; while (c < cap * 2) c <<= 1, s++;
    if (k.size() != c) { k.assign(c, 0); v.assign(c, 0); } else fill(k.begin(), k.end(), 0);
    mask = c - 1; shift = 64 - s; n = 0;
  }
  inline size_t h(u64 x) const { return (x * 0x9E3779B97F4A7C15ULL) >> shift; }
  inline const u32 *find(u64 x) const {
    size_t i = h(x);
    while (k[i]) { if (k[i] == x) return &v[i]; i = (i + 1) & mask; }
    return nullptr;
  }
  inline bool ins(u64 x, u32 val) {
    size_t i = h(x);
    while (k[i]) { if (k[i] == x) return false; i = (i + 1) & mask; }
    k[i] = x; v[i] = val; n++; return true;
  }
};

// payload: bit31 = cost1 (derived from P[i] op P[j]); bits 28-29 op; i: bits 14..27, j: 0..13
static inline u32 pk(int op, int i, int j) { return (1u << 31) | ((u32)op << 28) | ((u32)i << 14) | (u32)j; }

static void radixSort(vector<u64> &a) {
  static vector<u64> b; b.resize(a.size());
  for (int sh = 0; sh < 64; sh += 16) {
    static vector<u32> c; c.assign(65537, 0);
    for (u64 x : a) c[((x >> sh) & 65535) + 1]++;
    for (int i = 0; i < 65536; i++) c[i + 1] += c[i];
    for (u64 x : a) b[c[(x >> sh) & 65535]++] = x;
    a.swap(b);
  }
}

struct Pool {
  vector<u64> P;          // pool values (cost 0)
  HMap M;                 // P (cost 0) and all P op P (cost 1)
  vector<u64> D1;         // keys with cost 1 (in insertion order)
  vector<u64> sortedAll;  // sorted keys of M at last rebuild
  unordered_set<u64> banned;
  void addPairs(int i, int j) {
    u64 a = P[i], b = P[j], r;
    for (int op = 0; op < 4; op++) {
      if (app(op, a, b, r) && !banned.count(r) && M.ins(r, pk(op, i, j))) D1.push_back(r);
      if (i != j && op != 0 && op != 2 && app(op, b, a, r) && !banned.count(r) && M.ins(r, pk(op, j, i))) D1.push_back(r);
    }
  }
  void rebuild(const vector<u64> &vals) {
    P.clear(); D1.clear();
    size_t N = vals.size();
    M.init(N * N * 2 + 1024);
    for (u64 x : vals) if (M.ins(x, 0)) P.push_back(x);
    for (int i = 0; i < (int)P.size(); i++)
      for (int j = 0; j <= i; j++) addPairs(i, j);
    sortedAll = P; sortedAll.insert(sortedAll.end(), D1.begin(), D1.end());
    radixSort(sortedAll);
  }
  // add a value to P (incremental)
  void add(u64 x) {
    const u32 *p = M.find(x);
    if (p && !(*p >> 31)) return;
    if (M.n * 2 + 4 * P.size() + 64 > M.k.size()) {  // grow
      vector<u64> vals = P; vals.push_back(x); rebuild(vals); return;
    }
    if (p) {  // was cost-1 entry: make it cost 0
      size_t i = M.h(x); while (M.k[i] != x) i = (i + 1) & M.mask; M.v[i] = 0;
    } else M.ins(x, 0);
    P.push_back(x);
    int n = P.size() - 1;
    for (int j = 0; j <= n; j++) addPairs(n, j);
  }
  inline int cost(u64 x) const {  // 0,1 or 9
    const u32 *p = M.find(x);
    if (!p) return 9;
    return (*p >> 31) ? 1 : 0;
  }
  inline void emit(u64 x, vector<Nd> &plan) const {
    const u32 *p = M.find(x);
    if (!p || !(*p >> 31)) return;
    u32 v = *p; int op = (v >> 28) & 3, i = (v >> 14) & 16383, j = v & 16383;
    plan.push_back({x, P[i], P[j], op});
  }
};

// x such that x op c = T or c op x = T; returns false if not possible
static inline bool inv(u64 T, u64 c, int k, u64 &x, Nd &nd) {
  switch (k) {
    case 0: if (T <= c) return false; x = T - c; nd = {T, x, c, 0}; return true;          // x + c
    case 1: x = T + c; if (x > LIM) return false; nd = {T, x, c, 1}; return true;          // x - c
    case 2: if (c <= T) return false; x = c - T; nd = {T, c, x, 1}; return true;           // c - x
    case 3: if (T % c) return false; x = T / c; nd = {T, x, c, 2}; return true;            // x * c
    case 4: { u128 m = (u128)T * c; if (m > LIM) return false; x = (u64)m; nd = {T, x, c, 3}; return true; }  // x / c
    default: if (c % T) return false; x = c / T; nd = {T, c, x, 3}; return true;           // c / x
  }
}

static vector<u64> STARTS, TARGETS;
// guaranteed construction: Horner base 2 from 1 (1 = s/s)
static int binaryBuild(u64 t, Pool &pl, vector<Nd> &plan) {
  size_t n0 = plan.size();
  if (pl.cost(1) != 0) plan.push_back({1, STARTS[0], STARTS[0], 3});
  if (t == 1) return plan.size() - n0;
  int hb = 63 - __builtin_clzll(t);
  u64 x = 1;
  for (int b = hb - 1; b >= 0; b--) {
    if (x * 2 != t || true) plan.push_back({x * 2, x, x, 0});
    x *= 2;
    if (t >> b & 1) { plan.push_back({x + 1, x, 1, 0}); x++; }
  }
  // count only nodes not already in pool
  int c = 0; unordered_set<u64> seen;
  for (size_t i = n0; i < plan.size(); i++) if (pl.cost(plan[i].v) != 0 && seen.insert(plan[i].v).second) c++;
  return c;
}

struct Solver {
  Pool &pl;
  double BITS = 10.0;
  int K0 = 6, K1 = 3, K2 = 2;
  bool horD1 = true;
  long calls = 0, BUD = 300;
  int HD = 0; u64 HSMALL = 1 << 16; int PWN = 3, PWD = 0;
  Solver(Pool &p) : pl(p) {}

  // exact search up to 2 new nodes; returns cost or 9
  int exact2(u64 T, vector<Nd> &plan) {
    int c = pl.cost(T);
    if (c == 0) return 0;
    if (c == 1) { pl.emit(T, plan); return 1; }
    Nd nd; u64 x;
    for (u64 cv : pl.P)
      for (int k = 0; k < 6; k++) {
        if (!inv(T, cv, k, x, nd)) continue;
        if (pl.cost(x) == 1) { pl.emit(x, plan); plan.push_back(nd); return 2; }
      }
    return 9;
  }
  // exact with 3 nodes of the form d1 op d2
  int exact3(u64 T, vector<Nd> &plan) {
    for (u64 d : pl.D1) {
      u64 x;
      if (d < T) { x = T - d; if (pl.cost(x) == 1) { pl.emit(d, plan); pl.emit(x, plan); plan.push_back({T, d, x, 0}); return 3; }
                   if (T % d == 0) { x = T / d; if (pl.cost(x) == 1) { pl.emit(d, plan); pl.emit(x, plan); plan.push_back({T, d, x, 2}); return 3; } } }
      else if (d > T) { x = d - T; if (pl.cost(x) == 1) { pl.emit(d, plan); pl.emit(x, plan); plan.push_back({T, d, x, 1}); return 3; } }
      x = T + d;
      if (x <= LIM && pl.cost(x) == 1) { pl.emit(x, plan); pl.emit(d, plan); plan.push_back({T, x, d, 1}); return 3; }
      u128 m = (u128)T * d;
      if (m <= LIM && pl.cost((u64)m) == 1) { pl.emit((u64)m, plan); pl.emit(d, plan); plan.push_back({T, (u64)m, d, 3}); return 3; }
    }
    return 9;
  }
  inline double est(u64 x) const { int c = pl.cost(x); if (c < 9) return c; return 1.0 + log2((double)x) / BITS; }

  struct Cand { double score; int base; u64 sub; int kind; u64 A, r; u64 sub2 = 0; };
  long budget = 0;
  // kind 0: T = A*sub + r (r may be 0); 1: T = A*sub - r; 2: T = A + sub; 3: T = A - sub; 4: T = sub*?...

  int solve(u64 T, int ub, int depth, vector<Nd> &plan) {
    calls++;
    if (ub <= 0 || --budget < 0) return 99;
    vector<Nd> p2;
    int c = exact2(T, p2);
    if (c < ub && c <= 2) { plan.insert(plan.end(), p2.begin(), p2.end()); return c; }
    if (ub <= 3) return 99;
    if (depth == 0) {
      p2.clear();
      if (exact3(T, p2) == 3) { plan.insert(plan.end(), p2.begin(), p2.end()); return 3; }
    }
    int K = depth == 0 ? K0 : depth == 1 ? K1 : depth == 2 ? K2 : 1;
    vector<Cand> cs; cs.reserve(64);
    auto consider = [&](Cand c) {
      if (c.base + 1 >= ub || c.sub2 >= T || c.sub == 0) return;
      if (c.kind == 6) { c.score = c.base; goto add; }
      if (c.kind >= 2 ? c.sub * 2 > T : c.sub >= T) return;
      c.score = c.base + est(c.sub) + (c.sub2 ? est(c.sub2) + 0.5 : 0);
      add:
      if ((int)cs.size() < K * 4) { cs.push_back(c); push_heap(cs.begin(), cs.end(), [](const Cand &a, const Cand &b) { return a.score < b.score; }); }
      else if (c.score < cs.front().score) {
        pop_heap(cs.begin(), cs.end(), [](const Cand &a, const Cand &b) { return a.score < b.score; });
        cs.back() = c; push_heap(cs.begin(), cs.end(), [](const Cand &a, const Cand &b) { return a.score < b.score; });
      }
    };
    auto horner = [&](u64 A, int cA) {
      if (A < 2 || A >= T) return;
      u64 q = T / A, r = T % A;
      if (r == 0) { consider({0, cA + 1, q, 0, A, 0}); return; }
      int cr = pl.cost(r);
      if (cr < 9) consider({0, cA + cr + 2, q, 0, A, r});
      else consider({0, cA + 2, q, 0, A, r, r});
      u64 r2 = A - r;
      int cr2 = pl.cost(r2);
      if (cr2 < 9 && (u128)A * (q + 1) <= LIM) consider({0, cA + cr2 + 2, q + 1, 1, A, r2});
    };
    {
      u64 lim = depth <= HD ? T : min(T, (u64)HSMALL);
      for (u64 A : pl.sortedAll) { if (A >= lim) break; horner(A, pl.cost(A)); }
      for (u64 A : pl.P) if (A >= lim || depth > HD) horner(A, 0);
    }
    // product window: T = A*B +- r with A in P (or D1 at depth 0), B cheap near T/A
    {
      auto &SA = pl.sortedAll;
      auto pw = [&](u64 A, int cA) {
        if (A < 2 || A > T) return;
        u64 q = T / A;
        size_t pos = lower_bound(SA.begin(), SA.end(), q) - SA.begin();
        for (int d = -PWN; d < PWN; d++) {
          long long pp = (long long)pos + d; if (pp < 0 || pp >= (long long)SA.size()) continue;
          u64 B = SA[pp]; if (B < 2) continue;
          u128 m = (u128)A * B; if (m > LIM) continue;
          int cB = pl.cost(B); if (cB >= 9) continue;
          u64 mm = (u64)m;
          if (mm == T) { consider({0, cA + cB + 1, 1, 6, A, B}); continue; }
          if (mm < T) { u64 r = T - mm; int cr = pl.cost(r); if (cr < 9) consider({0, cA + cB + cr + 2, 1, 6, A, B}); else consider({0, cA + cB + 2, r, 7, A, B}); }
          else { u64 r = mm - T; int cr = pl.cost(r); if (cr < 9) consider({0, cA + cB + cr + 2, 1, 6, A, B}); else consider({0, cA + cB + 2, r, 8, A, B}); }
        }
      };
      for (u64 A : pl.P) pw(A, 0);
      if (depth <= PWD) for (u64 A : pl.D1) pw(A, 1);
    }
    // near splits
    {
      auto &S = pl.sortedAll;
      size_t pos = lower_bound(S.begin(), S.end(), T) - S.begin();
      for (int d = 1; d <= 3; d++) {
        if (pos >= (size_t)d) { u64 y = S[pos - d]; int cy = pl.cost(y); if (cy < 9) consider({0, cy + 1, T - y, 2, y, 0}); }
        if (pos + d - 1 < S.size() && S[pos + d - 1] > T) { u64 y = S[pos + d - 1]; int cy = pl.cost(y); if (cy < 9) consider({0, cy + 1, y - T, 3, y, 0}); }
      }
      for (int d = 1; d <= 2; d++) {
        size_t pp = lower_bound(pl.P.begin(), pl.P.end(), T) - pl.P.begin(); (void)pp;
      }
    }
    sort(cs.begin(), cs.end(), [](const Cand &a, const Cand &b) { return a.score < b.score; });
    if (getenv("DBG2") && calls < 60) { fprintf(stderr, "%*sT=%llu ub=%d nc=%zu", depth*2, "", T, ub, cs.size()); if (cs.size()) fprintf(stderr, " best k%d A=%llu sub=%llu sub2=%llu base=%d", cs[0].kind, cs[0].A, cs[0].sub, cs[0].sub2, cs[0].base); fprintf(stderr, "\n"); }
    int best = 99; vector<Nd> bestPlan;
    int tried = 0;
    for (auto &cd : cs) {
      if (tried >= K) break;
      if (cd.base + 1 >= ub) continue;
      tried++;
      vector<Nd> sp;
      int sc = cd.kind == 6 ? 0 : solve(cd.sub, ub - cd.base, depth + 1, sp);
      if (sc >= 99) continue;
      if (cd.sub2) { int s2 = solve(cd.sub2, ub - cd.base - sc, depth + 1, sp); if (s2 >= 99) continue; sc += s2; }
      int tot = sc + cd.base;
      if (tot < ub) {
        ub = tot; best = tot;
        // assemble
        bestPlan = sp;
        switch (cd.kind) {
          case 0:
            if (cd.r == 0) { pl.emit(cd.A, bestPlan); bestPlan.push_back({T, cd.A, cd.sub, 2}); }
            else { pl.emit(cd.A, bestPlan); u64 m = cd.A * cd.sub; bestPlan.push_back({m, cd.A, cd.sub, 2}); pl.emit(cd.r, bestPlan); bestPlan.push_back({T, m, cd.r, 0}); }
            break;
          case 1: { pl.emit(cd.A, bestPlan); u64 m = cd.A * cd.sub; bestPlan.push_back({m, cd.A, cd.sub, 2}); pl.emit(cd.r, bestPlan); bestPlan.push_back({T, m, cd.r, 1}); break; }
          case 2: pl.emit(cd.A, bestPlan); bestPlan.push_back({T, cd.A, cd.sub, 0}); break;
          case 6: case 7: case 8: {
            u64 A = cd.A, B = cd.r, m = A * B;
            pl.emit(A, bestPlan); pl.emit(B, bestPlan);
            if (m == T) { bestPlan.push_back({T, A, B, 2}); break; }
            bestPlan.push_back({m, A, B, 2});
            u64 r = m < T ? T - m : m - T;
            if (cd.kind == 6) pl.emit(r, bestPlan);
            bestPlan.push_back(m < T ? Nd{T, m, r, 0} : Nd{T, m, r, 1});
            break; }
          case 3: pl.emit(cd.A, bestPlan); bestPlan.push_back({T, cd.A, cd.sub, 1}); break;
        }
      }
    }
    if (best >= 99 && T < (1ULL << 24)) {
      vector<Nd> bp; int c = binaryBuild(T, pl, bp);
      if (c < ub) { best = c; bestPlan = bp; }
    }
    if (best < 99) plan.insert(plan.end(), bestPlan.begin(), bestPlan.end());
    return best;
  }
};

// ---------------- program state ----------------
struct State {
  vector<Nd> nodes;  // topological order, unique values, no start values
  int cost() const { return nodes.size(); }
};

// keep only nodes needed by targets in `need` (values)
static void prune(State &s, const vector<u64> &need) {
  unordered_map<u64, int> idx; idx.reserve(s.nodes.size() * 2);
  for (int i = 0; i < (int)s.nodes.size(); i++) idx[s.nodes[i].v] = i;
  vector<char> live(s.nodes.size(), 0);
  vector<int> st;
  for (u64 t : need) { auto it = idx.find(t); if (it != idx.end() && !live[it->second]) { live[it->second] = 1; st.push_back(it->second); } }
  while (!st.empty()) {
    int i = st.back(); st.pop_back();
    for (u64 x : {s.nodes[i].a, s.nodes[i].b}) { auto it = idx.find(x); if (it != idx.end() && !live[it->second]) { live[it->second] = 1; st.push_back(it->second); } }
  }
  vector<Nd> out; out.reserve(s.nodes.size());
  for (int i = 0; i < (int)s.nodes.size(); i++) if (live[i]) out.push_back(s.nodes[i]);
  s.nodes.swap(out);
}

// commit plan into state & pool
static bool ASAP = true;
static void commit(State &s, Pool &pl, const vector<Nd> &plan) {
  for (auto &n : plan) {
    if (pl.cost(n.v) == 0) continue;
    if (ASAP) {
      int p = -1;
      for (int i = (int)s.nodes.size() - 1; i >= 0; i--) if (s.nodes[i].v == n.a || s.nodes[i].v == n.b) { p = i; break; }
      s.nodes.insert(s.nodes.begin() + (p + 1), n);
    } else s.nodes.push_back(n);
    pl.add(n.v);
  }
}

static void poolFrom(const State &s, Pool &pl) {
  vector<u64> vals = STARTS;
  for (auto &n : s.nodes) vals.push_back(n.v);
  pl.rebuild(vals);
}


static bool buildTargets(State &s, Pool &pl, Solver &sv, vector<u64> order) {
  for (u64 t : order) {
    if (pl.cost(t) == 0) continue;
    vector<Nd> plan;
    sv.budget = sv.BUD;
    int c = sv.solve(t, 200, 0, plan);
    if (c >= 99) { plan.clear(); c = binaryBuild(t, pl, plan); }
    if (c >= 99) { if (getenv("DBG")) fprintf(stderr, "fail %llu calls %ld\n", t, sv.calls); return false; }
    commit(s, pl, plan);
    if (pl.cost(t) != 0) return false;
  }
  return true;
}

// verify state: every node computable in order, every target present
static bool verify(const State &s) {
  unordered_set<u64> have(STARTS.begin(), STARTS.end());
  for (auto &n : s.nodes) {
    if (!have.count(n.a) || !have.count(n.b)) return false;
    u64 r; if (!app(n.op, n.a, n.b, r) || r != n.v) return false;
    have.insert(n.v);
  }
  for (u64 t : TARGETS) if (!have.count(t)) return false;
  return true;
}

// ---------------- register scheduling ----------------
// greedy list scheduling; returns peak registers (live values incl. the one written); fills prog if peak<=48
struct Sched {
  int n, S, V;
  vector<int> opa, opb;
  vector<vector<int>> users;
  void init(const State &s) {
    n = s.nodes.size(); S = STARTS.size(); V = S + n;
    unordered_map<u64, int> id; id.reserve(V * 2);
    for (int k = S - 1; k >= 0; k--) id[STARTS[k]] = k;
    for (int i = 0; i < n; i++) id[s.nodes[i].v] = S + i;
    opa.assign(n, 0); opb.assign(n, 0); users.assign(V, {});
    for (int i = 0; i < n; i++) {
      opa[i] = id[s.nodes[i].a]; opb[i] = id[s.nodes[i].b];
      users[opa[i]].push_back(i); if (opb[i] != opa[i]) users[opb[i]].push_back(i);
    }
  }
  int run(const State &s, vector<array<int, 4>> *prog, double noise) {
    vector<int> rem(V), reg(V, -1);
    for (int v = 0; v < V; v++) rem[v] = users[v].size();
    int R = 400;
    vector<char> used(R, 0);
    for (int k = 0; k < S; k++) if (rem[k] > 0 && reg[k] < 0) {
      // first occurrence of value only (duplicates map to same id k? no: id points to the first index)
      reg[k] = k; used[k] = 1;
    }
    vector<int> fr;
    for (int r = R - 1; r >= 0; r--) if (!used[r]) fr.push_back(r);
    int live = R - fr.size(), peak = live;
    vector<int> pend(n), ready;
    for (int i = 0; i < n; i++) {
      pend[i] = (opa[i] >= S) + (opb[i] >= S && opb[i] != opa[i]);
      if (!pend[i]) ready.push_back(i);
    }
    if (prog) prog->clear();
    int cnt = 0;
    while (!ready.empty()) {
      int bi = -1; double bk = 1e18;
      for (int ri = 0; ri < (int)ready.size(); ri++) {
        int i = ready[ri];
        int dying = (rem[opa[i]] == 1) + (opb[i] != opa[i] && rem[opb[i]] == 1);
        int delta = (users[S + i].size() > 0 ? 1 : 0) - dying;
        double urg = -1.0 / rem[opa[i]]; if (opb[i] != opa[i]) urg -= 1.0 / rem[opb[i]];
        double key = delta * 1000 + urg + (noise > 0 ? noise * 1000 * 2 * urand() : 0);
        if (key < bk) { bk = key; bi = ri; }
      }
      int i = ready[bi]; ready[bi] = ready.back(); ready.pop_back();
      int ra = reg[opa[i]], rb = reg[opb[i]];
      int d = -1;
      rem[opa[i]]--; if (opb[i] != opa[i]) rem[opb[i]]--;
      bool needNew = true;
      for (int x : {opa[i], opb[i]}) if (rem[x] == 0 && reg[x] >= 0) needNew = false;
      if (needNew) peak = max(peak, live + 1);
      else peak = max(peak, live);
      for (int x : {opa[i], opb[i]}) {
        if (rem[x] == 0 && reg[x] >= 0) { if (d < 0) d = reg[x]; else { fr.push_back(reg[x]); live--; } reg[x] = -1; if (d == -1) {} }
      }
      if (d < 0) { d = fr.back(); fr.pop_back(); live++; }
      if (prog) prog->push_back({s.nodes[i].op, ra, rb, d});
      int v = S + i;
      if (users[v].size() > 0) reg[v] = d; else { fr.push_back(d); live--; }
      cnt++;
      for (int u : users[v]) if (--pend[u] == 0) ready.push_back(u);
    }
    if (cnt != n) return 999;
    return peak;
  }
};
// order-based register model: nodes executed in s.nodes order.
// need(t) = #values v with def(v) < t < last(v)  + 1 ; starts have def = -1.
static double EXPW[256];
struct OrderOpt {
  int n, S;
  vector<int> opa, opb;   // value ids: starts 0..S-1 (first occurrence), nodes S+i (i = index in current order)
  vector<int> nxt;
  void build(const State &s) {
    n = s.nodes.size(); S = STARTS.size();
    unordered_map<u64, int> id; id.reserve((S + n) * 2);
    for (int k = S - 1; k >= 0; k--) id[STARTS[k]] = k;
    for (int i = 0; i < n; i++) id[s.nodes[i].v] = S + i;
    opa.resize(n); opb.resize(n);
    for (int i = 0; i < n; i++) { opa[i] = id[s.nodes[i].a]; opb[i] = id[s.nodes[i].b]; }
  }
  // cost of order perm (perm[t] = node index). returns peak, and cnt = #t at peak
  vector<int> last, defp, diff; double soft = 0;
  int eval(const vector<int> &perm, int &cnt) {
    last.assign(S + n, -2); defp.assign(S + n, -1); diff.assign(n + 2, 0);
    for (int t = 0; t < n; t++) { int i = perm[t]; defp[S + i] = t; last[opa[i]] = t; last[opb[i]] = t; }
    for (int v = 0; v < S + n; v++) if (last[v] >= 0) { int a = defp[v] + 1, b = last[v]; if (a < b) { diff[max(a, 0)]++; diff[b]--; } }
    int run = 0, pk = 0; cnt = 0; soft = 0;
    for (int t = 0; t < n; t++) { run += diff[t]; int need = run + 1; if (need > pk) { pk = need; cnt = 1; } else if (need == pk) cnt++; soft += EXPW[min(need, 255)]; }
    return pk;
  }
};
// improve the order of s.nodes for register peak; returns peak
static int orderOpt(State &s, int iters) {
  OrderOpt oo; oo.build(s);
  int n = oo.n, S = oo.S;
  if (n == 0) return 1;
  vector<int> perm(n); iota(perm.begin(), perm.end(), 0);
  int cnt; int pk = oo.eval(perm, cnt); double cur = oo.soft;
  int bestPk = pk; vector<int> bestPerm = perm; double bestSoft = cur;
  vector<vector<int>> users(n);
  for (int i = 0; i < n; i++) { if (oo.opa[i] >= S) users[oo.opa[i] - S].push_back(i); if (oo.opb[i] >= S && oo.opb[i] != oo.opa[i]) users[oo.opb[i] - S].push_back(i); }
  vector<int> pos(n); for (int t = 0; t < n; t++) pos[perm[t]] = t;
  vector<int> np;
  for (int it = 0; it < iters; it++) {
    int i = rng() % n, p = pos[i];
    int lo = 0, hi = n - 1;
    if (oo.opa[i] >= S) lo = max(lo, pos[oo.opa[i] - S] + 1);
    if (oo.opb[i] >= S) lo = max(lo, pos[oo.opb[i] - S] + 1);
    for (int u : users[i]) hi = min(hi, pos[u] - 1);
    if (hi <= lo) continue;
    int r = rng() % 4;
    int q = r == 0 ? lo : r == 1 ? hi : lo + rng() % (hi - lo + 1);
    if (q == p) continue;
    np = perm;
    np.erase(np.begin() + p); np.insert(np.begin() + q, i);
    int c2; int p2 = oo.eval(np, c2);
    if (oo.soft <= cur * 1.0000001 || urand() < 0.01) {
      perm.swap(np); pk = p2; cur = oo.soft;
      int a0 = min(p, q), a1 = max(p, q);
      for (int t = a0; t <= a1; t++) pos[perm[t]] = t;
      if (pk < bestPk || (pk == bestPk && cur < bestSoft)) { bestPk = pk; bestSoft = cur; bestPerm = perm; }
    }
  }
  vector<Nd> nn(n); for (int t = 0; t < n; t++) nn[t] = s.nodes[bestPerm[t]];
  s.nodes.swap(nn);
  return bestPk;
}
// non-start values live at a random peak time of the current order
static vector<u64> peakLive(const State &s) {
  OrderOpt oo; oo.build(s); int n = oo.n, S = oo.S;
  vector<int> last(S + n, -1); vector<int> need(n + 1, 0);
  for (int t = 0; t < n; t++) { last[oo.opa[t]] = t; last[oo.opb[t]] = t; }
  for (int t = 0; t < n; t++) if (last[S + t] > t + 1) { need[t + 1]++; need[last[S + t]]--; }
  for (int k = 0; k < S; k++) if (last[k] > 0) { need[0]++; need[last[k]]--; }
  int run = 0, pk = -1; vector<int> at;
  for (int t = 0; t < n; t++) { run += need[t]; if (run > pk) { pk = run; at.clear(); } if (run == pk) at.push_back(t); }
  vector<u64> out; if (at.empty()) return out;
  int t = at[rng() % at.size()];
  for (int i = 0; i < n; i++) if (i < t && last[S + i] > t) out.push_back(s.nodes[i].v);
  return out;
}
// order nodes by target sequence with just-in-time DFS; SA over target sequence; returns peak
static int targetOrderOpt(State &s, int iters) {
  int n = s.nodes.size(), S = STARTS.size();
  if (n == 0) return 1;
  unordered_map<u64, int> id; id.reserve(n * 2);
  for (int i = 0; i < n; i++) id[s.nodes[i].v] = i;
  vector<int> ca(n, -1), cb(n, -1), sz(n, 1);
  for (int i = 0; i < n; i++) { auto it = id.find(s.nodes[i].a); if (it != id.end()) ca[i] = it->second; it = id.find(s.nodes[i].b); if (it != id.end()) cb[i] = it->second; }
  vector<int> tnodes; for (u64 t : TARGETS) { auto it = id.find(t); if (it != id.end() && find(tnodes.begin(), tnodes.end(), it->second) == tnodes.end()) tnodes.push_back(it->second); }
  // nodes not reachable from targets would be lost: prune ensures none, but keep them by appending as extra roots
  vector<char> mark(n, 0);
  vector<int> order; order.reserve(n);
  vector<int> stk;
  auto build = [&](const vector<int> &seq, vector<int> &ord) {
    fill(mark.begin(), mark.end(), 0); ord.clear();
    for (int r : seq) {
      if (mark[r]) continue;
      // iterative post-order
      stk.clear(); stk.push_back(r);
      while (!stk.empty()) {
        int x = stk.back();
        if (mark[x] == 2) { stk.pop_back(); continue; }
        if (mark[x] == 0) {
          mark[x] = 1;
          int c1 = ca[x], c2 = cb[x];
          // push so that the bigger child is processed first (pushed last)
          if (c1 >= 0 && c2 >= 0 && sz[c1] < sz[c2]) swap(c1, c2);
          if (c2 >= 0 && !mark[c2]) stk.push_back(c2);
          if (c1 >= 0 && !mark[c1]) stk.push_back(c1);
        } else { mark[x] = 2; ord.push_back(x); stk.pop_back(); }
      }
    }
    for (int i = 0; i < n; i++) if (!mark[i]) ord.push_back(i);  // safety
  };
  // subtree sizes (approx, with sharing counted twice) for child ordering
  for (int i = 0; i < n; i++) { sz[i] = 1 + (ca[i] >= 0 ? min(sz[ca[i]], 1000) : 0) + (cb[i] >= 0 ? min(sz[cb[i]], 1000) : 0); }
  OrderOpt oo; oo.build(s);
  // eval on permutation: oo uses node indices of s.nodes
  vector<int> seq = tnodes;
  // initial: order of first appearance in current node order
  sort(seq.begin(), seq.end());
  int cnt; build(seq, order); int pk = oo.eval(order, cnt);
  vector<int> bestOrd = order; int bestPk = pk, bestCnt = cnt;
  {  // also the current order itself
    vector<int> idn(n); iota(idn.begin(), idn.end(), 0); int c2; int p2 = oo.eval(idn, c2);
    if (p2 < bestPk || (p2 == bestPk && c2 < bestCnt)) { bestPk = p2; bestCnt = c2; bestOrd = idn; }
  }
  int m = seq.size();
  for (int it = 0; it < iters && m > 1; it++) {
    vector<int> s2 = seq;
    int a = rng() % m, b = rng() % m; if (a == b) continue;
    if (rng() & 1) swap(s2[a], s2[b]); else { int x = s2[a]; s2.erase(s2.begin() + a); s2.insert(s2.begin() + b, x); }
    build(s2, order); int c2; int p2 = oo.eval(order, c2);
    if (p2 < pk || (p2 == pk && c2 <= cnt) || urand() < 0.02) {
      seq = s2; pk = p2; cnt = c2;
      if (pk < bestPk || (pk == bestPk && cnt < bestCnt)) { bestPk = pk; bestCnt = cnt; bestOrd = order; }
    }
  }
  vector<Nd> nn(n); for (int t = 0; t < n; t++) nn[t] = s.nodes[bestOrd[t]];
  s.nodes.swap(nn);
  return bestPk;
}
static int peakOf(const State &s) { OrderOpt oo; oo.build(s); vector<int> perm(oo.n); iota(perm.begin(), perm.end(), 0); int c; return oo.n ? oo.eval(perm, c) : 1; }
// program in the order of s.nodes; false if more than 48 registers needed
static bool schedule(const State &s, vector<array<int, 4>> &prog, int) {
  OrderOpt oo; oo.build(s);
  int n = oo.n, S = oo.S;
  vector<int> last(S + n, -1);
  for (int t = 0; t < n; t++) { last[oo.opa[t]] = t; last[oo.opb[t]] = t; }
  vector<int> reg(S + n, -1);
  vector<char> busy(48, 0);
  for (int k = 0; k < S; k++) if (last[k] >= 0) { reg[k] = k; busy[k] = 1; }
  prog.clear();
  for (int t = 0; t < n; t++) {
    int a = oo.opa[t], b = oo.opb[t];
    int ra = reg[a], rb = reg[b];
    if (ra < 0 || rb < 0) return false;
    if (last[a] == t) busy[reg[a]] = 0;
    if (last[b] == t) busy[reg[b]] = 0;
    int d = -1; for (int r = 0; r < 48; r++) if (!busy[r]) { d = r; break; }
    if (d < 0) return false;
    prog.push_back({s.nodes[t].op, ra, rb, d});
    if (last[S + t] > t) { reg[S + t] = d; busy[d] = 1; }
    // registers of values that died are free; values that died had reg kept for reading only
  }
  return true;
}

// ---------------- value-level moves ----------------
// stable topological sort of nodes (by current position); returns false on cycle
static bool topoSort(vector<Nd> &nodes) {
  int n = nodes.size();
  unordered_map<u64, int> id; id.reserve(n * 2);
  for (int i = 0; i < n; i++) id[nodes[i].v] = i;
  vector<int> indeg(n, 0); vector<vector<int>> us(n);
  for (int i = 0; i < n; i++) for (u64 x : {nodes[i].a, nodes[i].b}) {
    auto it = id.find(x); if (it != id.end()) { if (x == nodes[i].a && x == nodes[i].b && &x != &x) {} us[it->second].push_back(i); indeg[i]++; }
  }
  priority_queue<int, vector<int>, greater<int>> pq;
  for (int i = 0; i < n; i++) if (!indeg[i]) pq.push(i);
  vector<Nd> out; out.reserve(n);
  while (!pq.empty()) { int i = pq.top(); pq.pop(); out.push_back(nodes[i]); for (int u : us[i]) if (--indeg[u] == 0) pq.push(u); }
  if ((int)out.size() != n) return false;
  nodes.swap(out); return true;
}

struct VMove {
  // try to delete (if possible) or replace a random non-target node v. returns: -1 fail, 0 plateau, 1 deletion
  static int run(State &s, const unordered_set<u64> &tset, int maxCand) {
    int n = s.nodes.size(); if (n < 2) return -1;
    unordered_map<u64, int> id; id.reserve(n * 2);
    for (int i = 0; i < n; i++) id[s.nodes[i].v] = i;
    int vi = rng() % n; u64 v = s.nodes[vi].v;
    if (tset.count(v)) return -1;
    vector<vector<int>> us(n);
    for (int i = 0; i < n; i++) for (u64 x : {s.nodes[i].a, s.nodes[i].b}) { auto it = id.find(x); if (it != id.end() && (us[it->second].empty() || us[it->second].back() != i)) us[it->second].push_back(i); }
    vector<int> U = us[vi]; if (U.empty()) return -1;
    // descendants of v
    vector<char> dv(n, 0); { vector<int> st{vi}; dv[vi] = 1; while (!st.empty()) { int x = st.back(); st.pop_back(); for (int u : us[x]) if (!dv[u]) { dv[u] = 1; st.push_back(u); } } }
    unordered_set<u64> startSet(STARTS.begin(), STARTS.end());
    // descendants of each user (for cycle check when rederiving it)
    auto descOf = [&](int w) { vector<char> d(n, 0); vector<int> st{w}; d[w] = 1; while (!st.empty()) { int x = st.back(); st.pop_back(); for (int u : us[x]) if (!d[u]) { d[u] = 1; st.push_back(u); } } return d; };
    // available value check for rederiving w: in starts or node not in desc(w) and != v; extra value ex (v') allowed
    auto rederive = [&](int w, const vector<char> &dw, u64 ex, Nd &out) -> bool {
      u64 T = s.nodes[w].v;
      auto ok = [&](u64 x) {
        if (x == v) return false;
        if (x == ex) return true;
        if (startSet.count(x)) return true;
        auto it = id.find(x); return it != id.end() && !dw[it->second];
      };
      // candidate operand list: starts, ex, nodes not in desc(w)
      int off = rng() % (n + 1);
      for (int jj = 0; jj < n + (int)STARTS.size() + 1; jj++) {
        int j = (jj + off) % (n + STARTS.size() + 1);
        u64 c;
        if (j < n) { if (dw[j] || j == vi) continue; c = s.nodes[j].v; }
        else if (j < n + (int)STARTS.size()) c = STARTS[j - n];
        else { if (!ex) continue; c = ex; }
        for (int k = 0; k < 6; k++) { u64 x; Nd nd; if (!inv(T, c, k, x, nd)) continue; if (ok(x)) { out = nd; return true; } }
      }
      return false;
    };
    vector<vector<char>> dU; for (int w : U) dU.push_back(descOf(w));
    // 1) deletion
    {
      vector<Nd> rec(U.size()); bool all = true;
      for (size_t q = 0; q < U.size() && all; q++) all = rederive(U[q], dU[q], 0, rec[q]);
      if (all) {
        vector<Nd> nn = s.nodes;
        for (size_t q = 0; q < U.size(); q++) nn[U[q]] = rec[q];
        nn.erase(nn.begin() + vi);
        if (topoSort(nn)) { s.nodes.swap(nn); return 1; }
      }
    }
    // 2) replacement v -> v' (derived in one step from values not depending on v), via a random user u
    int qi = rng() % U.size(); int u = U[qi];
    u64 Tu = s.nodes[u].v;
    vector<u64> cands; vector<Nd> cnd, und;
    auto avail0 = [&](u64 x) {  // usable as operand of v': start or node not descendant of v
      if (startSet.count(x)) return true; auto it = id.find(x); return it != id.end() && !dv[it->second]; };
    int tries = 0;
    int off = rng() % (n + STARTS.size());
    for (int jj = 0; jj < n + (int)STARTS.size() && tries < maxCand; jj++) {
      int j = (jj + off) % (n + STARTS.size());
      u64 c;
      if (j < n) { if (dU[qi][j]) continue; c = s.nodes[j].v; } else c = STARTS[j - n];
      if (c == v) continue;
      for (int k = 0; k < 6; k++) {
        u64 vp; Nd nd; if (!inv(Tu, c, k, vp, nd)) continue;
        if (vp == v || id.count(vp) || startSet.count(vp)) continue;
        // is vp = a op b with a,b available (not desc of v)?
        Nd vr; bool found = false;
        int off2 = rng() % (n + STARTS.size());
        for (int ii = 0; ii < n + (int)STARTS.size() && !found; ii++) {
          int i2 = (ii + off2) % (n + STARTS.size());
          u64 a2; if (i2 < n) { if (dv[i2]) continue; a2 = s.nodes[i2].v; } else a2 = STARTS[i2 - n];
          for (int k2 = 0; k2 < 6; k2++) { u64 x; Nd nd2; if (!inv(vp, a2, k2, x, nd2)) continue; if (avail0(x)) { vr = nd2; found = true; break; } }
        }
        tries++;
        if (!found) continue;
        // other users must be rederivable with v' available
        vector<Nd> rec(U.size()); bool all = true;
        rec[qi] = nd;
        for (size_t q = 0; q < U.size() && all; q++) if ((int)q != qi) all = rederive(U[q], dU[q], vp, rec[q]);
        if (!all) continue;
        vector<Nd> nn = s.nodes;
        for (size_t q = 0; q < U.size(); q++) nn[U[q]] = rec[q];
        nn[vi] = vr;
        if (topoSort(nn)) { s.nodes.swap(nn); return 0; }
      }
    }
    return -1;
  }
};

// re-route: u = x op c with x existing or a new one-step value h; when h is new, every other node w
// that can be written as h op c' is re-routed too if that frees nodes. (pl must match s)
struct Reroute {
  static int run(State &s, Pool &pl, const unordered_set<u64> &tset, int maxCand, double temp, int &nmulti) {
    int n = s.nodes.size(); if (n < 1) return -99;
    unordered_map<u64, int> id; id.reserve(n * 2);
    for (int i = 0; i < n; i++) id[s.nodes[i].v] = i;
    vector<vector<int>> us(n);
    vector<int> ca(n, -1), cb(n, -1);
    for (int i = 0; i < n; i++) {
      auto it = id.find(s.nodes[i].a); if (it != id.end()) { ca[i] = it->second; us[ca[i]].push_back(i); }
      it = id.find(s.nodes[i].b); if (it != id.end()) { cb[i] = it->second; if (cb[i] != ca[i]) us[cb[i]].push_back(i); }
    }
    int ui = rng() % n; u64 U = s.nodes[ui].v;
    vector<char> du(n, 0); { vector<int> st{ui}; du[ui] = 1; while (!st.empty()) { int x = st.back(); st.pop_back(); for (int y : us[x]) if (!du[y]) { du[y] = 1; st.push_back(y); } } }
    unordered_set<u64> startSet(STARTS.begin(), STARTS.end());
    auto idOf = [&](u64 x) { auto it = id.find(x); return it != id.end() ? it->second : -1; };
    auto availE = [&](u64 x) { if (startSet.count(x)) return true; auto it = id.find(x); return it != id.end() && !du[it->second]; };
    auto exists = [&](u64 x) { return startSet.count(x) || id.count(x); };
    vector<int> rc(n, 0);
    for (int i = 0; i < n; i++) { rc[i] = us[i].size(); if (tset.count(s.nodes[i].v)) rc[i] += 1000; }
    struct Ch { int node; int na, nb; Nd rec; };
    vector<int> rc2, st;
    auto deadCount = [&](const vector<Ch> &chs, int ha, int hb) {
      rc2 = rc; int dead = 0; st.clear();
      auto dec = [&](int x) { if (x >= 0 && --rc2[x] == 0) st.push_back(x); };
      auto incr = [&](int x) { if (x >= 0) rc2[x]++; };
      if (ha >= 0) incr(ha); if (hb >= 0 && hb != ha) incr(hb);
      for (auto &c : chs) { incr(c.na); if (c.nb != c.na) incr(c.nb); }
      for (auto &c : chs) { dec(ca[c.node]); if (cb[c.node] != ca[c.node]) dec(cb[c.node]); }
      while (!st.empty()) { int x = st.back(); st.pop_back(); dead++; dec(ca[x]); if (cb[x] != ca[x]) dec(cb[x]); }
      return dead;
    };
    struct C { double sc; vector<Ch> chs; bool hasH; Nd hrec; };
    vector<C> cs;
    int S = STARTS.size();
    int off = rng() % (n + S);
    int found = 0;
    for (int jj = 0; jj < n + S && found < maxCand; jj++) {
      int j = (jj + off) % (n + S);
      u64 c; int cid;
      if (j < n) { if (du[j]) continue; c = s.nodes[j].v; cid = j; } else { c = STARTS[j - n]; cid = -1; }
      for (int k = 0; k < 6; k++) {
        u64 x; Nd nd; if (!inv(U, c, k, x, nd)) continue;
        if (availE(x)) {
          if (nd.a == s.nodes[ui].a && nd.b == s.nodes[ui].b && nd.op == s.nodes[ui].op) continue;
          vector<Ch> chs{{ui, idOf(x), cid, nd}};
          int dead = deadCount(chs, -1, -1);
          cs.push_back({(double)-dead, chs, false, {}}); found++;
          continue;
        }
        if (exists(x)) continue;
        const u32 *p = pl.M.find(x);
        if (!p || !(*p >> 31)) continue;
        u32 pv = *p; int op = (pv >> 28) & 3; u64 ha = pl.P[(pv >> 14) & 16383], hb = pl.P[pv & 16383];
        if (!availE(ha) || !availE(hb)) continue;
        int hia = idOf(ha), hib = idOf(hb);
        vector<Ch> chs{{ui, -1, cid, nd}};
        int dead = deadCount(chs, hia, hib);
        // other nodes that can use h
        for (int w = 0; w < n; w++) {
          if (w == ui || tset.count(s.nodes[w].v) * 0) continue;
          u64 W = s.nodes[w].v;
          for (int k2 = 0; k2 < 6; k2++) {
            // W = x op c2  or c2 op x  with x = h:  c2 = inv relation with roles swapped
            u64 c2; Nd nd2;
            // solve for c2 given h: reuse inv with (T=W, c=h) giving the other operand
            if (!inv(W, x, k2, c2, nd2)) continue;
            if (!exists(c2)) continue;
            int c2id = idOf(c2);
            if (c2id == w) continue;
            vector<Ch> t2 = chs; t2.push_back({w, -1, c2id, nd2});
            int d2 = deadCount(t2, hia, hib);
            if (d2 > dead) { chs = t2; dead = d2; }
            break;
          }
        }
        cs.push_back({1.0 - dead, chs, true, {x, ha, hb, op}}); found++;
      }
    }
    if (cs.empty()) return -99;
    double bestSc = 1e9; for (auto &c : cs) bestSc = min(bestSc, c.sc);
    vector<int> pick; for (int i = 0; i < (int)cs.size(); i++) if (cs[i].sc <= bestSc + 1e-9) pick.push_back(i);
    if (bestSc > 0 && urand() < 0.5) return -99;
    C &c = cs[pick[rng() % pick.size()]];
    vector<Nd> nn = s.nodes;
    for (auto &ch : c.chs) nn[ch.node] = ch.rec;
    if (c.hasH) nn.push_back(c.hrec);
    if (c.chs.size() > 1) nmulti++;
    State t; t.nodes.swap(nn);
    if (!topoSort(t.nodes)) return -99;
    prune(t, TARGETS);
    int d = t.cost() - s.cost();
    s.nodes.swap(t.nodes);
    return d;
  }
};

// add a one-step value h (alternative operand for a random node u), then delete every value whose users
// can all be re-derived from the remaining values. pl must match s.
struct AddPrune {
  static int run(State &s, Pool &pl, const unordered_set<u64> &tset) {
    int n = s.nodes.size(); if (n < 2) return -99;
    unordered_set<u64> startSet(STARTS.begin(), STARTS.end());
    // pick u, c, k -> h
    int ui = rng() % n; u64 U = s.nodes[ui].v;
    u64 h = 0; Nd hrec{};
    for (int tries = 0; tries < 60 && !h; tries++) {
      int j = rng() % (n + STARTS.size());
      u64 c = j < n ? s.nodes[j].v : STARTS[j - n];
      int k = rng() % 6; u64 x; Nd nd;
      if (!inv(U, c, k, x, nd)) continue;
      if (startSet.count(x)) continue;
      bool inV = false; for (auto &q : s.nodes) if (q.v == x) { inV = true; break; }
      if (inV) continue;
      const u32 *p = pl.M.find(x); if (!p || !(*p >> 31)) continue;
      u32 pv = *p; hrec = {x, pl.P[(pv >> 14) & 16383], pl.P[pv & 16383], (int)((pv >> 28) & 3)}; h = x;
    }
    if (!h) return -99;
    vector<Nd> nodes = s.nodes; nodes.push_back(hrec);
    if (!topoSort(nodes)) return -99;
    int base = nodes.size();
    // deletion candidates: operands of nodes that can be derived using h, plus operands of u
    auto build = [&](const vector<Nd> &nd, unordered_map<u64, int> &id, vector<vector<int>> &us) {
      int m = nd.size(); id.clear(); id.reserve(m * 2);
      for (int i = 0; i < m; i++) id[nd[i].v] = i;
      us.assign(m, {});
      for (int i = 0; i < m; i++) for (u64 x : {nd[i].a, nd[i].b}) { auto it = id.find(x); if (it != id.end() && (us[it->second].empty() || us[it->second].back() != i)) us[it->second].push_back(i); }
    };
    unordered_map<u64, int> id; vector<vector<int>> us;
    build(nodes, id, us);
    vector<u64> cand;
    for (auto &q : nodes) {
      if (q.v == h) continue;
      bool canUse = q.v == U;
      for (int k = 0; k < 6 && !canUse; k++) { u64 c2; Nd nd2; if (inv(q.v, h, k, c2, nd2) && (startSet.count(c2) || id.count(c2))) canUse = true; }
      if (canUse) { cand.push_back(q.a); cand.push_back(q.b); }
    }
    shuffle(cand.begin(), cand.end(), rng);
    int deleted = 0;
    for (u64 v : cand) {
      auto it = id.find(v); if (it == id.end() || tset.count(v) || v == h) continue;
      int vi = it->second; int m = nodes.size();
      vector<Nd> rec; bool all = true;
      for (int w : us[vi]) {
        // descendants of w
        vector<char> dw(m, 0); vector<int> st{w}; dw[w] = 1;
        while (!st.empty()) { int x = st.back(); st.pop_back(); for (int y : us[x]) if (!dw[y]) { dw[y] = 1; st.push_back(y); } }
        u64 T = nodes[w].v; bool ok = false; Nd out;
        auto avail = [&](u64 x) { if (x == v) return false; if (startSet.count(x)) return true; auto i2 = id.find(x); return i2 != id.end() && !dw[i2->second]; };
        int off = rng() % (m + STARTS.size());
        for (int jj = 0; jj < m + (int)STARTS.size() && !ok; jj++) {
          int j = (jj + off) % (m + STARTS.size());
          u64 c; if (j < m) { if (dw[j] || j == vi) continue; c = nodes[j].v; } else c = STARTS[j - m];
          for (int k = 0; k < 6; k++) { u64 x; Nd nd; if (!inv(T, c, k, x, nd)) continue; if (avail(x)) { out = nd; ok = true; break; } }
        }
        if (!ok) { all = false; break; }
        rec.push_back(out);
      }
      if (!all) continue;
      vector<Nd> nn = nodes; int q = 0;
      for (int w : us[vi]) nn[w] = rec[q++];
      nn.erase(nn.begin() + vi);
      if (!topoSort(nn)) continue;
      nodes.swap(nn); deleted++;
      build(nodes, id, us);
    }
    State t; t.nodes.swap(nodes);
    prune(t, TARGETS);
    if (!t.nodes.empty() && !topoSort(t.nodes)) return -99;
    int d = t.cost() - s.cost();
    (void)base;
    s.nodes.swap(t.nodes);
    return d;
  }
};

// ---------------- main LNS ----------------
int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "usage: fo in.txt out.txt [seconds] [seed]\n"); return 1; }
  double secs = argc > 3 ? atof(argv[3]) : 10;
  u64 seed = argc > 4 ? atoll(argv[4]) : 1;
  rng.seed(seed);
  auto envi = [](const char *k, long d) { return getenv(k) ? atol(getenv(k)) : d; };
  for (int i = 0; i < 256; i++) EXPW[i] = exp(1.0 * (i - 48));
  {
    ifstream f(argv[1]); string line;
    getline(f, line); LIM = stoull(line);
    getline(f, line); { istringstream is(line); u64 x; while (is >> x) STARTS.push_back(x); }
    getline(f, line); { istringstream is(line); u64 x; while (is >> x) TARGETS.push_back(x); }
  }
  auto t0 = chrono::steady_clock::now();
  auto el = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };
  Pool pl; Solver sv(pl);
  sv.K0 = envi("K0", 6); sv.K1 = envi("K1", 3); sv.K2 = envi("K2", 2); sv.BUD = envi("BUD", 300); sv.PWN = envi("PWN", 3); sv.PWD = envi("PWD", 0); sv.HD = envi("HD", 0);
  if (getenv("BITS")) sv.BITS = atof(getenv("BITS"));
  State cur;
  bool fromDag = false;
  if (getenv("DAG")) {  // load a DAG (start, or builder test with DAGTEST)
    ifstream f(getenv("DAG")); string tag, op; u64 v, a, b;
    while (f >> tag >> v >> op >> a >> b) cur.nodes.push_back({v, a, b, (int)(strchr("+-*/", op[0]) - "+-*/")});
    if (!verify(cur)) { fprintf(stderr, "bad DAG\n"); return 5; }
    fromDag = true;
  }
  if (getenv("DAGTEST")) {
    fprintf(stderr, "DAG %d peak %d\n", cur.cost(), peakOf(cur));
    { State c2 = cur; int pk = orderOpt(c2, 20000); fprintf(stderr, "opt peak %d (%.2fs)\n", pk, el()); }
    if (getenv("SHUF")) {  // random topological order, then optimize
      State c2; unordered_set<u64> have(STARTS.begin(), STARTS.end()); vector<Nd> rest = cur.nodes;
      while (!rest.empty()) { vector<int> rd; for (int i = 0; i < (int)rest.size(); i++) if (have.count(rest[i].a) && have.count(rest[i].b)) rd.push_back(i);
        int i = rd[rng() % rd.size()]; c2.nodes.push_back(rest[i]); have.insert(rest[i].v); rest.erase(rest.begin() + i); }
      fprintf(stderr, "shuffled peak %d\n", peakOf(c2));
      for (int r = 0; r < 3; r++) { int pk = targetOrderOpt(c2, 1000); fprintf(stderr, "topt peak %d (%.2fs)\n", pk, el()); }
      for (int r = 0; r < atoi(getenv("SHUF")); r++) { int pk = orderOpt(c2, 100000); fprintf(stderr, "opt peak %d (%.2fs)\n", pk, el()); }
      return 0;
    }
    int tot = 0, same = 0, better = 0, worse = 0; double t1 = el();
    for (u64 t : TARGETS) {
      if (find(STARTS.begin(), STARTS.end(), t) != STARTS.end()) continue;
      State s = cur; vector<u64> keep; for (u64 x : TARGETS) if (x != t) keep.push_back(x);
      prune(s, keep); int excl = cur.cost() - s.cost();
      if (excl == 0) continue;
      poolFrom(s, pl); vector<u64> one{t};
      buildTargets(s, pl, sv, one);
      int nb = s.cost() - (cur.cost() - excl);
      tot++; if (nb == excl) same++; else if (nb < excl) better++; else worse++;
      fprintf(stderr, "  excl %d rebuilt %d\n", excl, nb);
      if (nb > excl && getenv("SHOWC")) {
        unordered_set<u64> sv2; for (auto &x : s.nodes) sv2.insert(x.v);
        State s0 = cur; prune(s0, keep); unordered_set<u64> kept; for (auto &x : s0.nodes) kept.insert(x.v);
        for (auto &x : cur.nodes) if (!kept.count(x.v)) fprintf(stderr, "     bank %llu = %llu %c %llu  [a %s b %s]\n", x.v, x.a, OPC[x.op], x.b, kept.count(x.a)||count(STARTS.begin(),STARTS.end(),x.a)?"P":"new", kept.count(x.b)||count(STARTS.begin(),STARTS.end(),x.b)?"P":"new");
        for (auto &x : s.nodes) if (!kept.count(x.v)) fprintf(stderr, "     mine %llu = %llu %c %llu\n", x.v, x.a, OPC[x.op], x.b);
      }
    }
    fprintf(stderr, "targets %d same %d better %d worse %d  %.3fs/target\n", tot, same, better, worse, (el() - t1) / max(1, tot));
    return 0;
  }
  poolFrom(cur, pl);
  vector<u64> order = TARGETS;
  if (!fromDag && !buildTargets(cur, pl, sv, order)) { fprintf(stderr, "initial build failed\n"); return 2; }
  prune(cur, TARGETS);
  if (!verify(cur)) { fprintf(stderr, "verify failed\n"); return 3; }
  fprintf(stderr, "init %d  (%.2fs, calls %ld)\n", cur.cost(), el(), sv.calls);
  double LAM = getenv("LAM") ? atof(getenv("LAM")) : 2.0;
  int OIT = getenv("OIT") ? atoi(getenv("OIT")) : 1000;
  if (getenv("NOASAP")) ASAP = false;
  auto obj = [&](State &s, int &pk) { pk = orderOpt(s, OIT); return s.cost() + LAM * max(0, pk - 48); };
  int curPk = targetOrderOpt(cur, 2000); curPk = orderOpt(cur, 100000); double curObj = obj(cur, curPk);
  fprintf(stderr, "init peak %d\n", curPk);
  State best = cur, bestAny = cur;
  int FIXW = envi("FIXW", 4), FIXIT = envi("FIXIT", 30000); double FINAL = getenv("FINAL") ? atof(getenv("FINAL")) : secs * 0.1;
  vector<array<int, 4>> bestProg;
  bool haveProg = schedule(best, bestProg, 64);
  if (!haveProg) best.nodes.assign(100000, Nd{0,0,0,0});
  long it = 0, acc = 0;
  double T0 = getenv("T0") ? atof(getenv("T0")) : 1.5, T1 = getenv("T1") ? atof(getenv("T1")) : 0.15;
  double nextRep = 10;
  double PV = getenv("PV") ? atof(getenv("PV")) : 0.2; int VMC = envi("VMC", 50);
  double PR = getenv("PR") ? atof(getenv("PR")) : 0.6; int RMC = envi("RMC", 200); bool poolCur = false; long rstat = 0, rdown = 0; int nmulti = 0; double PA = getenv("PA") ? atof(getenv("PA")) : 0.5; long astat[5] = {0,0,0,0,0};
  unordered_set<u64> tsetAll(TARGETS.begin(), TARGETS.end()); long vstat[2] = {0, 0};
  vector<u64> tg;
  for (u64 t : TARGETS) if (find(STARTS.begin(), STARTS.end(), t) == STARTS.end()) tg.push_back(t);
  while (true) {
    double e = el(); if (e > secs) break;
    double temp = T0 * pow(T1 / T0, e / secs);
    if (e > nextRep) { nextRep += 10; fprintf(stderr, "%.0fs it %ld acc %ld cur %d pk %d best %d any %d  vdel %ld vrep %ld rr %ld rdown %ld multi %d add[-2..+2] %ld %ld %ld %ld %ld\n", e, it, acc, cur.cost(), curPk, haveProg ? best.cost() : -1, bestAny.cost(), vstat[1], vstat[0], rstat, rdown, nmulti, astat[0], astat[1], astat[2], astat[3], astat[4]); }
    it++;
    State s = cur;
    if (urand() < PA) {
      if (!poolCur) { poolFrom(cur, pl); poolCur = true; }
      int r = AddPrune::run(s, pl, tsetAll);
      if (r == -99) continue;
      astat[min(r + 2, 4)]++;
      int pk; double ob = obj(s, pk);
      double d = ob - curObj;
      if (d <= 0 || urand() < exp(-d / temp)) { cur = s; curObj = ob; curPk = pk; acc++; poolCur = false; }
      goto after;
    }
    if (urand() < PR) {
      if (!poolCur) { poolFrom(cur, pl); poolCur = true; }
      int r = Reroute::run(s, pl, tsetAll, RMC, temp, nmulti);
      if (r == -99) continue;
      rstat++;
      int pk; double ob = obj(s, pk);
      double d = ob - curObj;
      if (d <= 0 || urand() < exp(-d / temp)) { cur = s; curObj = ob; curPk = pk; acc++; poolCur = false; if (r < 0) rdown += -r; }
      goto after;
    }
    poolCur = false;
    if (urand() < PV) {
      int r = VMove::run(s, tsetAll, VMC);
      if (r < 0) continue;
      vstat[r]++;
      int pk; double ob = obj(s, pk);
      double d = ob - curObj;
      if (d <= 0 || urand() < exp(-d / temp)) { cur = s; curObj = ob; curPk = pk; acc++; }
      goto after;
    }
    {
    // choose targets to ruin
    int k = 1 + rng() % 3;
    vector<u64> rm;
    unordered_set<u64> rms;
    pl.banned.clear();
    int mv = rng() % 3;
    if (mv == 1 && curPk > 48) mv = 9;
    if ((mv == 0 || mv == 9) && !s.nodes.empty()) {  // ban a node: remove all targets depending on it
      u64 v = s.nodes[rng() % s.nodes.size()].v;
      if (mv == 9) { auto lv = peakLive(s); if (lv.empty()) continue; v = lv[rng() % lv.size()]; }
      if (find(tg.begin(), tg.end(), v) != tg.end()) continue;
      unordered_set<u64> dep{v};
      for (auto &n : s.nodes) if (dep.count(n.a) || dep.count(n.b)) dep.insert(n.v);
      for (u64 t : tg) if (dep.count(t)) { rm.push_back(t); rms.insert(t); }
      if (rm.size() > 6) continue;
      pl.banned.insert(v);
    } else {
      while ((int)rm.size() < k) { u64 t = tg[rng() % tg.size()]; if (rms.insert(t).second) rm.push_back(t); }
    }
    vector<u64> keep;
    for (u64 t : TARGETS) if (!rms.count(t)) keep.push_back(t);
    prune(s, keep);
    // drop banned value from state if still present as node (not needed after removal)
    poolFrom(s, pl);
    shuffle(rm.begin(), rm.end(), rng);
    if (!buildTargets(s, pl, sv, rm)) continue;
    int pk; double ob = obj(s, pk);
    double d = ob - curObj;
    if (d <= 0 || urand() < exp(-d / temp)) {
      cur = s; curObj = ob; curPk = pk; acc++;
    }
    }
    after:
    {
      if (cur.cost() < best.cost() && curPk > 48 && curPk <= 48 + FIXW) {
        State c2 = cur; int p2 = orderOpt(c2, FIXIT);
        if (p2 < curPk) { cur = c2; curPk = p2; curObj = cur.cost() + LAM * max(0, p2 - 48); }
      }
      if (cur.cost() < bestAny.cost()) bestAny = cur;
      if (cur.cost() < best.cost() && curPk <= 48) {
        vector<array<int, 4>> pr;
        if (verify(cur) && schedule(cur, pr, 64)) { best = cur; bestProg = pr; haveProg = true;
          fprintf(stderr, "%.1fs it %ld best %d\n", e, it, best.cost()); }
        else fprintf(stderr, "sched fail %d\n", cur.cost());
      }
    }
  }
  if (bestAny.cost() < best.cost()) {  // final attempt to fit the best state into 48 registers
    State c2 = bestAny; int p2 = 99; double t1 = el();
    while (el() - t1 < FINAL && p2 > 48) p2 = orderOpt(c2, 50000);
    vector<array<int, 4>> pr;
    fprintf(stderr, "final fit %d nodes peak %d\n", c2.cost(), p2);
    if (p2 <= 48 && verify(c2) && schedule(c2, pr, 1)) { best = c2; bestProg = pr; haveProg = true; }
  }
  fprintf(stderr, "end best %d it %ld acc %ld calls %ld cur %d peak %d\n", best.cost(), it, acc, sv.calls, cur.cost(), curPk);
  if (!haveProg) { fprintf(stderr, "no schedule\n");
    FILE *o = fopen(argv[2], "w");
    for (auto &n : cur.nodes) fprintf(o, "N %llu %c %llu %llu\n", n.v, OPC[n.op], n.a, n.b);
    fclose(o); return 4; }
  FILE *o = fopen(argv[2], "w");
  for (auto &p : bestProg) fprintf(o, "%c %d %d %d\n", OPC[p[0]], p[1], p[2], p[3]);
  fclose(o);
  printf("%d\n", (int)bestProg.size());
  return 0;
}

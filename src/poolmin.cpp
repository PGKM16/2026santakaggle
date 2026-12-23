// O7: smallest derivable subset of a fixed pool of values, by grand-canonical annealing. Unlike gcg only pool values may enter, but ANY derivable one
// (gcg needs two relations), so linked jumps of several values are reachable. Every state is exactly derivable; registers are ignored.
// stdin: limit nS nT nI nP, then starts, targets, initial set, pool.  argv: secs seed hi lo cyc(s per cooling) chain(1: next cooling starts from the last equal-or-better set)
// after the pool: nG groups "weight m values" (the rebuilds). argv[7] = sub > 0: each cooling may only use the start values, the current set and random groups with about sub further values.
// stdout: "S size values" for each new shortest set shorter than the initial one, up to 40 distinct sets of the best size; last line "E ..." = summary.
#include <bits/stdc++.h>
#include <immintrin.h>
using namespace std; typedef unsigned long long u64; typedef pair<int,int> pii;
struct Rng { u64 s; u64 operator()() { s += 0x9e3779b97f4a7c15ULL; u64 z = s; z = (z ^ z >> 30) * 0xbf58476d1ce4e5b9ULL; z = (z ^ z >> 27) * 0x94d049bb133111ebULL; return z ^ z >> 31; } int n(int k) { return ((__uint128_t)(*this)() * k) >> 64; } double u() { return ((*this)() >> 11) * 0x1p-53; } } R;
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
int N; vector<u64> V; vector<char> isS, isT, in, ok; vector<vector<pii>> rec; vector<vector<pair<int,int>>> use;   // rec[v] = operand pairs; use[a] = (v, other operand)
vector<int> live, supA, supB, lst, pos, add_, apos; vector<vector<int>> kids; int cnt;
void rmFrom(vector<int>& L, vector<int>& P, int v) { int p = P[v], w = L.back(); L[p] = w; P[w] = p; L.pop_back(); P[v] = -1; }
void putIn(vector<int>& L, vector<int>& P, int v) { P[v] = L.size(); L.push_back(v); }
void unkid(int o, int v) { auto& k = kids[o]; for (size_t i = 0; i < k.size(); i++) if (k[i] == v) { k[i] = k.back(); k.pop_back(); return; } }
void setSup(int v, int a, int b) { if (supA[v] >= 0) { unkid(supA[v], v); if (supB[v] != supA[v]) unkid(supB[v], v); } supA[v] = a; supB[v] = b; if (a >= 0) { kids[a].push_back(v); if (b != a) kids[b].push_back(v); } }
void enter(int v) { if (apos[v] >= 0) rmFrom(add_, apos, v); in[v] = 1; if (!isS[v]) { cnt++; if (!isT[v]) putIn(lst, pos, v); }
    for (auto& [w, o] : use[v]) if (in[o]) { if (live[w]++ == 0 && !in[w] && ok[w]) putIn(add_, apos, w); } }
void leave(int v) { in[v] = 0; cnt--; if (pos[v] >= 0) rmFrom(lst, pos, v); for (auto& [w, o] : use[v]) if (in[o] || o == v) { if (--live[w] == 0 && !in[w] && apos[w] >= 0) rmFrom(add_, apos, w); } if (live[v] > 0 && ok[v]) putIn(add_, apos, v); }
bool addV(int v) { int c = 0, a = -1, b = -1; for (auto& r : rec[v]) if (in[r.first] && in[r.second] && R.n(++c) == 0) a = r.first, b = r.second; if (a < 0) return false; setSup(v, a, b); enter(v); return true; }
vector<int> aff, mk, q2; int stamp = 0; vector<pair<int, pii>> ns;
bool rem(int u) {   // exact: everything that hangs on u by support is derived again without u, or nothing changes
    if (kids[u].empty()) { setSup(u, -1, -1); leave(u); return true; }
    for (int k : kids[u]) if (live[k] < 2) return false;
    stamp++; aff.clear(); aff.push_back(u); mk[u] = stamp; for (size_t i = 0; i < aff.size(); i++) for (int k : kids[aff[i]]) if (mk[k] != stamp) { mk[k] = stamp; aff.push_back(k); }
    q2.assign(aff.begin() + 1, aff.end()); ns.clear();
    while (!q2.empty()) { size_t m = 0; for (int v : q2) { int c = 0, a = -1, b = -1; for (auto& r : rec[v]) if (in[r.first] && in[r.second] && mk[r.first] != stamp && mk[r.second] != stamp && R.n(++c) == 0) a = r.first, b = r.second;
            if (a >= 0) { ns.push_back({v, {a, b}}); mk[v] = 0; } else q2[m++] = v; } if (m == q2.size()) return false; q2.resize(m); }
    for (auto& [v, r] : ns) setSup(v, r.first, r.second); setSup(u, -1, -1); leave(u); return true; }
bool load(const vector<int>& S) { in.assign(N, 0); live.assign(N, 0); supA.assign(N, -1); supB.assign(N, -1); lst.clear(); add_.clear(); pos.assign(N, -1); apos.assign(N, -1); kids.assign(N, {}); mk.assign(N, 0); stamp = 0; cnt = 0;
    for (int i = 0; i < N; i++) if (isS[i]) enter(i); vector<int> L(S); while (!L.empty()) { size_t m = 0; for (int v : L) if (!addV(v)) L[m++] = v; if (m == L.size()) return false; L.resize(m); } return true; }
vector<int> cur() { vector<int> r; for (int i = 0; i < N; i++) if (in[i] && !isS[i]) r.push_back(i); return r; }
bool check() { vector<char> k(N, 0); for (int i = 0; i < N; i++) k[i] = isS[i]; for (bool ch = true; ch;) { ch = false; for (int i = 0; i < N; i++) if (in[i] && !k[i]) for (auto& r : rec[i]) if (in[r.first] && in[r.second] && k[r.first] && k[r.second]) { k[i] = 1; ch = true; break; } } for (int i = 0; i < N; i++) if ((in[i] || isT[i]) && !k[i]) return false; return true; }
int main(int c, char** a) {
    double secs = atof(a[1]), hi = atof(a[3]), lo = atof(a[4]), cyc = atof(a[5]); R.s = atoll(a[2]) * 7919; int chain = atoi(a[6]), sub = c > 7 ? atoi(a[7]) : 0, nG = 0; u64 L; int nS, nT, nI, nP; cin >> L >> nS >> nT >> nI >> nP; vector<u64> S(nS), T(nT), I(nI), P(nP); for (auto* v : {&S, &T, &I, &P}) for (auto& x : *v) cin >> x;
    vector<vector<int>> G; vector<double> GW; vector<vector<u64>> g0; { double w; int m; cin >> nG; while (nG-- > 0 && cin >> w >> m) { vector<u64> q(m); for (auto& x : q) cin >> x; g0.push_back(q); GW.push_back((GW.empty() ? 0 : GW.back()) + w); P.insert(P.end(), q.begin(), q.end()); } }
    for (auto* v : {&S, &T, &I, &P}) V.insert(V.end(), v->begin(), v->end()); sort(V.begin(), V.end()); V.erase(unique(V.begin(), V.end()), V.end()); N = V.size(); unordered_map<u64, int> dummy; int hb = 64 - __builtin_clzll((u64)N * 16); vector<u64> hk(1ull << hb, 0); vector<int> hv(1ull << hb);
    auto h = [&](u64 x) { return x * 0x9e3779b97f4a7c15ULL >> (64 - hb); }; for (int i = 0; i < N; i++) { u64 p = h(V[i]); while (hk[p]) p = (p + 1) & (hk.size() - 1); hk[p] = V[i]; hv[p] = i; } auto look = [&](u64 x) { u64 p = h(x); while (hk[p]) { if (hk[p] == x) return hv[p]; p = (p + 1) & (hk.size() - 1); } return -1; };
    isS.assign(N, 0); isT.assign(N, 0); for (u64 x : S) isS[look(x)] = 1; for (u64 x : T) if (!isS[look(x)]) isT[look(x)] = 1; rec.resize(N); use.resize(N); size_t nr = 0;
    auto R3 = [&](int v, int x, int y) { if (v == x || v == y || isS[v]) return; rec[v].push_back({min(x, y), max(x, y)}); };
    u64 top = V.back(); for (int i = 0; i < N; i++) for (int j = i; j < N; j++) { u64 s = V[i] + V[j]; bool mu = V[i] > 1 && V[j] <= top / V[i]; if (s > top && !mu) break; int w;
        if (s <= top && (w = look(s)) >= 0) { R3(w, i, j); R3(i, j, w); R3(j, i, w); } if (mu && (w = look(V[i] * V[j])) >= 0) { R3(w, i, j); R3(i, j, w); R3(j, i, w); } }
    { int o = look(1); if (o >= 0 && !isS[o]) for (int i = 0; i < N; i++) if (i != o) rec[o].push_back({i, i}); }
    for (int v = 0; v < N; v++) { auto& r = rec[v]; sort(r.begin(), r.end()); r.erase(unique(r.begin(), r.end()), r.end()); nr += r.size(); for (auto& x : r) { use[x.first].push_back({v, x.second}); if (x.first != x.second) use[x.second].push_back({v, x.first}); } }
    ok.assign(N, 1); for (auto& q : g0) { vector<int> z; for (u64 x : q) z.push_back(look(x)); G.push_back(z); } vector<int> Pi; if (sub) for (u64 x : I) Pi.push_back(look(x));
    vector<int> C; for (u64 x : I) { int i = look(x); if (!isS[i]) C.push_back(i); } if (!load(C)) { printf("E initial set not derivable\n"); return 1; } for (bool ch = true; ch;) { ch = false; for (int v : vector<int>(lst)) if (in[v] && rem(v)) ch = true; } C = cur();
    int st = cnt, best = cnt, bad = 0; set<vector<int>> seen; double t0 = now(); long ev = 0, nc = 0; double tb = 0; map<int, int> ends; vector<int> C0 = C;
    while (now() - t0 < secs) { if (sub && !G.empty()) { ok.assign(N, 0); int n = 0; for (int v : Pi) ok[v] = 1; for (int v : C) ok[v] = 1; for (int t = 0; t < 200 && n < sub; t++) { auto& g = G[min<size_t>(G.size() - 1, lower_bound(GW.begin(), GW.end(), R.u() * GW.back()) - GW.begin())]; for (int v : g) if (!ok[v]) ok[v] = 1, n++; } }
        load(C); double c0 = now(), lam = hi; double fr = 0;
        for (long it = 0;; it++) { if (!(it & 255)) { fr = (now() - c0) / cyc; if (fr >= 1) break; lam = hi * pow(lo / hi, fr); }
            double A = lam * add_.size(), B = lst.size(); if (R.u() * (A + B) < A) addV(add_[R.n(add_.size())]); else if (!lst.empty()) rem(lst[R.n(lst.size())]); ev++; }
        for (bool ch = true; ch;) { ch = false; auto l = lst; for (size_t i = l.size(); i > 1; i--) swap(l[i - 1], l[R.n(i)]); for (int v : l) if (in[v] && rem(v)) ch = true; }
        nc++; ends[cnt - st]++; if (!check()) { bad++; continue; }
        if (cnt < best) { best = cnt; seen.clear(); tb = now() - t0; } if (cnt == best && best < st && seen.size() < 40) { auto x = cur(); if (seen.insert(x).second) { printf("S %d", cnt); for (int v : x) printf(" %llu", V[v]); puts(""); fflush(stdout); } }
        if (chain && cnt <= (int)C.size()) C = cur(); }
    int dr = 0; for (int v : C) dr += !binary_search(C0.begin(), C0.end(), v); printf("E start %d best %d at %.1f s | pool %d recipes %zu | coolings %ld events %.1fM bad %d drift %d | ends", st, best, tb, N, nr, nc, ev / 1e6, bad, dr); for (auto& e : ends) printf(" %+d:%d", e.first, e.second); puts("");
}

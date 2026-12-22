// barrier: how much longer must a program become on the way from value set A to a known shorter value set B?
// Path = add values of B (each derivable at that moment), remove values of A whose loss keeps everything derivable. Registers ignored.
// mode 1: stop at the first state shorter than A (unrelated differences between A and B do not count); mode 0: go all the way to B.
// Beam search for the path with the smallest maximum size -> upper bound on the barrier (max size on the path - |A|).
// stdin: per puzzle "id L ns starts.. nt targets.. na A.. nb B..".  build: g++ -O3 -march=native -std=c++20 -w src/barrier.cpp -o bin/barrier
#include <bits/stdc++.h>
using namespace std; typedef unsigned long long u64; typedef bitset<384> BS;
int main(int argc, char** argv) {
    int W = argc > 1 ? atoi(argv[1]) : 40; bool first = argc > 2 && atoi(argv[2]); string id; u64 L; mt19937_64 rg(1);
    while (cin >> id >> L) { auto rd = [&]() { int n; cin >> n; vector<u64> v(n); for (auto& x : v) cin >> x; return v; }; auto s = rd(), t = rd(), A = rd(), B = rd();
        vector<u64> V; map<u64, int> ix; auto put = [&](u64 v) { if (!ix.count(v)) { ix[v] = V.size(); V.push_back(v); } return ix[v]; };
        for (auto v : s) put(v); int ns = V.size(); for (auto v : A) put(v); int nA = V.size(); for (auto v : B) put(v); int N = V.size();
        vector<char> inA(N, 0), inB(N, 0), isT(N, 0); for (int i = 0; i < ns; i++) inA[i] = inB[i] = 1; for (auto v : A) inA[ix[v]] = 1; for (auto v : B) inB[ix[v]] = 1; for (auto v : t) isT[ix[v]] = 1;
        vector<vector<array<int, 2>>> inc(N); int one = ix.count(1) ? ix[1] : -1;
        auto tri = [&](int a, int b, int c) { if (a == b) { inc[a].push_back({a, c}); return; } inc[a].push_back({b, c}); inc[b].push_back({a, c}); inc[c].push_back({a, b}); inc[a].push_back({c, b}); inc[b].push_back({c, a}); inc[c].push_back({b, a}); };
        for (int i = 0; i < N; i++) for (int j = i; j < N; j++) { auto q = ix.find(V[i] + V[j]); if (q != ix.end()) tri(i, j, q->second); if (V[i] > 1 && V[j] > 1 && V[i] <= L / V[j]) { q = ix.find(V[i] * V[j]); if (q != ix.end()) tri(i, j, q->second); } }
        auto closed = [&](const BS& S) { static int que[400]; BS d; int qt = 0; for (int i = 0; i < ns; i++) d[i] = 1, que[qt++] = i; if (one >= 0 && S[one] && !d[one]) d[one] = 1, que[qt++] = one;
            for (int h = 0; h < qt; h++) for (auto& e : inc[que[h]]) if (d[e[0]] && S[e[1]] && !d[e[1]]) d[e[1]] = 1, que[qt++] = e[1]; return d == S; };
        auto derivable = [&](const BS& S, int v) { if (v == one) return true; for (auto& e : inc[v]) if (S[e[0]] && S[e[1]] && e[0] != v && e[1] != v) return true; for (int i = 0; i < N; i++) if (S[i] && V[i] * 2 == V[v] || S[i] && V[i] <= 4000000000ULL && V[i] * V[i] == V[v]) return true; return false; };
        BS a, b; for (int i = 0; i < N; i++) a[i] = inA[i], b[i] = inB[i]; if (!closed(a) || !closed(b)) { printf("%s NOTCLOSED\n", id.c_str()); continue; }
        vector<int> Ao, Bo; for (int i = 0; i < N; i++) { if (inA[i] && !inB[i]) Ao.push_back(i); if (inB[i] && !inA[i]) Bo.push_back(i); }
        auto strip = [&](BS S) { auto o = Ao; shuffle(o.begin(), o.end(), rg); for (bool ch = true; ch;) { ch = false; for (int u : o) if (S[u]) { S[u] = 0; if (closed(S)) ch = true; else S[u] = 1; } } return S; };
        struct St { BS S; int mx; double h; }; vector<St> bm{{strip(a), (int)a.count(), 0}}; int base = a.count(), res = -1; BS win;
        for (int d = 0; d <= (int)Bo.size() && res < 0; d++) { vector<St> nx; unordered_set<size_t> seen; for (auto& x : bm) { if (first ? (int)x.S.count() < base : (x.S & b) == b) { if (res < 0 || x.mx < res) { res = x.mx; win = x.S; } continue; }
                for (int v : Bo) if (!x.S[v] && derivable(x.S, v)) { BS S = x.S; S[v] = 1; int m = max(x.mx, (int)S.count()); size_t hh = hash<BS>()(S); if (!seen.insert(hh).second) continue; S = strip(S); double ready = 0; nx.push_back({S, m, m * 100.0 + S.count() + (rg() % 100) / 200.0}); } }
            if (res >= 0) break; sort(nx.begin(), nx.end(), [](auto& p, auto& q) { return p.h < q.h; }); bm.clear(); set<string> uq; for (auto& x : nx) { if ((int)bm.size() >= W) break; if (uq.insert(x.S.to_string()).second) bm.push_back(x); } if (bm.empty()) break; }
        // does the straight way (add everything first) bound it?
        int out = Ao.size(), in = Bo.size(); if (first && res >= 0) { out = (a & ~win).count(); in = (win & ~a).count(); }
        printf("%s A %d B %d replaced %d new %d barrier %d\n", id.c_str(), base - ns, (int)b.count() - ns, out, in, res < 0 ? -1 : res - base); fflush(stdout); }
}

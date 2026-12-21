// hidden: recover hidden generator values by factoring targets with small offsets.
// For every target t and offset r in [-W, W] (t - r >= 2), factor t - r (Pollard rho) and list its divisors in
// [DMIN, DMAX]. A divisor d that divides (t - r) for several different targets is a candidate hidden value
// (targets = d * q + r). Output: one line per candidate with >= MINSUP supporting targets:
//   H d support  t1:r1:q1 t2:r2:q2 ...
// Input (stdin): one puzzle per line: id ntargets t1 .. tn  (then the tool reads W DMIN DMAX MINSUP from argv)
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef __uint128_t u128;
static u64 mulmod(u64 a, u64 b, u64 m) { return (u128)a * b % m; }
static u64 powmod(u64 a, u64 e, u64 m) { u64 r = 1; a %= m; while (e) { if (e & 1) r = mulmod(r, a, m); a = mulmod(a, a, m); e >>= 1; } return r; }
static bool isPrime(u64 n) {
    if (n < 2) return false; for (u64 p : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { if (n % p == 0) return n == p; }
    u64 d = n - 1; int s = 0; while (!(d & 1)) { d >>= 1; s++; }
    for (u64 a : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { u64 x = powmod(a, d, n); if (x == 1 || x == n - 1) continue;
        bool ok = false; for (int i = 1; i < s; i++) { x = mulmod(x, x, n); if (x == n - 1) { ok = true; break; } } if (!ok) return false; }
    return true;
}
static mt19937_64 rng(7);
static u64 rho(u64 n) {
    if (n % 2 == 0) return 2;
    while (true) { u64 x = rng() % (n - 2) + 2, y = x, c = rng() % (n - 1) + 1, d = 1, q = 1, ys = 0; int m = 64;
        auto f = [&](u64 v) { return (mulmod(v, v, n) + c) % n; };
        for (u64 r = 1; d == 1; r <<= 1) { x = y; for (u64 i = 0; i < r; i++) y = f(y);
            for (u64 k = 0; k < r && d == 1; k += m) { ys = y; for (u64 i = 0; i < min<u64>(m, r - k); i++) { y = f(y); q = mulmod(q, x > y ? x - y : y - x, n); } d = gcd(q, n); } }
        if (d == n) { do { ys = f(ys); d = gcd(x > ys ? x - ys : ys - x, n); } while (d == 1); }
        if (d != n) return d; }
}
static void factor(u64 n, vector<u64>& f) {
    if (n == 1) return;
    for (u64 p : {2ULL, 3ULL, 5ULL, 7ULL, 11ULL, 13ULL, 17ULL, 19ULL, 23ULL, 29ULL, 31ULL, 37ULL, 41ULL, 43ULL, 47ULL}) while (n % p == 0) { f.push_back(p); n /= p; }
    if (n == 1) return; if (isPrime(n)) { f.push_back(n); return; }
    u64 d = rho(n); factor(d, f); factor(n / d, f);
}
int main(int argc, char** argv) {
    long long W = argc > 1 ? atoll(argv[1]) : 2000; u64 DMIN = argc > 2 ? strtoull(argv[2], 0, 10) : 1000, DMAX = argc > 3 ? strtoull(argv[3], 0, 10) : 10000000000ULL;
    int MINSUP = argc > 4 ? atoi(argv[4]) : 3;
    string id; size_t n;
    while (cin >> id >> n) {
        vector<u64> T(n); for (auto& t : T) cin >> t;
        struct E { u64 d; unsigned ti; long long r; };
        vector<E> all;
        for (unsigned ti = 0; ti < n; ti++) for (long long r = -W; r <= W; r++) {
            u64 t = T[ti]; if ((long long)t - r < 2) continue; u64 m = t - r;
            vector<u64> f; factor(m, f); sort(f.begin(), f.end());
            vector<pair<u64, int>> pe; for (u64 p : f) { if (!pe.empty() && pe.back().first == p) pe.back().second++; else pe.push_back({p, 1}); }
            vector<u64> divs{1};
            for (auto [p, e] : pe) { size_t sz = divs.size(); u64 pk = 1;
                for (int k = 1; k <= e; k++) { pk *= p; for (size_t i = 0; i < sz; i++) { u128 v = (u128)divs[i] * pk; if (v <= DMAX) divs.push_back((u64)v); } }
                if (divs.size() > 4096) break; }
            for (u64 d : divs) if (d >= DMIN && d <= DMAX && d < m) all.push_back({d, ti, r});
        }
        sort(all.begin(), all.end(), [](const E& a, const E& b) { return a.d != b.d ? a.d < b.d : (a.ti != b.ti ? a.ti < b.ti : llabs(a.r) < llabs(b.r)); });
        int cnt = 0;
        for (size_t i = 0; i < all.size();) {
            size_t j = i; vector<E> g;
            while (j < all.size() && all[j].d == all[i].d) { if (g.empty() || g.back().ti != all[j].ti) g.push_back(all[j]); j++; }
            if ((int)g.size() >= MINSUP) { cnt++;
                cout << "H " << id << " " << all[i].d << " " << g.size();
                for (auto& e : g) cout << " " << T[e.ti] << ":" << e.r << ":" << (T[e.ti] - e.r) / all[i].d;
                cout << "\n"; }
            i = j;
        }
        cerr << id << ": " << all.size() << " divisor hits, " << cnt << " candidates with support >= " << MINSUP << "\n";
    }
}

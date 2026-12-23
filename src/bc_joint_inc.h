// Joint Bos-Coster move for fleongg's slow-cooling engine (gcg.cpp, Apache 2.0). Included inside struct GC.
// Two required values X1, X2 (X2 usually a neighbour of X1 in size: the Bos-Coster "approximation" pairing) are rebuilt
// together through one shared new value y:
//   X1 = y o k  or  X1 = (y o k) o k'      and the same for X2, with k, k' in K (the set without the two cones),
// and y itself in K, S1(K) (one new value) or S2 (two new values, via s2of).
// The single-target near-miss moves (rebuildMove, deepNear) already cover Division / Approximation for one value;
// the GPU-only multi move covers groups. This is the CPU version of "one shared partner for two values".
// Config key: bc = share of the time spent in this move (0 = off).
int bcK2 = 48, bcOff = 0; double bcShare = 0; ll bcN = 0, bcPairs = 0, bcHits = 0, bcOffers = 0, bcAcc = 0, bcGain = 0, bcNeg = 0; u64 bcCyc = 0;
static const int BCB = 19; vector<u64> bcKey, bcMid; vector<u32> bcSt; u32 bcStamp = 0;
inline void bcPut(u64 y, u64 m) { const u32 msk = (1u << BCB) - 1; size_t i = mix64(y) & msk; int n = 0;
    while (bcSt[i] == bcStamp) { if (bcKey[i] == y) return; i = (i + 1) & msk; if (++n > 64) return; } bcSt[i] = bcStamp; bcKey[i] = y; bcMid[i] = m; }
inline bool bcGet(u64 y, u64& m) const { const u32 msk = (1u << BCB) - 1; size_t i = mix64(y) & msk; int n = 0;
    while (bcSt[i] == bcStamp) { if (bcKey[i] == y) { m = bcMid[i]; return true; } i = (i + 1) & msk; if (++n > 64) return false; } return false; }
// all (y, mid) with X = y o k (mid = 0) or X = mid o k', mid = y o k (k, k' in K). Returns false if X is free (0-cost) already.
template <class F> bool bcInv(u64 X, F f) {
    bool zero = false;
    for (int i = 0; i < nk && !zero; i++) invOps(X, kv[i], L, [&](u64 w, int) {
        if (w < 2 || w == X) return; if (inKv(w)) { zero = true; return; }
        f(w, 0);
        for (int j = 0; j < nk && j < bcK2; j++) invOps(w, kv[(j + bcOff) % nk], L, [&](u64 y, int) { if (y >= 2 && y != X && y != w) f(y, w); });
    });
    return !zero;
}
void bcMove() {
    u64 c0t = __rdtsc(); bcN++;
    if (nal < 8) { bcCyc += __rdtsc() - c0t; return; }
    int i1 = (int)rng(nal), guard = 0; while ((fre(al[i1]) || av[i1] < (1ULL << 20)) && ++guard < 50) i1 = (int)rng(nal);
    int i2 = rng.u() < 0.7 ? i1 + (int)rng(7) - 3 : (int)rng(nal);       // mostly a neighbour in size (Bos-Coster approximation)
    if (i2 < 0 || i2 >= nal || i2 == i1) { bcCyc += __rdtsc() - c0t; return; }
    int x1 = al[i1], x2 = al[i2];
    if (fre(x1) || fre(x2) || av[i2] < (1ULL << 20) || !(anyRm(x1) || anyRm(x2))) { bcCyc += __rdtsc() - c0t; return; }
    bool up1 = gcMode ? rng.u() < gcUp : false;
    int f = computeRmMulti({x1, x2}, 2 * oRmCap);
    if (f < 2) { releaseRm(); bcCyc += __rdtsc() - c0t; return; }
    bcPairs++;
    syncPairs(); closureK(); loadK(); const u64 X1 = val[x1], X2 = val[x2]; genS1(X1);
    if (bcKey.empty()) { bcKey.assign(1u << BCB, 0); bcMid.assign(1u << BCB, 0); bcSt.assign(1u << BCB, 0); }
    if (++bcStamp == 0) { fill(bcSt.begin(), bcSt.end(), 0); bcStamp = 1; }
    const int allow = up1 ? 1 : 0; int bestNet = 99, ties = 0; vector<u64> best_;
    auto stateOf = [&](u64 v, int& c, int& kept) { int s = look(v); if (s < 0) c++; else if (gone[s]) kept++; };
    bcOff = (int)rng(max(1, nk));
    bool ok1 = bcInv(X1, [&](u64 y, u64 m) { bcPut(y, m); });
    if (ok1) bcInv(X2, [&](u64 y, u64 m2) {
        u64 m1; if (y == X1 || y == X2 || !bcGet(y, m1)) return; bcHits++;
        if (m1 == X2 || m2 == X1) return;
        u64 pl[6]; int n = 0;
        if (!inKv(y)) { if (inS1x(y)) pl[n++] = y; else { u64 w = s2of(y); if (!w) return; pl[n++] = w; pl[n++] = y; } }
        if (m1) pl[n++] = m1; if (m2 && m2 != m1) pl[n++] = m2;
        int c = 0, kept = 0; for (int i = 0; i < n; i++) stateOf(pl[i], c, kept);
        if (c == 0 && kept == n) return;                                    // only old values: the old way
        int net = c - (f - kept); bcOffers++;
        if (net > allow) return;
        if (net < bestNet) { bestNet = net; ties = 1; best_.assign(pl, pl + n); } else if (net == bestNet && rng(++ties) == 0) best_.assign(pl, pl + n);
    });
    vector<int> Rm = rb.Rm; releaseRm();
    if (best_.empty()) { bcCyc += __rdtsc() - c0t; return; }
    ll cb = cost(); bool ok = applyPlan(x1, Rm, best_, allow);
    if (ok) { bcAcc++; bcGain += cb - cost(); if (cost() < cb) bcNeg++; }
    bcCyc += __rdtsc() - c0t;
}

// included inside struct Walker (after deep_inc.h): JOINT repair move for the slow-cooling engine (exp 26).
// Free 2-3 values that depend on one helper h together (so h itself is released), then rebuild all of them with the
// fewest new values. K = what is still derivable, S1 = one op over K, C(x) = { w : x = k o w, k in K }.
// Plans: 1 separate repairs   2 one shared new value w in C(x) n C(y)   3 w in C(x), y = w o s with s in S1   4 y built from x
double oJ = 0; ll jTry = 0, jHeavy = 0, jOpt = 0, jHit[5] = {}, jAcc[5] = {}, jGain[5] = {}; double jCyc = 0;
struct JP { u64 v[4]; int n = 0, kind = 0; bool full = false; void add(u64 x) { for (int i = 0; i < n; i++) if (v[i] == x) return; if (n < 4) v[n++] = x; else full = true; } };
unordered_map<u64, pair<int, u64>> jc;                          // w -> (cost 0..2 or 9, w1 for cost 2)
pair<int, u64> jcost(u64 w) {                                   // new values needed to have w
    if (inKv(w)) return {0, 0};
    auto it = jc.find(w); if (it != jc.end()) return it->second;
    pair<int, u64> r{9, 0};
    if (inS1x(w)) r = {1, 0};
    else {
        const Z HV = zset(w * HC), V = zset(w); const u64 Lw = L / w; int ties = 0;
        auto got = [&](u64 w1) { if (w1 > 1 && w1 <= L && w1 != w && !freeV(w1) && inS1v(w1) && rng(++ties) == 0) r = {2, w1}; };
        for (int i = 0; i < nk; i += 8) {
            unsigned t = tailMask(nk - i); Z hy = _mm512_loadu_si512(kh + i);
            unsigned m = flt16(sf, fw, _mm512_add_epi64(hy, HV), _mm512_sub_epi64(HV, hy)) & (t | t << 8);
            for (; m; m &= m - 1) { int l = __builtin_ctz(m); u64 k = kv[i + (l & 7)]; if (l < 8) got(w + k); else if (k != w) got(w > k ? w - k : k - w); }
            // |w - k| for k > w hashes to the negated key; look it up as k - w
            unsigned mn = flt8(sf, fw, _mm512_sub_epi64(hy, HV)) & t; for (; mn; mn &= mn - 1) { u64 k = kv[i + __builtin_ctz(mn)]; if (k > w) got(k - w); }
            if (kv[i] <= Lw) { unsigned mp = flt8(sf, fw, _mm512_mullo_epi64(hy, V)) & t; for (; mp; mp &= mp - 1) { u64 k = kv[i + __builtin_ctz(mp)]; if (k > 1 && k <= Lw) got(w * k); } }
        }
        for (int i = 0; i < nk && kv[i] <= w / 2; i++) if (kv[i] > 1 && w % kv[i] == 0 && flt1(sf, fw, (w / kv[i]) * HC)) got(w / kv[i]);
    }
    jc[w] = r; return r;
}
inline bool freeV(u64 v) const { for (u64 x : rb.Xs) if (x == v) return true; return false; }
void jput(JP& p, u64 w, const pair<int, u64>& c) { if (c.first == 2) p.add(c.second); if (c.first) p.add(w); }
bool jointMove() {
    jTry++; vector<int> xs; int f = 0; bool ok = false;
    for (int g = 0; g < 6 && !ok; g++) {
        int h = al[rng(nal)]; if (fre(h) || !removable(h)) continue;
        xs.clear(); for (int i = 0; i < nal && xs.size() < 4; i++) { int y = al[i], t = sup[y]; if (y != h && t >= 0 && !fre(y) && (ta[t] == h || tb[t] == h || tc[t] == h)) xs.push_back(y); }
        if (xs.size() < 2 || xs.size() > 3) continue;
        f = computeRmMulti(xs, 9); if (gone[h] && f >= 2) { ok = true; break; }
        releaseRm();
    }
    if (!ok) return false;
    const bool up1 = gcMode ? rng.u() < gcUp : false; const int lim = min(4, f + (up1 ? 1 : 0)), n = (int)xs.size();
    jHeavy++; syncPairs(); closureK(); loadK(); genS1(rb.X); jc.clear();
    const vector<u64> X = rb.Xs; vector<vector<u64>> C(n);
    for (int i = 0; i < n; i++) { for (int j = 0; j < nk; j++) invOps(X[i], kv[j], L, [&](u64 w, int) { if (w > 1 && !freeV(w)) C[i].push_back(w); }); sort(C[i].begin(), C[i].end()); C[i].erase(unique(C[i].begin(), C[i].end()), C[i].end()); }
    vector<vector<JP>> one1(n); vector<vector<JP>> two(n * n);       // plans for one value / for a pair i < j
    auto keep = [&](vector<JP>& v, JP p) { if (p.full || p.n > lim) return; if (v.size() < 40) v.push_back(p); else { int q = (int)rng(v.size()); if (p.n <= v[q].n) v[q] = p; } };
    for (int i = 0; i < n; i++) for (u64 w : C[i]) { auto c = jcost(w); if (c.first <= 2) { JP p; p.kind = 1; jput(p, w, c); keep(one1[i], p); } }
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { if (i == j) continue; auto& T = two[min(i, j) * n + max(i, j)];
        if (i < j) { vector<u64> I; set_intersection(C[i].begin(), C[i].end(), C[j].begin(), C[j].end(), back_inserter(I)); for (u64 w : I) { auto c = jcost(w); if (c.first <= 2) { JP p; p.kind = 2; jput(p, w, c); keep(T, p); } } }
        for (u64 w : C[i]) { auto c = jcost(w); if (c.first < 1 || c.first > 2) continue;
            invOps(X[j], w, L, [&](u64 s, int) { if (s > 1 && s != w && !freeV(s) && (inKv(s) || inS1x(s))) { JP p; p.kind = 3; jput(p, w, c); if (!inKv(s)) p.add(s); keep(T, p); } });
            if (c.first == 2) { u64 w1 = c.second; invOps(X[j], w1, L, [&](u64 s, int) { if (s > 1 && s != w && !freeV(s) && (inKv(s) || inS1x(s))) { JP p; p.kind = 3; jput(p, w, c); if (!inKv(s)) p.add(s); keep(T, p); } }); } }
        invOps(X[j], X[i], L, [&](u64 s, int) { if (s <= 1 || freeV(s)) return; auto c = jcost(s); if (c.first <= 2) for (auto& q : one1[i]) { JP p = q; p.kind = 4; jput(p, s, c); keep(T, p); } }); }
    JP best_; int bestC = 99, ties = 0;
    auto offer = [&](const JP& p) { if (p.full || p.n > lim) return; jOpt++; int c = 0, kept = 0; for (int i = 0; i < p.n; i++) { int s = look(p.v[i]); if (s < 0) c++; else if (gone[s]) kept++; }
        if (c == 0) return; int net = c - (f - kept); if (net < bestC) { bestC = net; ties = 0; } if (net == bestC && rng(++ties) == 0) best_ = p; };     // c == 0: the old way
    auto join = [&](const JP& a, const JP& b) { JP p = a; if (p.kind == 1) p.kind = b.kind; for (int i = 0; i < b.n; i++) p.add(b.v[i]); offer(p); };
    if (n == 2) { for (auto& p : two[1]) offer(p); for (auto& a : one1[0]) for (auto& b : one1[1]) join(a, b); }
    else {
        for (int k = 0; k < 3; k++) { int i = k == 0 ? 1 : 0, j = k == 2 ? 1 : 2; for (auto& a : two[i * n + j]) for (auto& b : one1[k]) join(a, b); }
        if (one1[0].size() && one1[1].size() && one1[2].size()) for (auto& a : one1[0]) for (auto& b : one1[1]) { JP p = a; for (int i = 0; i < b.n; i++) p.add(b.v[i]); if (!p.full && p.n <= lim) for (auto& c : one1[2]) join(p, c); }
    }
    vector<int> Rm = rb.Rm; releaseRm();
    if (bestC > (up1 ? 1 : 0)) return false;
    int x0 = xs[0]; for (int x : xs) if (posv[x] < posv[x0]) x0 = x;
    vector<u64> plan(best_.v, best_.v + best_.n); jHit[best_.kind]++; ll c0 = cost(); bool r = applyPlan(x0, Rm, plan, up1 ? 1 : 0); if (r) { jAcc[best_.kind]++; jGain[best_.kind] += c0 - cost(); } return r;
}

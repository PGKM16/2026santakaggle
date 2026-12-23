    // Genetic algorithm over value sets (plan=6), included inside struct GC.  See tools/build_ga.py and PLAN.md (exp G1...).
    // individual = pruned value set WITH a 48-register program. mutation = short cooling (s = rhs -> slo, bt seconds) of one member.
    // xs: partition crossover child x own parent; xp: child x another member; both = short cooling whose adds come only from the
    // union of the two sets, so every differing part is chosen on its own (as GPX for the TSP), also when the child is longer.
    // gp: share of adds during mutation that come from the gene pool (values of the last gk offspring and of the population).
    const vector<u64>* gaU = nullptr; double gaP = 0; vector<u64> gaPool; string gaFile = getenv("GA_POOL") ? getenv("GA_POOL") : "";
    string gaGf = getenv("GA_GENES") ? getenv("GA_GENES") : ""; vector<u64> genes; double gaXg = 0; ll gG = 0, gGb = 0, gGw = 0;   // extra gene list per puzzle; xg = chance of a cooling whose adds come only from it
    int gaN = 1, gaK = 40; double gaIn = 0, gaBr = 0; double gaXs = 0, gaXp = 0, gaXt = 0.15, gaXh = 2, gaGp = 0, gaPl = 0.3, gaBt = 1, gaMut = 1, gaSl = 3;
    struct Ind { vector<u64> S, H; int c; vector<Ins> prog; };
    ll gM = 0, gMwin = 0, gMtie = 0, gUnfit = 0, gX[2] = {0, 0}, gXb[2] = {0, 0}, gXw[2] = {0, 0}, gXn[2] = {0, 0}, gHist[12] = {}; double gTx = 0, gTp = 0, gFirst = -1; string gLog;
    static vector<u64> sorted(vector<u64> v) { sort(v.begin(), v.end()); return v; }
    // values of A, then those of B that can be derived from the starts, A and earlier ones (at most gaMax new ones, random choice)
    int gaMax = 250;
    vector<u64> unite(const vector<u64>& A, const vector<u64>& B) {
        vector<u64> U = A, W; unordered_set<u64> in(A.begin(), A.end()); in.insert(P.start.begin(), P.start.end()); vector<u64> all(in.begin(), in.end()); for (u64 v : B) if (!in.count(v)) W.push_back(v);
        if ((int)W.size() > gaMax) { for (int i = 0; i < gaMax; i++) swap(W[i], W[i + rng(W.size() - i)]); W.resize(gaMax); }
        for (bool ch = true; ch && !W.empty();) { ch = false; size_t k = 0; for (u64 v : W) { bool ok = v == 1; for (size_t q = 0; q < all.size() && !ok; q++) invOps(v, all[q], L, [&](u64 w, int) { if (w != v && in.count(w)) ok = true; }); if (!ok) ok = v % 2 == 0 && in.count(v / 2); if (!ok) { u64 r = (u64)llround(sqrtl((long double)v)); ok = r * r == v && in.count(r); }
            if (ok) { in.insert(v); all.push_back(v); U.push_back(v); ch = true; } else W[k++] = v; } W.resize(k); }
        return U; }
    // crossover: start from the whole union A + B, adds only from it, and let a short cooling decide what to drop
    int recombine(const vector<u64>& A, const vector<u64>& B) {
        double t0 = clk(); vector<u64> U = unite(A, B); double r = rbShare, pl = pRbL, sh = shrShare; rbShare = 0; shrShare = 0;
        if (!loadSet(U)) { gBad++; loadSet(A); } else { gaU = &U; coolLoop(clk(), gaXt, gaXh, 0.02); gaU = nullptr; } rbShare = r; pRbL = pl; shrShare = sh; gcMode = false; pruneAll(-1); gTx += clk() - t0; return cost(); }
    ll gBad = 0; double gIniT = 0;
    void runGA(double secs) {
        if (!gaGf.empty()) { ifstream f(gaGf); string l; while (getline(f, l)) { istringstream is(l); string id; is >> id; if (id != P.id) continue; u64 v; while (is >> v) genes.push_back(v); } }
        double t0 = clk(); shrShare = 0; best = cost(); bestSet = curSetOrdered(); startLen = best; vector<Ind> pop; Ind I0{bestSet, sorted(bestSet), best, {}}; pop.push_back(I0); deque<vector<u64>> rec;
        if (!gaFile.empty()) { ifstream f(gaFile); string l; while (getline(f, l)) { istringstream is(l); string id; is >> id; if (id != P.id) continue; vector<u64> S; u64 v; while (is >> v) S.push_back(v); if (!loadSet(S)) continue; gcMode = false; pruneAll(-1); int c = cost(); auto H = sorted(curSetOrdered()); bool dup = false; for (auto& q : pop) dup |= q.H == H; if (dup || c > best + gaSl) continue; pop.push_back({curSetOrdered(), H, c, {}}); } }
        if (gaIn > 0) {   // from scratch: gaN independent hot coolings (shi -> slo) of the start share gaIn of the time and form the population
            pop.clear(); gIniT = secs * gaIn / gaN; vector<u64> C = I0.S; double s1 = shi;
            if (gaBr > 0) { double f = log(shi / gaBr) / log(shi / slo), T = secs * gaIn / (f + (1 - f) * gaN); loadSet(C); coolLoop(clk(), T * f, shi, gaBr); C = curSetOrdered(); s1 = gaBr; gIniT = T * (1 - f); }   // siblings: one trunk down to s = br, then gaN branches at the same cooling speed
            for (int q = 0; q < gaN; q++) { loadSet(C); coolLoop(clk(), gIniT, s1, slo); gcMode = false; pruneAll(-1); vector<Ins> out; place(out, 1.0, 1 << 30); int c = cost(); auto S = curSetOrdered(); pop.push_back({S, sorted(S), c, out}); gLog += " i" + to_string(c); { set<u64> z(pop[0].S.begin(), pop[0].S.end()); int n = 0; for (u64 v : S) n += z.count(v); gLog += "/" + to_string(100 * n / (int)S.size()); } if (c < best && !out.empty()) { best = c; bestProg = out; bestSet = S; } } }
        int seeds = (int)pop.size(); while ((int)pop.size() < gaN) pop.push_back(I0);
        auto consider = [&](int i) {   // current state replaces member i if it is not longer, new, and has a program
            int c = cost(); auto S = curSetOrdered(); auto H = sorted(S); if (c > pop[i].c) return 0; for (auto& q : pop) if (q.H == H) return 0;
            vector<Ins> out; double t = clk(); bool fit = place(out, gaPl, 1 << 30); gTp += clk() - t; if (!fit) { gUnfit++; if (c < best) noteRaw(c, S, best); return 0; }
            int w = c < pop[i].c ? 2 : 1; pop[i] = {S, H, c, out};
            if (c < best) { best = c; bestProg = out; bestSet = S; gLog += " " + to_string(c) + "@" + to_string((int)(clk() - t0)); }
            return w; };
        auto fresh = [&]() { set<u64> s; for (auto& q : pop) s.insert(q.S.begin(), q.S.end()); for (auto& r : rec) s.insert(r.begin(), r.end()); s.insert(genes.begin(), genes.end()); gaPool.assign(s.begin(), s.end()); };
        while (clk() - t0 < secs - 0.3) {
            int i = (int)rng(pop.size()); { int j = (int)rng(pop.size()); if (pop[j].c < pop[i].c) i = j; }   // binary tournament
            vector<u64> A = pop[i].S, M; int ca = pop[i].c, cm;
            if (rng.u() < gaMut) {
                if (gaGp > 0) { fresh(); gaP = gaGp; } loadSet(A); coolLoop(clk(), min(gaBt, secs - (clk() - t0)), rhS, slo); gaP = 0; gcMode = false; pruneAll(-1); gM++; M = curSetOrdered(); cm = cost(); gHist[min(11, max(0, cm - ca + 2))]++;
                rec.push_back(M); if ((int)rec.size() > gaK) rec.pop_front(); int r = consider(i); gMwin += r == 2; gMtie += r == 1; if (r) { A = pop[i].S; ca = pop[i].c; }
            } else { M = A; cm = ca; }
            if (genes.size() && rng.u() < gaXg) { gG++; int c = recombine(M, genes); gGb += c < min(ca, cm); int r = consider(i); gGw += r == 2; if (r) { A = pop[i].S; ca = pop[i].c; } }
            for (int k = 0; k < 2; k++) { double pr = k ? gaXp : gaXs; if (rng.u() >= pr) continue; vector<u64> B; int cb;
                if (k == 0) { if (cm < 0 || M == A) continue; B = A; cb = ca; } else { if (pop.size() < 2) continue; int j = (int)rng(pop.size() - 1); j += j >= i; B = pop[j].S; cb = pop[j].c; if (pop[j].H == sorted(M)) continue; }
                gX[k]++; int c = recombine(cb <= cm ? B : M, cb <= cm ? M : B); gXb[k] += c < min(cb, cm); auto H = sorted(curSetOrdered()); gXn[k] += c == min(cb, cm) && H != sorted(M) && H != sorted(B);
                int r = consider(i); gXw[k] += r == 2; if (r) { A = pop[i].S; ca = pop[i].c; } }
        }
        loadSet(bestSet); ends.push_back(best); set<u64> a(I0.S.begin(), I0.S.end()), u; double kp = 0; for (auto& q : pop) { int n = 0; for (u64 v : q.S) { n += a.count(v); u.insert(v); } kp += (double)n / q.S.size() / pop.size(); }
        printf("  GA seeds %d mut %lld win %lld tie %lld unfit %lld | xself n %lld shorter %lld win %lld newtie %lld | xpop n %lld shorter %lld win %lld newtie %lld | graft n %lld shorter %lld win %lld bad %lld | kept %.2f popvalues %zu | tx %.1f tp %.1f | delta-2..", seeds, gM, gMwin, gMtie, gUnfit, gX[0], gXb[0], gXw[0], gXn[0], gX[1], gXb[1], gXw[1], gXn[1], gG, gGb, gGw, gBad, kp, u.size(), gTx, gTp); for (ll h : gHist) printf(" %lld", h); printf(" | log%s\n", gLog.c_str());
    }

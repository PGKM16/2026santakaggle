// regwalk: slow cooling over PROGRAMS that always fit the register file.
// State = ordered list of values, each with a chosen derivation from earlier values. Every accepted move keeps the number of live
// registers <= R at every step, so every state is a valid program and nothing has to be placed afterwards.
// Moves: add a spare value (rate s), remove a value whose users can switch to other operands (rate 1 each), relocate a value in the
// order, switch a derivation. s is cooled geometrically hi -> lo in blocks; each block continues from the last accepted program.
// Value tables, triples and the candidate table come from fleongg's slow-cooling engine (engine.h, Apache 2.0), not redistributed here.
// Rebuild move: free the private helpers of one value x, search all ways to derive x with 1-2 new values from what stands before the
// first user of x (search code: walk.h), place the new values at random fitting positions. Without this move nothing melts (exp 30).
// build: python tools/build_regwalk.py
#include "walk.h"
struct Cfg { map<string, double> kv; double get(const string& k, double d) const { auto it = kv.find(k); return it == kv.end() ? d : it->second; } };
struct Job { string id; double secs; u64 seed; vector<Ins> prog; };
struct RW : Walker {
    int seq[MV], n = 0, pos[MV], dA[MV], dB[MV], last[MV], die_[MV + 1]; int REG = 48, soft = 3; double beta = 0.2; int kOrd = 6, kDer = 2;
    ll nAdd = 0, nAddRej = 0, nUseless = 0, nRem = 0, nRemRej = 0, nMove = 0, nMoveAcc = 0, nDer = 0, nDerAcc = 0, nBlk = 0, nAcc = 0, nTie = 0; int best = 0, start = 0; vector<Ins> bestProg; double tBest = 0, t0 = 0; vector<int> ends;
    struct Snap { vector<array<u64, 3>> v; };   // value, operand values
    RW(const Puzzle& p, u64 seed) : Walker(p, seed) { gcMode = true; tset.insert(p.targets.begin(), p.targets.end()); }
    bool keepU = true; int curOv = 0, r0 = 48; double rf = 0.5; ll nSqueeze = 0, nUnfit = 0;   // register ramp: limit r0 -> 48 over the first rf of a block; overflow may never grow
    int press = 0;      // soft pressure of the last liveness call
    // max registers over R (0 = fits); press = sum of max(0, need - (REG - soft))
    int over() {
        for (int s : seeds) last[s] = -1; for (int i = 0; i < n; i++) last[seq[i]] = -1;
        for (int i = 0; i < n; i++) { int x = seq[i]; last[dA[x]] = i; last[dB[x]] = i; }
        memset(die_, 0, sizeof(int) * (n + 1)); int cur = 0, ov = 0, pr = 0, th = REG - soft;
        for (int s : seeds) if (last[s] >= 0) { cur++; die_[last[s]]++; }
        for (int i = 0; i < n; i++) { int need = cur - die_[i] + 1; ov += max(0, need - REG); pr += max(0, need - th); cur -= die_[i]; int l = last[seq[i]]; if (l >= 0) { cur++; die_[l]++; } }
        press = pr; return ov;
    }
    void ins(int s, int at) { memmove(seq + at + 1, seq + at, sizeof(int) * (n - at)); seq[at] = s; n++; for (int i = at; i < n; i++) pos[seq[i]] = i; }
    void del(int at) { memmove(seq + at, seq + at + 1, sizeof(int) * (n - at - 1)); n--; for (int i = at; i < n; i++) pos[seq[i]] = i; }
    void shift(int f, int t) { int x = seq[f]; if (f < t) memmove(seq + f, seq + f + 1, sizeof(int) * (t - f)); else memmove(seq + t + 1, seq + t, sizeof(int) * (f - t)); seq[t] = x; for (int i = min(f, t); i <= max(f, t); i++) pos[seq[i]] = i; }
    // random derivation of y from values before y, not using u; false if none
    template <class F> void eachDer(int y, int u, F f) { int py = pos[y];
        for (const IE& e : inc[y]) { if (e.fl & 2) continue; if (e.p == u || e.q == u || pos[e.p] >= py || pos[e.q] >= py) continue; f(e.p, e.q); } }
    bool pickDer(int y, int u, int& a, int& b) { int c = 0; eachDer(y, u, [&](int p, int q) { if (rng(++c) == 0) { a = p; b = q; } });
        if (y == one) { int m = seeds.size() + pos[y]; for (int k = 0; k < 4; k++) { int j = rng(m), x = j < (int)seeds.size() ? seeds[j] : seq[j - seeds.size()]; if (x != u && rng(++c) == 0) a = b = x; } }
        return c > 0; }
    bool hasDer(int y, int u) { if (y == one) return true; int py = pos[y]; for (const IE& e : inc[y]) if (!(e.fl & 2) && e.p != u && e.q != u && pos[e.p] < py && pos[e.q] < py) return true; return false; }
    int Ml[MV], nMl = 0; bool Mok = false;
    void calcRem() {   // values whose users all have another derivation in the present order
        bool bad[MV]; for (int i = 0; i < n; i++) bad[seq[i]] = isT[seq[i]]; for (int s : seeds) bad[s] = true;
        for (int i = 0; i < n; i++) { int y = seq[i], a = dA[y], b = dB[y]; if (!bad[a] && !hasDer(y, a)) bad[a] = true; if (b != a && !bad[b] && !hasDer(y, b)) bad[b] = true; }
        nMl = 0; for (int i = 0; i < n; i++) if (!bad[seq[i]]) Ml[nMl++] = seq[i]; Mok = true;
    }
    bool addOne() {
        syncPairs(); if (pt.cand.empty() || !canAdd()) return false; u64 w = pt.cand[rng(pt.cand.size())]; if (w > L || look(w) >= 0) return false; enumerate(w);
        int a = -1, b = -1, c = 0, y = -1, cy = 0;
        for (auto& r : rel) { if (!relDerives(r)) continue; int m[2], k = 0; for (int z : {r.a, r.b, r.c}) if (z >= 0 && k < 2) m[k++] = z; if (k < 2) m[1] = m[0]; if (rng(++c) == 0) { a = m[0]; b = m[1]; } }
        if (!c) return false; int lo = max(pos[a], pos[b]) + 1;
        for (auto& r : rel) { int m[2], k = 0; for (int z : {r.a, r.b, r.c}) if (z >= 0 && k < 2) m[k++] = z;      // third member y made from w and an earlier partner
            int hi = -1, z = -1; if (k == 1) { if (relDerives(r)) continue; z = m[0]; hi = pos[z]; } else if (m[0] == m[1]) continue; else { z = pos[m[0]] > pos[m[1]] ? m[0] : m[1]; hi = pos[z]; }
            if (hi >= lo && rng(++cy) == 0) y = z; }
        if (y < 0) { nUseless++; if (!keepU) return false; }
        int at = lo + rng((y < 0 ? n : pos[y]) - lo + 1); int s = addFull(w); dA[s] = a; dB[s] = b; ins(s, at);
        if (over() > curOv) { del(at); delFull(s); nAddRej++; return false; }
        nAdd++; Mok = false; return true;
    }
    bool remOne() {
        int u = Ml[rng(nMl)]; int us[MV], oa[MV], ob[MV], k = 0; for (int i = pos[u] + 1; i < n; i++) { int y = seq[i]; if (dA[y] == u || dB[y] == u) { us[k] = y; oa[k] = dA[y]; ob[k++] = dB[y]; } }
        int at = pos[u]; bool ok = false;
        for (int t = 0; t < (k ? 3 : 1) && !ok; t++) { bool g = true; for (int i = 0; i < k && g; i++) g = pickDer(us[i], u, dA[us[i]], dB[us[i]]); if (!g) break;
            int sa = dA[u], sb = dB[u]; del(at); if (over() <= curOv) { ok = true; break; } ins(u, at); }
        if (!ok) { for (int i = 0; i < k; i++) { dA[us[i]] = oa[i]; dB[us[i]] = ob[i]; } nRemRej++; return false; }
        delFull(u); nRem++; Mok = false; if (n < best) { int R0 = REG; REG = 48; if (over() == 0) note(); REG = R0; } return true;
    }
    // ---- rebuild move (search: walk.h). Relations count in both directions: once x is derived in another way, its old operands can be
    // derived FROM x. So the value set is changed first (closure semantics, as in the set engine), then the order is repaired with the old
    // order as priority, and the result is kept only if the registers fit; otherwise everything is put back.
    ll nRbTry = 0, nRbOk = 0, nRbReg = 0, nG = 0, nGok = 0, nLay = 0; double rbShare = 0.5, pRbL = -1, pG = 0.1; int fixN = 60; double pri[MV];
    void syncSup() { for (int i = 0; i < n; i++) { int y = seq[i], a = dA[y], b = dB[y]; sup[y] = -1; if (y == one) continue; for (const IE& e : inc[y]) if (!(e.fl & 2) && (e.p == a && e.q == b || e.p == b && e.q == a)) { sup[y] = e.t; break; } } touchR(); zeroed.clear(); }
    bool anyRm(int x) override { return true; }
    bool relayout() {   // order all values by pri as early as derivable; keep old operands where they still stand before
        bool dn[MV], rd[MV]; memset(dn, 0, sizeof dn); memset(rd, 0, sizeof rd); priority_queue<pair<double, int>, vector<pair<double, int>>, greater<>> q; n = 0; nLay++;
        auto fire = [&](int v) { dn[v] = true; for (const IE& e : inc[v]) { int th; if (e.fl == 0) { if (dn[e.p] == dn[e.q]) continue; th = dn[e.p] ? e.q : e.p; } else if (e.fl & 2) th = e.fl >> 2; else continue; if (!dn[th] && !rd[th]) { rd[th] = true; q.push({pri[th], th}); } } };
        for (int i = 0; i < nal; i++) if (!isS[al[i]]) pos[al[i]] = INF; for (int x : seeds) fire(x); if (one >= 0 && !isS[one]) { rd[one] = true; q.push({pri[one], one}); }
        while (!q.empty()) { int y = q.top().second; q.pop(); pos[y] = n; seq[n] = y; int a = dA[y], b = dB[y]; bool old = a >= 0 && alive[a] && alive[b] && dn[a] && dn[b] && (y == one || opFor(val[a], val[b], val[y], L) || opFor(val[b], val[a], val[y], L)); if (!old && !pickDer(y, -1, dA[y], dB[y])) return false; n++; fire(y); }
        return n == nal - nStart;
    }
    static const int INF = 1 << 20;
    // the value set was changed (gone: removed values with their old place); find an order that fits or say no
    bool settle(int lim) { if (!relayout()) return false; int o = over(); if (o <= lim) { curOv = o; curPress = press; return true; }
        double b0 = beta; int c0 = curOv; curOv = o; curPress = press; beta = 1; for (int k = 0; k < fixN && curOv > lim; k++) { ordMove(); if (k % 4 == 0) derMove(); } beta = b0; if (curOv <= lim) return true; curOv = c0; return false; }
    bool transact(const vector<u64>& plan, const vector<int>& Rm, int x, int allow) {
        Snap old = snap(); int ov0 = curOv, pr0 = curPress; vector<u64> add, rem; int px = x >= 0 ? pos[x] : 0; for (int i = 0; i < n; i++) pri[seq[i]] = i;
        for (u64 w : plan) { if (look(w) >= 0 || !canAdd()) continue; enumerate(w); bool der = w == 1; for (auto& r : rel) der |= relDerives(r); if (!der) continue; int s = addFull(w); dA[s] = dB[s] = -1; pri[s] = px * (0.5 + 0.5 * rng.u()) - 0.5; add.push_back(w); }
        for (int r : Rm) if (alive[r] && removable(r) && find(plan.begin(), plan.end(), val[r]) == plan.end() && tryRemove(r)) { u64 v = val[r]; commitRemove(r); rem.push_back(v); } zeroed.clear();
        if ((int)add.size() - (int)rem.size() <= allow && !(add.empty() && rem.empty())) { if (settle(ov0)) { Mok = false; if (n < best) { int R0 = REG; REG = 48; if (over() == 0) note(); REG = R0; } return true; } nRbReg++; }
        for (u64 v : add) { int q = look(v); if (q >= 0) delFull(q); } for (u64 v : rem) { enumerate(v); int q = addFull(v); if (tset.count(v)) isT[q] = true, setRemM(q); }
        n = 0; for (auto& t : old.v) { int q = look(t[0]); seq[n] = q; pos[q] = n++; dA[q] = look(t[1]); dB[q] = look(t[2]); } curOv = ov0; curPress = pr0; Mok = false; return false;
    }
    set<u64> tset;
    bool applyPlan(int x, const vector<int>& Rm, const vector<u64>& plan, int allow) override { nRbTry++; syncSup(); bool ok = transact(plan, Rm, x, allow); nRbOk += ok; return ok; }
    void globalRem() { int u = seq[rng(n)]; if (isT[u] || u == one) return; nG++; syncSup(); if (!tryRemove(u)) return; ns.clear(); nGok += transact({}, {u}, -1, -1); }
    int curPress = 0;
    bool metro(int np) { return np <= curPress || rng.u() < exp((curPress - np) * beta); }
    void ordMove() { if (n < 2) return; int i = rng(n), x = seq[i]; int lo = max(pos[dA[x]], pos[dB[x]]) + 1, hi = i; while (hi + 1 < n && dA[seq[hi + 1]] != x && dB[seq[hi + 1]] != x) hi++;
        if (hi <= lo) return; int j = lo + rng(hi - lo + 1); if (j == i) return; nMove++; shift(i, j); int o = over(); if (o <= curOv && metro(press)) { curOv = o; curPress = press; nMoveAcc++; Mok = false; } else shift(j, i); }
    void derMove() { int y = seq[rng(n)]; int a, b, oa = dA[y], ob = dB[y]; if (nd[y] < 2 && y != one || !pickDer(y, -1, a, b) || a == oa && b == ob || a == ob && b == oa) return; nDer++; dA[y] = a; dB[y] = b; int o = over(); if (o <= curOv && metro(press)) { curOv = o; curPress = press; nDerAcc++; Mok = false; } else { dA[y] = oa; dB[y] = ob; } }
    bool emit(vector<Ins>& out) {
        int R0 = REG; REG = 48; int o48 = over(); REG = R0; if (o48) return false; const int REG = 48; int reg[MV], occ[48]; memset(occ, 255, sizeof occ); memset(reg, 255, sizeof reg); out.clear();
        for (size_t r = 0; r < P.start.size(); r++) { int s = look(P.start[r]); if (reg[s] < 0 && last[s] >= 0) { reg[s] = r; occ[r] = s; } }
        for (int i = 0; i < n; i++) { int x = seq[i], a = dA[x], b = dB[x]; char op = opFor(val[a], val[b], val[x], L); if (!op) { swap(a, b); op = opFor(val[a], val[b], val[x], L); } if (!op) return false;
            int r1 = reg[a], r2 = reg[b]; if (last[a] == i) occ[r1] = -1; if (last[b] == i) occ[r2] = -1; int d = 0; while (d < REG && occ[d] >= 0) d++; if (d == REG) return false; out.push_back({op, r1, r2, d}); reg[x] = d; if (last[x] > i) occ[d] = x; }
        return validateProg(P, out) == (int)out.size();
    }
    void note() { vector<Ins> o; if (!emit(o) || (int)o.size() != n) { fprintf(stderr, "%s INVALID STATE\n", P.id.c_str()); exit(3); } best = n; bestProg = o; tBest = clk() - t0; }
    Snap snap() { Snap s; for (int i = 0; i < n; i++) s.v.push_back({val[seq[i]], val[dA[seq[i]]], val[dB[seq[i]]]}); return s; }
    bool load(const Snap& s) { vector<u64> S; for (auto& x : s.v) S.push_back(x[0]); if (!loadSet(S)) return false; for (int q : seeds) pos[q] = -1; n = 0;
        for (auto& x : s.v) { int q = look(x[0]); if (isS[q]) continue; seq[n] = q; pos[q] = n++; dA[q] = look(x[1]); dB[q] = look(x[2]); } Mok = false; REG = 48; int o = over(); curPress = press; curOv = o; return o == 0; }
    void sync() { curOv = over(); curPress = press; }
    void prune() { REG = 48; sync(); double b0 = beta; for (int k = 0; k < 20000 && curOv; k++) { if (k % 50 == 0) beta = 0.2 + 2.0 * k / 20000; ordMove(); if (k % 4 == 0) derMove(); nSqueeze++; } beta = b0;
        for (int k = 0; k < 400; k++) { sync(); if (!Mok) calcRem(); if (nMl) remOne(); ordMove(); derMove(); } }
    void block(double T, double hi, double lo) {
        double c0 = clk(), s = hi; double tEv = 0, tRb = 0, pRb = pRbL > 0 ? pRbL : rbShare; ll nR = 0; u64 tl = __rdtsc();
        for (ll it = 0;; it++) {
            if ((it & 63) == 0) { double f = (clk() - c0) / T; if (f >= 1) break; s = hi * pow(lo / hi, f); sNow = s; gcUp = min(0.5, s / max<size_t>(50, pt.cand.size())); if (nR > 20) { double ce = tEv / (it + 1), cr = tRb / nR; pRb = min(1.0, rbShare / (1 - rbShare) * ce / cr); } REG = 48 + (int)((r0 - 48) * max(0.0, 1 - f / rf) + 0.5); }
            { static double lt = 0; static ll a0=0,r0_=0; if (tr && clk() - lt > T / 12) { lt = clk(); int kp = 0; for (int i = 0; i < n; i++) kp += trS.count(val[seq[i]]); int us = 0; for (int i = 0; i < n; i++) us += last[seq[i]] >= 0 || isT[seq[i]]; if (!Mok) calcRem(); fprintf(stderr, "s %.2f REG %d n %d used %d kept %d removable %d ov %d press %d cand %zu tri %d adds %lld rrej %lld rb %lld/%lld/%lld g %lld/%lld\n", s, REG, n, us, kp, nMl, curOv, curPress, pt.cand.size(), nTri, nAdd-a0, nRemRej-r0_, nRbOk, nRbReg, nRbTry, nGok, nG); a0=nAdd; r0_=nRemRej; } }
            if (!Mok) calcRem(); double tot = s + nMl; if (!nMl || rng.u() * tot < s) addOne(); else remOne();
            sync(); if (kOrd | kDer) { for (int k = 0; k < kOrd; k++) ordMove(); for (int k = 0; k < kDer; k++) derMove(); }
            if (rbShare > 0 && rng.u() < pRb) { u64 t1 = __rdtsc(); tEv += t1 - tl; sync(); syncSup(); rebuildMove(); nR++; if (rng.u() < pG) globalRem(); tl = __rdtsc(); tRb += tl - t1; }
            if (chk && REG == 48 && curOv == 0 && it % 997 == 0) check();
        }
        pRbL = pRb;
    }
    set<u64> trS; bool tr = getenv("RW_TR") != nullptr; bool chk = getenv("RW_CHECK") != nullptr; ll nChk = 0;
    void check() { nChk++; vector<Ins> o; bool ok = emit(o) && (int)o.size() == n && n == nal - nStart; for (int i = 0; i < n; i++) ok &= pos[seq[i]] == i && alive[seq[i]]; if (!ok) { fprintf(stderr, "%s CHECK FAILED\n", P.id.c_str()); exit(4); } }
    void run(double secs, const Cfg& c, const Snap& s0) {
        double hi = c.get("hi", 1), lo = c.get("lo", 0.02), T = c.get("bt", 10); int up = c.get("up", 0); beta = c.get("beta", 0.2); soft = c.get("soft", 3); kOrd = c.get("ord", 6); kDer = c.get("der", 2); r0 = c.get("r0", 48); rf = c.get("rf", 0.5); keepU = c.get("ku", 1); rbShare = c.get("rb", 0.5); pG = c.get("pg", 0.5); fixN = c.get("fix", 60); oDeep = c.get("deep", 0); int any = c.get("any", 0);
        load(s0); best = start = n; t0 = clk(); note(); Snap cur = s0; int cc = n; set<u64>& S0 = trS; for (auto& x : s0.v) S0.insert(x[0]);
        while (clk() - t0 < secs - 0.5) { block(min(T, secs - (clk() - t0)), hi, lo); prune(); nBlk++; ends.push_back(n);
            REG = 48; if (over()) { nUnfit++; ends.back() = -n; if (!any) { load(cur); continue; } }
            if (n <= cc || n <= best + up) { nAcc++; nTie += n == cc; cc = n; cur = snap(); } else load(cur); }
        kept = 0; for (auto& x : cur.v) kept += S0.count(x[0]);
        kept = kept / cur.v.size();
    }
    double kept = 0;
};
int main(int argc, char** argv) {
    string puz = "data/puzzles.csv", jf, of; int th = 1; Cfg C;
    for (int i = 1; i < argc; i++) { string a = argv[i]; auto nx = [&]() { return string(argv[++i]); }; if (a == "--puzzles") puz = nx(); else if (a == "--jobs") jf = nx(); else if (a == "--threads") th = stoi(nx()); else if (a == "--out") of = nx(); else if (a == "--cpu") gCpuClk = stoi(nx()); else if (a == "--cfg") { stringstream ss(nx()); string t; while (ss >> t) { size_t e = t.find('='); C.kv[t.substr(0, e)] = stod(t.substr(e + 1)); } } }
    map<string, Puzzle> P; { ifstream f(puz); string l; getline(f, l); while (getline(f, l)) { Puzzle p; p.id = l.substr(0, l.find(',')); size_t a = l.find('['), b = l.find(']'), c = l.find('[', b), d = l.find(']', c); p.start = parseList(l.substr(a, b - a)); p.targets = parseList(l.substr(c, d - c)); p.L = parseList(l.substr(d + 1))[0]; P[p.id] = p; } }
    vector<Job> J; { ifstream f(jf); string t; while (f >> t) { Job j; int m; f >> j.id >> j.secs >> j.seed >> m; j.prog.resize(m); for (auto& x : j.prog) { string o; f >> o >> x.a >> x.b >> x.d; x.op = o[0]; } J.push_back(j); } }
    atomic<int> nx(0); mutex m; FILE* fo = of.empty() ? nullptr : fopen(of.c_str(), "w");
    auto work = [&]() { for (int k; (k = nx++) < (int)J.size();) { Job& j = J[k]; const Puzzle& p = P[j.id]; RW* w = new RW(p, j.seed * 7919 + 13); vector<u64> R(48, 0); RW::Snap s; set<u64> seen(p.start.begin(), p.start.end());
        for (size_t i = 0; i < p.start.size(); i++) R[i] = p.start[i]; for (auto& I : j.prog) { u64 x = R[I.a], y = R[I.b], v = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; R[I.d] = v; if (seen.insert(v).second) s.v.push_back({v, x, y}); }
        if (!w->load(s) && w->n == 0) { printf("bad %s\n", j.id.c_str()); fflush(stdout); delete w; continue; } w->run(j.secs, C, s);
        lock_guard<mutex> g(m); printf("RW %s seed %llu start %d best %d tbest %.0f kept %.2f | blocks %lld acc %lld tie %lld unfit %lld | add %lld rej %lld useless %lld rem %lld rej %lld rb %lld/%lld/%lld g %lld/%lld mv %lld/%lld der %lld/%lld chk %lld | rbcalls %lld heavy %lld full %lld lay %lld | ends", j.id.c_str(), j.seed, w->start, w->best, w->tBest, w->kept, w->nBlk, w->nAcc, w->nTie, w->nUnfit, w->nAdd, w->nAddRej, w->nUseless, w->nRem, w->nRemRej, w->nRbOk, w->nRbReg, w->nRbTry, w->nGok, w->nG, w->nMoveAcc, w->nMove, w->nDerAcc, w->nDer, w->nChk, w->stRb, w->stHeavy, w->stFull, w->nLay);
        for (size_t i = 0; i < w->ends.size() && i < 40; i++) printf(" %d", w->ends[i]); printf("\n"); fflush(stdout);
        if (fo) { fprintf(fo, "R %s %zu %zu\n", j.id.c_str(), j.prog.size(), w->bestProg.size()); for (auto& I : w->bestProg) fprintf(fo, "%c %d %d %d\n", I.op, I.a, I.b, I.d); fflush(fo); } delete w; } };
    vector<thread> T; for (int i = 0; i < th; i++) T.emplace_back(work); for (auto& t : T) t.join();
}

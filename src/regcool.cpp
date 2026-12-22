// regcool: fleongg's slow cooling (gcg.cpp, Apache 2.0, unchanged moves and speed) with the register limit INSIDE the cooling.
// An ordered program (the witness) follows the value set: after each small batch of moves the order is repaired with the old order as
// priority. If it needs more registers than the present limit allows, the whole batch is undone. The limit starts loose (r0) and
// tightens to 48 during the first rf of the block. Batch size adapts itself. So the end state always has a 48-register program.
// build: python tools/build_regcool.py
#define main gcg_main
#include "gcg.cpp"
#undef main
struct RC : GC {
    static const int INF = 1 << 20; int seq[MV], n = 0, pos[MV], dA[MV], dB[MV], last[MV], die_[MV + 2]; double pri[MV]; int REG = 48, soft = 3, press = 0, curOv = 0, curPress = 0; double beta = 0.2;
    int rbest = 0, rstart = 0; vector<Ins> rprog; double tBest = 0, t0 = 0; ll nB = 0, nBad_ = 0, nUnfit = 0, nEv = 0; vector<int> rends; double Bsz = 50; int kOrd = 30, fixN = 60; double tLay = 0; bool trc = getenv("RW_TR") != nullptr, chk2 = getenv("RW_CHECK") != nullptr; ll nCk = 0;
    typedef vector<array<u64, 3>> Snap; set<u64> trS;
    RC(const Puzzle& p, u64 s) : GC(p, s) {}
    int over() {
        for (int s : seeds) last[s] = -1; for (int i = 0; i < n; i++) last[seq[i]] = -1; for (int i = 0; i < n; i++) { int x = seq[i]; last[dA[x]] = i; last[dB[x]] = i; }
        memset(die_, 0, sizeof(int) * (n + 1)); int cur = 0, ov = 0, pr = 0, th = REG - soft; for (int s : seeds) if (last[s] >= 0) { cur++; die_[last[s]]++; }
        for (int i = 0; i < n; i++) { int need = cur - die_[i] + 1; ov += max(0, need - REG); pr += max(0, need - th); cur -= die_[i]; int l = last[seq[i]]; if (l >= 0) { cur++; die_[l]++; } } press = pr; return ov;
    }
    void shift(int f, int t) { int x = seq[f]; if (f < t) memmove(seq + f, seq + f + 1, sizeof(int) * (t - f)); else memmove(seq + t + 1, seq + t, sizeof(int) * (f - t)); seq[t] = x; for (int i = min(f, t); i <= max(f, t); i++) pos[seq[i]] = i; }
    bool pickDer(int y, int& a, int& b) { int c = 0, py = pos[y]; for (const IE& e : inc[y]) { if ((e.fl & 2) || pos[e.p] >= py || pos[e.q] >= py) continue; if (rng(++c) == 0) { a = e.p; b = e.q; } }
        if (y == one) { int j = rng(seeds.size() + py); a = b = j < (int)seeds.size() ? seeds[j] : seq[j - seeds.size()]; return true; } return c > 0; }
    bool metro(int np) { return np <= curPress || rng.u() < exp((curPress - np) * beta); }
    void ordMove() { if (n < 2) return; int i = rng(n), x = seq[i], lo = max(pos[dA[x]], pos[dB[x]]) + 1, hi = i; while (hi + 1 < n && dA[seq[hi + 1]] != x && dB[seq[hi + 1]] != x) hi++;
        if (hi <= lo) return; int j = lo + rng(hi - lo + 1); if (j == i) return; shift(i, j); int o = over(); if (o <= curOv && metro(press)) { curOv = o; curPress = press; } else shift(j, i); }
    void derMove() { int y = seq[rng(n)], a, b, oa = dA[y], ob = dB[y]; if (nd[y] < 2 && y != one || !pickDer(y, a, b) || a == oa && b == ob || a == ob && b == oa) return; dA[y] = a; dB[y] = b; int o = over(); if (o <= curOv && metro(press)) { curOv = o; curPress = press; } else { dA[y] = oa; dB[y] = ob; } }
    void relax(int k) { for (int i = 0; i < k; i++) { ordMove(); if (i % 4 == 0) derMove(); } }
    // pri: old place for survivors; new values as early as they can be derived but after a random one of the places they were born at
    bool relayout() {
        static thread_local bool dn[MV], rd[MV]; memset(dn, 0, sizeof dn); memset(rd, 0, sizeof rd); priority_queue<pair<double, int>, vector<pair<double, int>>, greater<>> q; n = 0;
        auto fire = [&](int v) { dn[v] = true; for (const IE& e : inc[v]) { int th; if (e.fl == 0) { if (dn[e.p] == dn[e.q]) continue; th = dn[e.p] ? e.q : e.p; } else if (e.fl & 2) th = e.fl >> 2; else continue; if (!dn[th] && !rd[th]) { rd[th] = true; q.push({pri[th], th}); } } };
        for (int i = 0; i < nal; i++) pos[al[i]] = isS[al[i]] ? -1 : INF; for (int x : seeds) fire(x); if (one >= 0 && !isS[one]) { rd[one] = true; q.push({pri[one], one}); }
        while (!q.empty()) { int y = q.top().second; q.pop(); pos[y] = n; seq[n] = y; int a = dA[y], b = dB[y]; bool old = a >= 0 && alive[a] && alive[b] && dn[a] && dn[b] && (y == one ? a == b : opFor(val[a], val[b], val[y], L) || opFor(val[b], val[a], val[y], L)); if (!old && !pickDer(y, dA[y], dB[y])) return false; n++; fire(y); }
        return n == nal - nStart;
    }
    Snap snap() { Snap s; s.reserve(n); for (int i = 0; i < n; i++) s.push_back({val[seq[i]], val[dA[seq[i]]], val[dB[seq[i]]]}); return s; }
    void place0(const Snap& s) { n = 0; for (auto& t : s) { int q = look(t[0]); seq[n] = q; pos[q] = n++; dA[q] = look(t[1]); dB[q] = look(t[2]); } for (int q : seeds) pos[q] = -1; }
    void restore(const Snap& s) {   // back to s by the difference
        static thread_local U64Set h; h.init(11); for (auto& t : s) h.insert(t[0]); vector<int> dl; for (int i = 0; i < nal; i++) if (!isS[al[i]] && !h.has(av[i])) dl.push_back(al[i]); for (int q : dl) delFull(q);
        for (auto& t : s) if (look(t[0]) < 0) { enumerate(t[0]); addFull(t[0]); } buildSupport(); touchR(); zeroed.clear(); place0(s); for (int i = 0; i < n; i++) posv[seq[i]] = i;
    }
    bool emit(vector<Ins>& out) {
        int R0 = REG; REG = 48; int o = over(); REG = R0; if (o) return false; int reg[MV], occ[48]; memset(occ, 255, sizeof occ); memset(reg, 255, sizeof reg); out.clear();
        for (size_t r = 0; r < P.start.size(); r++) { int s = look(P.start[r]); if (reg[s] < 0 && last[s] >= 0) { reg[s] = r; occ[r] = s; } }
        for (int i = 0; i < n; i++) { int x = seq[i], a = dA[x], b = dB[x]; char op = opFor(val[a], val[b], val[x], L); if (!op) { swap(a, b); op = opFor(val[a], val[b], val[x], L); } if (!op) return false; int r1 = reg[a], r2 = reg[b]; if (last[a] == i) occ[r1] = -1; if (last[b] == i) occ[r2] = -1; int d = 0; while (d < 48 && occ[d] >= 0) d++; if (d == 48) return false; out.push_back({op, r1, r2, d}); reg[x] = d; if (last[x] > i) occ[d] = x; }
        return validateProg(P, out) == (int)out.size();
    }
    bool note() { vector<Ins> o; if (!emit(o)) return false; rbest = n; rprog = o; tBest = clk() - t0; return true; }
    void sync() { curOv = over(); curPress = press; }
    // the witness follows the set. true = fits (or is no worse than before)
    bool follow(const Snap& cur, int lim) {
        double born = 1e9; static thread_local unordered_map<u64, int> at; at.clear(); for (size_t i = 0; i < cur.size(); i++) at[cur[i][0]] = i;
        for (int i = 0; i < nal; i++) { int y = al[i]; if (isS[y]) continue; auto it = at.find(av[i]); if (it != at.end()) { pri[y] = it->second; int a = look(cur[it->second][1]), b = look(cur[it->second][2]); if (a < 0 || b < 0) a = b = -1; dA[y] = a; dB[y] = b; } else { pri[y] = -1; dA[y] = dB[y] = -1; } }
        for (int i = 0; i < nal; i++) { int y = al[i]; if (isS[y] || pri[y] >= 0) continue; double lo = 1e9; for (const IE& e : inc[y]) for (int z : {(int)e.p, (int)e.q}) if (z != DZ && !isS[z] && pri[z] >= 0 && !(e.fl & 2)) lo = min(lo, pri[z]); double hi = lo; for (const IE& e : inc[y]) for (int z : {(int)e.p, (int)e.q}) if (z != DZ && !isS[z] && pri[z] >= 0) hi = max(hi, pri[z]); pri[y] = lo > 1e8 ? 0 : -(lo + (hi - lo) * rng.u()) - 1; }
        for (int i = 0; i < nal; i++) if (!isS[al[i]] && pri[al[i]] < 0) pri[al[i]] = -pri[al[i]] - 1.5;
        if (!relayout()) return false; sync(); if (curOv > lim) { double b0 = beta; beta = 1; for (int k = 0; k < fixN && curOv > lim; k++) { ordMove(); if (k % 3 == 0) derMove(); } beta = b0; } return curOv <= lim;
    }
    bool block(double T, double hi, double lo, int r0, double rf) {
        double c0 = clk(), s = hi, tEv = 0, tRb = 0, pRb = pRbL > 0 ? pRbL : min(1.0, rbShare); ll evs = 0, rbs = 0; gcMode = true; Snap cur = snap(); u64 tl = __rdtsc(); double lt = 0;
        for (;;) {
            double f = (clk() - c0) / T; if (f >= 1) break; s = hi * pow(lo / hi, f); sNow = s; gcUp = min(0.5, s / max((size_t)50, pt.cand.size())); gNow = 1; REG = 48 + (int)((r0 - 48) * max(0.0, 1 - f / rf) + 0.5);
            if (rbs > 20 && tEv > 0) { double ce = tEv / evs, cr = tRb / rbs; pRb = min(1.0, rbShare / (1 - rbShare) * ce / cr); }
            sync(); int lim = curOv; int B = (int)(Bsz + rng.u()); tl = __rdtsc(); double tw = clk();
            for (int k = 0; k < B; k++) { ensureR(); double tot = s + nM; if (!nM || rng.u() * tot < s) addOne(); else evRemove(); evs++; if (rng.u() < pRb) { u64 t1 = __rdtsc(); tEv += (double)(t1 - tl); rebuildMove(); rbs++; tl = __rdtsc(); tRb += (double)(tl - t1); } }
            tEv += (double)(__rdtsc() - tl); nEv += B; nB++; double t2 = clk();
            if (follow(cur, lim)) { relax(REG > 60 && curPress == 0 ? 2 : kOrd); cur = snap(); for (int i = 0; i < n; i++) posv[seq[i]] = i; Bsz = min(3000.0, Bsz * 1.08); if (n < rbest) note(); }
            else { restore(cur); relax(kOrd); cur = snap(); nBad_++; Bsz = max(2.0, Bsz * 0.8); } double t3 = clk(); tLay += t3 - t2; if (t3 - t2 > 0.3 * (t2 - tw) && curOv == 0) Bsz = min(3000.0, Bsz * 1.05);
            if (chk2 && nB % 50 == 0) { nCk++; vector<Ins> o; bool ok = n == nal - nStart && closureFull(); for (int i = 0; i < n; i++) ok &= pos[seq[i]] == i && alive[seq[i]] && pos[dA[seq[i]]] < i && pos[dB[seq[i]]] < i; if (REG == 48 && curOv == 0) ok &= emit(o); if (!ok) { fprintf(stderr, "%s CHECK FAILED\n", P.id.c_str()); exit(4); } }
            if (trc && clk() - lt > T / 12) { lt = clk(); int kp = 0; for (int i = 0; i < n; i++) kp += trS.count(val[seq[i]]); fprintf(stderr, "s %.2f REG %d n %d kept %d removable %d ov %d press %d batch %.0f batches %lld undone %lld events %lld layout %.0f%%\n", s, REG, n, kp, nM, curOv, curPress, Bsz, nB, nBad_, nEv, 100 * tLay / (clk() - t0)); } }
        pRbL = pRb; REG = 48; gcMode = false; sync(); double b0 = beta; for (int k = 0; k < 20000 && curOv; k++) { if (k % 50 == 0) beta = 0.2 + 2.0 * k / 20000; ordMove(); if (k % 4 == 0) derMove(); } beta = b0;
        for (int t = 0; t < 30; t++) { cur = snap(); int lim = curOv; ensureR(); if (!nM) { relax(20); continue; } int u = pickM(); if (!tryRemove(u)) { touchR(); continue; } commitRemove(u); touchR(); if (follow(cur, lim)) relax(20); else restore(cur); }
        return curOv == 0;
    }
    void go(double secs, const Cfg& c, const Snap& s0) {
        double hi = c.get("hi", 1), lo = c.get("lo", 0.01), T = c.get("bt", 1e9), rf = c.get("rf", 0.5); int r0 = c.get("r0", 48), up = c.get("up", 0); beta = c.get("beta", 0.2); kOrd = c.get("ord", 30); fixN = c.get("fix", 60); rbShare = c.get("rb", 0.5);
        rbest = 1 << 20; t0 = clk(); note(); rbest = min(rbest, n); rstart = n; for (auto& x : s0) trS.insert(x[0]); Snap cur = s0; int cc = n;
        while (clk() - t0 < secs - 0.3) { bool fit = block(min(T, secs - (clk() - t0)), hi, lo, r0, rf); rends.push_back(fit ? n : -n); if (fit && n < rbest) note(); if (fit && (n <= cc || n <= rbest + up)) { cc = n; cur = snap(); } else { nUnfit += !fit; restore(cur); } }
        kept = 0; for (auto& x : cur) kept += trS.count(x[0]); kept /= cur.size();
    }
    double kept = 0;
};
int main(int argc, char** argv) {
    string puz = "data/puzzles.csv", jf, of; int th = 1; Cfg C; for (auto& t : {pair<string, double>{"deep", 1}, {"h", 1}, {"M", 200}, {"shr", 0}}) C.kv[t.first] = t.second;
    for (int i = 1; i < argc; i++) { string a = argv[i]; auto nx = [&]() { return string(argv[++i]); }; if (a == "--puzzles") puz = nx(); else if (a == "--jobs") jf = nx(); else if (a == "--threads") th = stoi(nx()); else if (a == "--out") of = nx(); else if (a == "--cpu") gCpuClk = stoi(nx()); else if (a == "--cfg") { stringstream ss(nx()); string t; while (ss >> t) { size_t e = t.find('='); C.kv[t.substr(0, e)] = stod(t.substr(e + 1)); } } }
    auto P = loadPuzzles(puz); vector<Job> J; { ifstream f(jf); string t; while (f >> t) { Job j; int m; f >> j.id >> j.secs >> j.seed >> m; j.prog.resize(m); for (auto& x : j.prog) { string o; f >> o >> x.a >> x.b >> x.d; x.op = o[0]; } J.push_back(j); } }
    atomic<int> nx(0); mutex m; FILE* fo = of.empty() ? nullptr : fopen(of.c_str(), "w"); tscHz();
    auto work = [&]() { for (int k; (k = nx++) < (int)J.size();) { Job& j = J[k]; const Puzzle& p = P[j.id]; RC* w = new RC(p, j.seed * 7919 + 13); w->setCfg(C); w->reuseRm = false; w->evMode = true; w->gcm = true; vector<u64> R(48, 0), S; RC::Snap s; set<u64> seen(p.start.begin(), p.start.end());
        for (size_t i = 0; i < p.start.size(); i++) R[i] = p.start[i]; for (auto& I : j.prog) { u64 x = R[I.a], y = R[I.b], v = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; R[I.d] = v; if (seen.insert(v).second) s.push_back({v, x, y}), S.push_back(v); }
        if (!w->loadSet(S)) { printf("bad %s\n", j.id.c_str()); fflush(stdout); delete w; continue; } w->place0(s); w->sync(); w->go(j.secs, C, s);
        lock_guard<mutex> g(m); printf("RC %s seed %llu start %d best %d tbest %.0f kept %.2f | blocks %zu unfit %lld | batches %lld undone %lld events %lld rb %lld layout %.0f%% chk %lld | ends", j.id.c_str(), j.seed, w->rstart, w->rbest, w->tBest, w->kept, w->rends.size(), w->nUnfit, w->nB, w->nBad_, w->nEv, w->stRb, 100 * w->tLay / j.secs, w->nCk);
        for (size_t i = 0; i < w->rends.size() && i < 40; i++) printf(" %d", w->rends[i]); printf("\n"); fflush(stdout);
        if (fo && !w->rprog.empty()) { fprintf(fo, "R %s %zu %zu\n", j.id.c_str(), j.prog.size(), w->rprog.size()); for (auto& I : w->rprog) fprintf(fo, "%c %d %d %d\n", I.op, I.a, I.b, I.d); fflush(fo); } delete w; } };
    vector<thread> T; for (int i = 0; i < th; i++) T.emplace_back(work); for (auto& t : T) t.join();
}

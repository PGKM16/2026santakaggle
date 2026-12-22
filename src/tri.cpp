// tri.cpp — triangle engine with exact multi-target removal test (exp E1-E8).
//
// a+b=c and a*b=c are undirected triangles: any two members give the third. A program is a value set K that contains
// starts and targets and percolates from the starts through triangles; its length is |K| - #starts.
//   C[w]  number of value pairs of K that produce w (one table serves forward ops AND inverses)
//   D[v]  bitset of the values v cannot be derived without (dominators in the AND-OR graph), greatest fixed point of
//         D[v] = {v} + AND over triangles (v,x,y) of (D[x] | D[y]).  A value outside OR_t D[t] is free: it can be dropped
//         with everything that depends on it. All removals are tested at once, for all targets jointly.
// Move: insert w (>= 2 triangles with K), then drop a value that became free.  Energy = |K| - lam * #triangles.
//
// in : "P id ns s.. nt t.. limit regs n" + n program lines (as elf / triwalk)
// out: "R id old new" + program lines (best scheduled into the registers), summary on stderr
#define main elf_main
#include "elf.cpp"
#undef main
#include <immintrin.h>
typedef __m512i B512;
static const int MX = 512;
static inline double nowS() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
static inline B512 bor(B512 a, B512 b) { return _mm512_or_si512(a, b); }
static inline B512 band(B512 a, B512 b) { return _mm512_and_si512(a, b); }
static inline bool beq(B512 a, B512 b) { return _mm512_cmpneq_epi64_mask(a, b) == 0; }
struct alignas(64) Bits { u64 w[8]; void set(int i) { w[i >> 6] |= 1ULL << (i & 63); } void clr(int i) { w[i >> 6] &= ~(1ULL << (i & 63)); } bool get(int i) const { return w[i >> 6] >> (i & 63) & 1; }
    int count() const { int n = 0; for (u64 x : w) n += __builtin_popcountll(x); return n; }
    int nth(int k) const { for (int i = 0; i < 8; i++) { int c = __builtin_popcountll(w[i]); if (k < c) return i * 64 + __builtin_ctzll(_pdep_u64(1ULL << k, w[i])); k -= c; } return -1; } };
static inline B512 L(const Bits& b) { return _mm512_load_si512(&b); }
static inline void St(Bits& b, B512 v) { _mm512_store_si512(&b, v); }

struct Rng { u64 s[2]; void seed(u64 x) { s[0] = mix(x + 1) | 1; s[1] = mix(x + 77); }
    u64 operator()() { u64 a = s[0], b = s[1]; s[0] = b; a ^= a << 23; s[1] = a ^ b ^ (a >> 17) ^ (b >> 26); return s[1] + b; }
    int operator()(int n) { return (int)(((*this)() >> 32) * n >> 32); } double u() { return ((*this)() >> 11) * 0x1p-53; } };

struct Ent { u64 k; int cnt; int pos; };   // pos: index in cand, -1 if absent
struct Tri2 { short x, y; };

struct Engine {
    u64 lim; int ns, nt; Rng rng;
    alignas(64) u64 val[MX]; alignas(64) double dval[MX]; int hi = 0;      // slots, 0 = empty
    Bits act, isS, isT, freeB; Bits D[MX + 1]; vector<Tri2> tr[MX + 1]; int n = 0, nTri = 0;
    // membership: bloom + small hash
    alignas(64) unsigned bloom[2048]; short kh[4096];
    static const u64 HM = 0x9E3779B97F4A7C15ULL;
    int look(u64 v) const { for (unsigned i = (v * HM) >> 52;; i = (i + 1) & 4095) { int s = kh[i]; if (s < 0) return -1; if (val[s] == v) return s; } }
    void rebuildMember() { memset(bloom, 0, sizeof bloom); memset(kh, 255, sizeof kh);
        for (int i = 0; i < hi; i++) if (val[i]) { unsigned h = (val[i] * HM) >> 48; bloom[h >> 5] |= 1u << (h & 31); unsigned j = (val[i] * HM) >> 52; while (kh[j] >= 0) j = (j + 1) & 4095; kh[j] = i; } }
    // pair table
    vector<Ent> C; u64 cm = 0; size_t cn = 0; vector<u64> cand;
    void cinit(size_t c) { C.assign(c, Ent{0, 0, -1}); cm = c - 1; cn = 0; }
    inline size_t cfind(u64 k) const { size_t i = (k * HM) >> 40 & cm; while (C[i].k && C[i].k != k) i = (i + 1) & cm; return i; }
    void candAdd(Ent& e) { if (e.pos < 0) { e.pos = cand.size(); cand.push_back(e.k); } }
    void candDel(Ent& e) { if (e.pos >= 0) { int p = e.pos; e.pos = -1; u64 l = cand.back(); cand.pop_back(); if (l != e.k) { cand[p] = l; C[cfind(l)].pos = p; } } }
    void cgrow() { vector<Ent> o; o.swap(C); cinit(o.size() * 2); for (auto& e : o) if (e.k) { C[cfind(e.k)] = e; cn++; } }
    void inc(u64 k) { size_t i = cfind(k); Ent& e = C[i]; if (!e.k) { e.k = k; e.cnt = 1; e.pos = -1; if (++cn * 2 > C.size()) cgrow(); return; } if (++e.cnt == 2 && look(k) < 0) candAdd(e); }
    void dec(u64 k) { size_t i = cfind(k); Ent& e = C[i]; if (--e.cnt == 1) { candDel(e); return; } if (e.cnt > 0) return;
        cn--; size_t j = i; for (;;) { j = (j + 1) & cm; if (!C[j].k) break; size_t h = (C[j].k * HM) >> 40 & cm; if (((j - h) & cm) >= ((j - i) & cm)) { C[i] = C[j]; i = j; } } C[i] = Ent{0, 0, -1}; }
    alignas(64) u64 resb[MX * 4 + 64]; int nres = 0;
    // all results of v with every member x (x != v); 0-free compact list in resb
    void results(u64 v) {
        nres = 0; B512 V = _mm512_set1_epi64(v), LM = _mm512_set1_epi64(lim), Z = _mm512_setzero_si512(), One = _mm512_set1_epi64(1);
        __m512d dv = _mm512_set1_pd((double)v), dl = _mm512_set1_pd((double)lim * 1.0000001);
        for (int i = 0; i < hi; i += 8) {
            B512 X = _mm512_load_si512(val + i); __m512d dx = _mm512_load_pd(dval + i);
            __mmask8 a = _mm512_cmpneq_epi64_mask(X, Z) & _mm512_cmpneq_epi64_mask(X, V); if (!a) continue;
            B512 s = _mm512_add_epi64(X, V); __mmask8 m = _mm512_mask_cmple_epu64_mask(a, s, LM); _mm512_mask_compressstoreu_epi64(resb + nres, m, s); nres += __builtin_popcount(m);
            B512 mx = _mm512_max_epu64(X, V), mn = _mm512_min_epu64(X, V); _mm512_mask_compressstoreu_epi64(resb + nres, a, _mm512_sub_epi64(mx, mn)); nres += __builtin_popcount(a);
            a &= _mm512_cmpgt_epu64_mask(mn, One); if (!a) continue;
            __mmask8 pm = _mm512_mask_cmp_pd_mask(a, _mm512_mul_pd(dx, dv), dl, _CMP_LE_OQ);
            if (pm) { B512 p = _mm512_mullo_epi64(X, V); pm = _mm512_mask_cmple_epu64_mask(pm, p, LM); _mm512_mask_compressstoreu_epi64(resb + nres, pm, p); nres += __builtin_popcount(pm); }
            __m512d dmx = _mm512_max_pd(dx, dv), dmn = _mm512_min_pd(dx, dv);
            B512 q = _mm512_cvtpd_epi64(_mm512_mask_div_pd(dmx, a, dmx, dmn)); B512 r = _mm512_sub_epi64(mx, _mm512_mullo_epi64(q, mn));
            __mmask8 nz = _mm512_mask_cmpneq_epi64_mask(a, r, Z);
            if (nz) { B512 c = _mm512_cvtpd_epi64(_mm512_mask_div_pd(dmx, a, _mm512_cvtepi64_pd(r), dmn)); q = _mm512_add_epi64(q, c); r = _mm512_sub_epi64(mx, _mm512_mullo_epi64(q, mn)); }
            __mmask8 dm = _mm512_mask_cmpeq_epi64_mask(a, r, Z); if (dm) { _mm512_mask_compressstoreu_epi64(resb + nres, dm, q); nres += __builtin_popcount(dm); }
        }
        // degenerate: v+v, v*v
        if (v <= lim / 2) resb[nres++] = v * 2; if (v > 1 && v < (1ULL << 32) && v * v <= lim) resb[nres++] = v * v;
    }
    // triangles of w with K: list of partner pairs. deg: K-members made from w alone (2w, w*w)
    vector<Tri2> wt; vector<int> wdeg;
    void triangles(u64 w) {
        wt.clear(); wdeg.clear(); results(w); int nr = nres;
        B512 hm = _mm512_set1_epi64(HM);
        for (int i = 0; i < nr; i += 8) {
            __mmask8 k = i + 8 <= nr ? 255 : (1 << (nr - i)) - 1; B512 r = _mm512_loadu_si512(resb + i);
            B512 h = _mm512_srli_epi64(_mm512_mullo_epi64(r, hm), 48); __m256i g = _mm512_i64gather_epi32(_mm512_srli_epi64(h, 5), bloom, 4);
            __m256i b = _mm256_srlv_epi32(g, _mm512_cvtepi64_epi32(_mm512_and_si512(h, _mm512_set1_epi64(31))));
            k = _mm256_mask_test_epi32_mask(k, b, _mm256_set1_epi32(1));
            while (k) { int j = i + __builtin_ctz(k); k &= k - 1; int s = look(resb[j]); if (s >= 0) hits(w, s); }
        }
        if (w % 2 == 0) { int s = look(w / 2); if (s >= 0) wt.push_back({(short)s, (short)s}); }
        if (w < (1ULL << 60)) { u64 q = (u64)sqrtl((long double)w); while (q * q > w) q--; while ((q + 1) * (q + 1) <= w) q++; if (q > 1 && q * q == w) { int s = look(q); if (s >= 0) wt.push_back({(short)s, (short)s}); } }
        sort(wt.begin(), wt.end(), [](Tri2 a, Tri2 b) { return a.x != b.x ? a.x < b.x : a.y < b.y; });
        // identical partner pairs from two operations are redundant for derivability but count separately in C: keep one
        wt.erase(unique(wt.begin(), wt.end(), [](Tri2 a, Tri2 b) { return a.x == b.x && a.y == b.y; }), wt.end());
        sort(wdeg.begin(), wdeg.end()); wdeg.erase(unique(wdeg.begin(), wdeg.end()), wdeg.end());
    }
    void hits(u64 w, int s) {   // result value val[s] in K arises from w and some x: recover x
        u64 r = val[s]; auto put = [&](u64 x) { if (x == w) { wdeg.push_back(s); return; } int t = look(x); if (t < 0 || t == s) return; wt.push_back({(short)min(s, t), (short)max(s, t)}); };
        if (r > w) { put(r - w); if (w > 1 && r % w == 0) put(r / w); }
        else { put(w - r); if (r > 1 && w % r == 0) { u64 q = w / r; if (q != r) put(q); } }
        // r = x - w  or r = x / w : x = r + w, r * w
        if (r + w <= lim) put(r + w); if (r > 1 && w > 1) { u128 p = (u128)r * w; if (p <= lim) put((u64)p); }
    }
    int slotFree() { for (int i = 0;; i++) if (!val[i]) return i; }
    B512 one[MX + 1];
    // ---- D ----
    vector<int> ord; vector<char> inOrd = vector<char>(MX);
    bool fullD() {   // returns false if something cannot be derived
        ord.clear(); fill(inOrd.begin(), inOrd.end(), 0);
        static vector<int> q; q.clear();
        for (int i = 0; i < hi; i++) if (val[i] && (isS.get(i) || val[i] == 1)) { inOrd[i] = 1; q.push_back(i); }
        for (size_t h = 0; h < q.size(); h++) { int v = q[h]; for (auto t : tr[v]) { if (t.x == v) continue; if (inOrd[t.x] != inOrd[t.y]) { int z = inOrd[t.x] ? t.y : t.x; inOrd[z] = 1; q.push_back(z); } }
            for (int z : dg[v]) if (!inOrd[z]) { inOrd[z] = 1; q.push_back(z); } }
        ord = q; if ((int)q.size() != n) return false;
        B512 ones = _mm512_set1_epi64(-1);
        for (int v : ord) St(D[v], isS.get(v) ? _mm512_setzero_si512() : val[v] == 1 ? one[v] : ones);
        for (bool ch = true; ch;) { ch = false; for (int v : ord) { if (isS.get(v) || val[v] == 1) continue; B512 d = L(D[v]), d0 = d; for (auto t : tr[v]) d = band(d, bor(L(D[t.x]), L(D[t.y]))); d = bor(d, one[v]); if (!beq(d, d0)) { St(D[v], d); ch = true; } } }
        St(freeB, freeOf()); return true;
    }
    B512 freeOf() { B512 o = bor(L(isS), L(isT)); for (int t : tslots) o = bor(o, L(D[t])); return _mm512_andnot_si512(o, L(act)); }
    vector<int> tslots; vector<int> dg[MX + 1];   // dg[v]: members derived from v alone (2v, v*v)
    void addTri(int s) {   // attach wt / wdeg to slot s
        tr[s] = wt; dg[s] = wdeg; for (auto t : wt) { if (t.x == t.y) { dg[t.x].push_back(s); continue; } tr[t.x].push_back({(short)min(s, (int)t.y), (short)max(s, (int)t.y)}); tr[t.y].push_back({(short)min(s, (int)t.x), (short)max(s, (int)t.x)}); }
        for (int z : wdeg) tr[z].push_back({(short)s, (short)s}); nTri += wt.size() + wdeg.size(); }
    void delTri(int s) {
        auto rm = [&](int a, int p, int q) { if (p > q) swap(p, q); auto& l = tr[a]; for (size_t i = 0; i < l.size(); i++) if (l[i].x == p && l[i].y == q) { l[i] = l.back(); l.pop_back(); return; } };
        for (auto t : tr[s]) { if (t.x == t.y) { auto& g = dg[t.x]; g.erase(find(g.begin(), g.end(), s)); } else { rm(t.x, s, t.y); rm(t.y, s, t.x); } }
        for (int z : dg[s]) rm(z, s, s); nTri -= tr[s].size() + dg[s].size(); tr[s].clear(); dg[s].clear(); }
    int insert(u64 v, bool haveTri = false) {
        if (!haveTri) triangles(v); else results(v);
        { size_t i = cfind(v); if (C[i].k) candDel(C[i]); }
        for (int i = 0; i < nres; i++) __builtin_prefetch(&C[(resb[i] * HM) >> 40 & cm], 1);
        int s = slotFree(); addTri(s); val[s] = v; dval[s] = (double)v; act.set(s); hi = max(hi, s + 1); n++;
        unsigned h = (v * HM) >> 48; bloom[h >> 5] |= 1u << (h & 31); unsigned j = (v * HM) >> 52; while (kh[j] >= 0) j = (j + 1) & 4095; kh[j] = s;
        for (int i = 0; i < nres; i++) inc(resb[i]);
        return s;
    }
    void erase(int s) {
        u64 v = val[s]; lastErased = v; delTri(s); val[s] = 0; dval[s] = 0; act.clr(s); n--; while (hi && !val[hi - 1]) hi--; rebuildMember();
        results(v); for (int i = 0; i < nres; i++) __builtin_prefetch(&C[(resb[i] * HM) >> 40 & cm], 1);
        for (int i = 0; i < nres; i++) dec(resb[i]);
        size_t i = cfind(v); if (C[i].k && C[i].cnt >= 2) candAdd(C[i]);
    }
    // ---- evaluation of an insertion without touching the state ----
    Bits sv[MX + 1]; vector<int> ch; char chg[MX + 1] = {0};
    B512 evalInsert(u64 w) {   // needs triangles(w); D overlay; slot MX = w. returns free set afterwards
        const int W = MX; B512 d = _mm512_set1_epi64(-1); for (auto t : wt) d = band(d, bor(L(D[t.x]), L(D[t.y]))); St(D[W], d);
        static vector<int> wl; wl.clear(); ch.clear();
        auto relax = [&](int v, B512 e) { if (isS.get(v)) return; B512 o = L(D[v]); B512 x = bor(band(o, e), one[v]); if (beq(o, x)) return; if (!chg[v]) { chg[v] = 1; ch.push_back(v); sv[v] = D[v]; } St(D[v], x); wl.push_back(v); };
        for (auto t : wt) if (t.x != t.y) { relax(t.x, bor(d, L(D[t.y]))); relax(t.y, bor(d, L(D[t.x]))); } for (int z : wdeg) relax(z, d);
        for (size_t h = 0; h < wl.size() && h < 2000; h++) { int v = wl[h]; B512 dv = L(D[v]);
            for (auto t : tr[v]) if (t.x != t.y) { relax(t.x, bor(dv, L(D[t.y]))); relax(t.y, bor(dv, L(D[t.x]))); } for (int z : dg[v]) relax(z, dv);
            for (auto t : wt) if (t.x != t.y && (t.x == v || t.y == v)) { B512 e = bor(L(D[t.x]), L(D[t.y])); B512 o = L(D[W]), x = band(o, e); if (!beq(o, x)) { St(D[W], x); for (auto q : wt) if (q.x != q.y) { relax(q.x, bor(x, L(D[q.y]))); relax(q.y, bor(x, L(D[q.x]))); } for (int z : wdeg) relax(z, x); } } }
        return ch.empty() ? L(freeB) : freeOf();
    }
    void undoEval() { for (int v : ch) { D[v] = sv[v]; chg[v] = 0; } ch.clear(); }
    void keepEval() { for (int v : ch) chg[v] = 0; ch.clear(); }
    // removal of slot u with everything that depends on it
    int dependents(int u, int* out) { int k = 0; for (int i = 0; i < hi; i++) if (val[i] && D[i].get(u)) out[k++] = i; return k; }
    long long stEval = 0, stSwap = 0, stAdd = 0, stRem = 0;
    int best = 1 << 30; vector<u64> bestSet;
    void init(const Puzzle& p, const vector<u64>& set) {
        lim = p.lim; cinit(1 << 16); cand.clear(); memset(val, 0, sizeof val); memset(dval, 0, sizeof dval); memset(&act, 0, 64); isS = isT = freeB = act; hi = n = nTri = 0; tslots.clear();
        for (int i = 0; i <= MX; i++) { Bits b; memset(&b, 0, 64); if (i < MX) b.set(i); one[i] = L(b); tr[i].clear(); dg[i].clear(); } rebuildMember();
        unordered_set<u64> S(p.starts.begin(), p.starts.end()), T(p.targets.begin(), p.targets.end()); ns = S.size();
        for (u64 v : S) isS.set(insert(v)); for (u64 v : T) if (!S.count(v)) { int s = insert(v); isT.set(s); tslots.push_back(s); } ntAll = 0; for (u64 t : T) ntAll += !S.count(t); ntAll = max(ntAll, ntFull);
        for (u64 v : set) if (look(v) < 0) insert(v);
        if (!fullD()) { cerr << "init: not derivable " << p.id << ":"; for (int i = 0; i < hi; i++) if (val[i] && !inOrd[i]) cerr << " " << val[i]; cerr << " | set " << set.size() << " n " << n << "\n"; exit(1); }
    }
    // rough start from nothing: random small dictionary, then every target by nearest pair values (t = c +- r, repeat on r)
    vector<u64> coldSet(const Puzzle& p, int dict) {
        Puzzle q = p; q.targets.clear(); init(q, {}); vector<u64> out;
        for (int i = 0; i < dict; i++) { double mb = 3 + 22.0 * i / dict; for (int z = 0; z < 3000; z++) { auto& e = C[rng() & cm]; if (e.k > 1 && look(e.k) < 0 && log2((double)e.k) < mb + 4 && log2((double)e.k) > mb - 6) { u64 v = e.k; insert(v); out.push_back(v); break; } } }
        vector<u64> tg(p.targets.begin(), p.targets.end()); for (int i = tg.size(); i > 1; i--) swap(tg[i - 1], tg[rng(i)]);
        for (u64 t : tg) { vector<u64> keys; for (auto& e : C) if (e.k) keys.push_back(e.k); sort(keys.begin(), keys.end()); vector<u64> add;
            for (int att = 0; att < 200; att++) {   // nearest key; from the second attempt on a random near one (small residuals can cycle)
                add.clear(); u64 r = t; bool ok = false;
                for (int g = 0; g < 24; g++) { if (look(r) >= 0) { ok = true; break; } add.push_back(r); size_t i = lower_bound(keys.begin(), keys.end(), r) - keys.begin(); if (i < keys.size() && keys[i] == r) { ok = true; break; }
                    long j = (long)i - (att ? rng(6) - 2 : 0); u64 c = 0; if (!att) { if (i < keys.size()) c = keys[i]; if (i > 0 && (!c || r - keys[i - 1] < c - r)) c = keys[i - 1]; } else c = keys[max(0L, min((long)keys.size() - 1, j))];
                    if (c == r) { ok = true; break; } add.push_back(c); r = c > r ? c - r : r - c; }
                if (ok) break; if (att < 199) continue;
                add.clear(); r = t; while (r >= 65536 && look(r) < 0) { add.push_back(r); size_t i = upper_bound(keys.begin(), keys.end(), r) - keys.begin(); u64 c = keys[max<size_t>(i, 1) - 1]; if (c == r) break; if (c > r || c < r / 2) { if (r & 1) r--; else r /= 2; continue; } add.push_back(c); r -= c; }
                if (r >= 65536) break;
                while (r > 1 && look(r) < 0) { add.push_back(r); if (r & 1) r--; else r /= 2; } if (r == 1) add.push_back(1); }
            for (int i = add.size() - 1; i >= 0; i--) if (look(add[i]) < 0 && n < MX - 20) { insert(add[i]); out.push_back(add[i]); } }
        return out; }
    // attach a target: beam over residuals t = c1 +- r1, r1 = c2 +- r2, ... with c in K or in the pair table; fewest new values
    vector<u64> skeys; void sortKeys() { skeys.clear(); for (auto& e : C) if (e.k) skeys.push_back(e.k); for (int i = 0; i < hi; i++) if (val[i]) skeys.push_back(val[i]); sort(skeys.begin(), skeys.end()); skeys.erase(unique(skeys.begin(), skeys.end()), skeys.end()); }
    int known(u64 v) { return look(v) >= 0 ? 0 : C[cfind(v)].k ? 1 : 9; }
    vector<u64> chain(u64 t, int width, double noise) {
        struct N { u64 r; int par; u64 c; int cost; double key; }; vector<N> all{{t, -1, 0, 0, 0}}; vector<int> fr{0}; int bestc = 99, bi = -1; if (known(t) <= 1) return {t};
        for (int d = 0; d < 9 && !fr.empty(); d++) { vector<N> nx;
            for (int f : fr) { u64 r = all[f].r; int cs = all[f].cost + 1; long i = lower_bound(skeys.begin(), skeys.end(), r) - skeys.begin();
                for (long j = max(0L, i - 6); j < min((long)skeys.size(), i + 6); j++) { u64 c = skeys[j]; if (c == r) continue; u64 q = c > r ? c - r : r - c; if (c > r && c > lim) continue; int cc = cs + known(c); int e = known(q); N x{q, f, c, cc, 0}; if (e <= 1) { if (cc + e < bestc || (cc + e == bestc && !rng(3))) { bestc = cc + e; bi = all.size(); all.push_back(x); } continue; } if (cc + 1 >= bestc) continue; x.key = log2((double)q) + 5.0 * cc + noise * rng.u(); nx.push_back(x); } }
            sort(nx.begin(), nx.end(), [](const N& a, const N& b) { return a.key < b.key; }); fr.clear(); for (int k = 0; k < (int)nx.size() && k < width; k++) { fr.push_back(all.size()); all.push_back(nx[k]); } }
        vector<u64> out; if (bi < 0) return out; for (int i = bi; i >= 0; i = all[i].par) { out.push_back(all[i].r); if (all[i].c) out.push_back(all[i].c); }
        return out; }   // from the bottom up
    // ---- exact completion: tiered meet-in-the-middle over K and the pair table, all tests against a bitmap ----
    static const int BMB = 22; vector<unsigned> bm; vector<u64> ks; vector<double> kd; int nk0 = 0;   // ks: K first (nk0), then pair values; padded with 0
    void mitmPrep() { bm.assign(1 << (BMB - 5), 0); ks.clear(); for (int i = 0; i < hi; i++) if (val[i]) ks.push_back(val[i]); nk0 = ks.size(); while (ks.size() & 7) ks.push_back(0); nk0 = ks.size();
        for (auto& e : C) if (e.k && look(e.k) < 0) ks.push_back(e.k); while (ks.size() & 7) ks.push_back(0); kd.resize(ks.size()); for (size_t i = 0; i < ks.size(); i++) { kd[i] = (double)ks[i]; if (ks[i]) { unsigned h = (ks[i] * HM) >> (64 - BMB); bm[h >> 5] |= 1u << (h & 31); } } sortKeys(); }
    template <class F> void probe(u64 v, int from, int to, F cb) {   // cb(x, u): x in ks[from,to), (v, x, u) a triangle, u probably known
        B512 V = _mm512_set1_epi64(v), LM = _mm512_set1_epi64(lim), Z = _mm512_setzero_si512(), One = _mm512_set1_epi64(1), H = _mm512_set1_epi64(HM); __m512d dv = _mm512_set1_pd((double)v), dl = _mm512_set1_pd((double)lim * 1.0000001);
        auto test = [&](__mmask8 m, B512 u, int i) { if (!m) return; B512 h = _mm512_srli_epi64(_mm512_mullo_epi64(u, H), 64 - BMB); __m256i g = _mm512_mask_i64gather_epi32(_mm256_setzero_si256(), m, _mm512_srli_epi64(h, 5), bm.data(), 4);
            __mmask8 k = _mm256_mask_test_epi32_mask(m, _mm256_srlv_epi32(g, _mm512_cvtepi64_epi32(_mm512_and_si512(h, _mm512_set1_epi64(31)))), _mm256_set1_epi32(1));
            if (k) { alignas(64) u64 a[8]; _mm512_store_si512(a, u); while (k) { int j = __builtin_ctz(k); k &= k - 1; cb(ks[i + j], a[j]); } } };
        for (int i = from; i < to; i += 8) { B512 X = _mm512_loadu_si512(&ks[i]); __m512d dx = _mm512_loadu_pd(&kd[i]); __mmask8 a = _mm512_cmpneq_epi64_mask(X, Z) & _mm512_cmpneq_epi64_mask(X, V); if (!a) continue;
            B512 s = _mm512_add_epi64(X, V); test(_mm512_mask_cmple_epu64_mask(a, s, LM), s, i); B512 mx = _mm512_max_epu64(X, V), mn = _mm512_min_epu64(X, V); test(a, _mm512_sub_epi64(mx, mn), i);
            a &= _mm512_cmpgt_epu64_mask(mn, One); if (!a) continue; __mmask8 pm = _mm512_mask_cmp_pd_mask(a, _mm512_mul_pd(dx, dv), dl, _CMP_LE_OQ); if (pm) { B512 p = _mm512_mullo_epi64(X, V); test(_mm512_mask_cmple_epu64_mask(pm, p, LM), p, i); }
            __m512d dmx = _mm512_max_pd(dx, dv), dmn = _mm512_min_pd(dx, dv); B512 q = _mm512_cvtpd_epi64(_mm512_mask_div_pd(dmx, a, dmx, dmn)); B512 r = _mm512_sub_epi64(mx, _mm512_mullo_epi64(q, mn));
            __mmask8 nz = _mm512_mask_cmpneq_epi64_mask(a, r, Z); if (nz && v > (1ULL << 52)) { B512 c = _mm512_cvtpd_epi64(_mm512_mask_div_pd(dmx, a, _mm512_cvtepi64_pd(r), dmn)); q = _mm512_add_epi64(q, c); r = _mm512_sub_epi64(mx, _mm512_mullo_epi64(q, mn)); }
            test(_mm512_mask_cmpeq_epi64_mask(a, r, Z), q, i); } }
    struct Sol { int c; vector<u64> v; };
    static int triOK(u64 a, u64 b, u64 c, u64 lim) { return 1; }
    // solutions of cost <= maxc for v; new values listed bottom up. want: stop after that many of the best cost
    void solve3(u64 v, vector<Sol>& out, int maxc) {   // v = A o B, A,B known (cost 1..3)
        int kv = known(v); if (kv <= 1) { if (kv) out.push_back({1, {v}}); else out.push_back({0, {}}); return; }
        probe(v, 0, ks.size(), [&](u64 x, u64 u) { int a = known(x), b = known(u); if (b > 1 || a + b + 1 > maxc) return; Sol s{a + b + 1, {}}; if (a) s.v.push_back(x); if (b && u != x) s.v.push_back(u); s.v.push_back(v); s.c = s.v.size(); out.push_back(s); }); }
    void solve4(u64 v, vector<Sol>& out, double budget, int want) {   // v = A o (x o B), x in K; or v = x o (A o B)
        double t0 = nowS(); int have = out.size(), n1 = ks.size(); Inv iv[6];
        for (int it = 0; it < 60000; it++) { if (!(it & 15) && nowS() - t0 > budget) break; if ((int)out.size() - have >= want) break;
            u64 A = ks[nk0 + rng(n1 - nk0)]; if (!A || A == v) continue; int m = inverses(v, A, lim, iv);
            for (int i = 0; i < m; i++) { u64 w = iv[i].w; if (w == A || w == v) continue; probe(w, 0, nk0, [&](u64 x, u64 u) { if (u == v || x == v || known(u) != 1) return; Sol s{0, {}}; s.v.push_back(A); if (u != A) s.v.push_back(u); s.v.push_back(w); s.v.push_back(v); s.c = s.v.size(); out.push_back(s); }); } } }
    static long long tierCnt[8];
    bool complete5(u64 t, Sol& best, double budget) {   // tiers 3, 4, 5, 6
        vector<Sol> o; auto pick = [&] { if (o.empty()) return false; int m = 99; for (auto& s : o) m = min(m, s.c); vector<int> id; for (size_t i = 0; i < o.size(); i++) if (o[i].c == m) id.push_back(i); best = o[id[rng(id.size())]]; tierCnt[min(m, 7)]++; return true; };
        solve3(t, o, 3); if (pick()) return true; solve4(t, o, budget, 3); if (pick()) return true;
        // nearest keys: t = c +- r, then r exactly
        vector<pair<u64, u64>> near; long i = lower_bound(skeys.begin(), skeys.end(), t) - skeys.begin(); for (long j = max(0L, i - 150); j < min((long)skeys.size(), i + 150); j++) { u64 c = skeys[j]; if (c == t) continue; near.push_back({c > t ? c - t : t - c, c}); }
        for (int j = 0; j < nk0; j++) { u64 x = ks[j]; if (x < 2) continue; }   // (products x*q +- r are covered by the pair table when q is in K)
        sort(near.begin(), near.end()); double t0 = nowS();
        for (auto& [r, c] : near) { if (nowS() - t0 > budget) break; int kc = known(c); size_t b = o.size(); solve3(r, o, 3); for (size_t k = b; k < o.size(); k++) { auto& s = o[k]; if (kc && find(s.v.begin(), s.v.end(), c) == s.v.end()) s.v.push_back(c); s.v.push_back(t); s.c = s.v.size(); } }
        if (pick()) return true;
        for (int k = 0; k < 3 && k < (int)near.size(); k++) { auto [r, c] = near[k]; int kc = known(c); size_t b = o.size(); solve4(r, o, budget, 2); for (size_t q = b; q < o.size(); q++) { auto& s = o[q]; if (kc && find(s.v.begin(), s.v.end(), c) == s.v.end()) s.v.push_back(c); s.v.push_back(t); s.c = s.v.size(); } }
        return pick(); }
    double mbud = 0.03;
    bool attach(u64 t) { int s = look(t); if (s >= 0) { if (!isS.get(s) && !isT.get(s)) { isT.set(s); tslots.push_back(s); fullD(); } return true; }
        for (int tries = 0;; tries++) { if (attachOnce(t)) return true; if (tries > 40) return false; for (int k = 0; k < 3000; k++) { auto& e = C[rng() & cm]; if (e.k > 1 && look(e.k) < 0 && (e.k < t || k > 2000)) { insert(e.k); break; } } fullD(); } }
    bool attachOnce(u64 t) { int s = look(t); if (s >= 0) { if (!isS.get(s) && !isT.get(s)) { isT.set(s); tslots.push_back(s); fullD(); } return true; }
        mitmPrep(); vector<u64> c; Sol so; if (mbud > 0 && complete5(t, so, mbud)) c = so.v; else for (double nz : {8.0, 0.0, 20.0}) { c = chain(t, 60, nz); if (!c.empty()) break; } if (c.empty()) return false;
        for (bool any = true; any;) { any = false; for (u64 v : c) if (look(v) < 0 && C[cfind(v)].k) { insert(v); any = true; } }
        s = look(t); if (s < 0) { cerr << "attach: chain broken\n"; exit(4); } isT.set(s); tslots.push_back(s); return fullD(); }
    void detach(int s) { isT.clr(s); tslots.erase(find(tslots.begin(), tslots.end(), s)); }
    void clean() { fullD(); while (freeB.count()) { int u = freeB.nth(rng(freeB.count())); removeWithDeps(u); fullD(); } }
    void annealFor(double secs, double za, double zb) { double t0 = nowS(); for (long long it = 0;; it++) { if (!(it & 31)) { double f = (nowS() - t0) / secs; if (f >= 1) break; z = za * pow(zb / za, f); } step(); } }
    vector<u64> snap() { vector<u64> o; for (int i = 0; i < hi; i++) if (val[i] && !isS.get(i)) o.push_back(val[i]); return o; }
    // move from the current set to another one by differences (cheaper than init); targets restored from tset
    void restore(const vector<u64>& set, const vector<u64>& tset) { unordered_set<u64> W(set.begin(), set.end()); vector<int> del; for (int i = 0; i < hi; i++) if (val[i] && !isS.get(i) && !W.count(val[i])) del.push_back(i);
        for (int s : del) { if (isT.get(s)) detach(s); erase(s); } for (u64 v : set) if (look(v) < 0) insert(v); memset(&isT, 0, 64); tslots.clear(); for (u64 t : tset) { int s = look(t); isT.set(s); tslots.push_back(s); } if (!fullD()) { cerr << "restore: broken\n"; exit(6); } }
    long long lnsN = 0, lnsAcc = 0, lnsImp = 0;
    // joint multi-target moves: detach k targets, re-anneal the rest, attach them again by exact search, re-anneal, accept by temperature
    void lns(double secs, int kmax, double tau, double za, double Ta, double Tb, int trace) {
        vector<u64> tset; for (int t : tslots) tset.push_back(val[t]); clean(); vector<u64> cur = snap(); int cc = cost(); note(); double t0 = nowS(); int lt = -1;
        for (;;) { double f = (nowS() - t0) / secs; if (f >= 1) break; double Te = Ta * pow(Tb / Ta, f); if (trace && (int)(f * trace) != lt) { lt = f * trace; cerr << "  lns " << f << " cur " << cc << " best " << best << " n " << lnsN << " acc " << lnsAcc << " imp " << lnsImp << "\n"; }
            int k = 1 + rng(kmax); vector<u64> out; int s0 = tslots[rng(tslots.size())]; vector<pair<double, int>> rel;   // targets that share most dominators with a random one, with noise
            for (int s : tslots) { Bits b; St(b, band(L(D[s]), L(D[s0]))); rel.push_back({s == s0 ? -1e9 : -b.count() * rng.u(), s}); } sort(rel.begin(), rel.end()); for (int i = 0; i < k && i < (int)rel.size(); i++) out.push_back(val[rel[i].second]);
            for (u64 t : out) detach(look(t)); clean(); if (tau > 0) { annealFor(tau, za, 0.2); clean(); }
            for (int i = out.size(); i > 1; i--) swap(out[i - 1], out[rng(i)]); bool ok = true; for (u64 t : out) if (!attach(t)) { ok = false; break; }
            if (ok && tau > 0) annealFor(tau, za, 0.2); if (ok) clean(); lnsN++; int c = ok ? cost() : 1 << 20;
            if (c <= cc || rng.u() < exp((cc - c) / Te)) { lnsAcc++; if (c < cc) lnsImp++; cc = c; cur = snap(); note(); } else restore(cur, tset); } }
    // plateau probe: constant-length walk; every `every` accepted swaps count the insertions that would shorten the program, with state features
    void probe(const string& id, double secs, int every) {
        clean(); double t0 = nowS(); int c0 = cost(); long long sw = 0, lastS = -1;
        while (nowS() - t0 < secs) {
            if (sw % every == 0 && sw != lastS) { lastS = sw; int imp = 0, nb = 0; vector<u64> cs = cand; for (u64 w : cs) { triangles(w); if (wt.empty()) continue; Bits F; St(F, evalInsert(w)); int k = F.count(); bool im = false; if (k) { nb++; int o[MX]; for (int i = 0; i < k && !im; i++) { int u = F.nth(i); if (!D[MX].get(u) && dependents(u, o) >= 2) im = true; } }
                    undoEval(); if (k >= 2 && !im) { int s = insert(w); fullD(); Bits G = freeB; G.clr(s); int g = G.count(); for (int i = 0; i < g && !im; i++) { int u = G.nth(i); u64 uv = val[u]; vector<u64> gv; int o[MX]; int m = dependents(u, o); bool bad = false; for (int j = 0; j < m; j++) { bad |= o[j] == s; gv.push_back(val[o[j]]); } if (bad) continue; for (u64 v : gv) erase(look(v)); fullD(); Bits H = freeB; H.clr(s); if (H.count()) im = true; for (int j = m - 1; j >= 0; j--) insert(gv[j]); s = look(w); fullD(); if (i + 1 < g) { G = freeB; G.clr(s); g = G.count(); } } erase(look(w)); fullD(); }
                    imp += im; }
                long sd = 0, s2 = 0; vector<int> dep(MX); for (int t : tslots) { sd += D[t].count(); for (int i = 0; i < hi; i++) if (D[t].get(i)) dep[i]++; } int d1 = 0; for (int i = 0; i < hi; i++) if (val[i] && !isS.get(i) && !isT.get(i)) { s2 += (long)dep[i] * dep[i]; d1 += dep[i] == 1; }
                double lg = 0; for (int i = 0; i < hi; i++) if (val[i]) lg += log2(dval[i]); cout << "Q " << id << " " << c0 << " " << imp << " " << nb << " " << nTri << " " << cand.size() << " " << sd << " " << s2 << " " << d1 << " " << cn << " " << (int)lg << "\n"; }
            u64 w = cand[rng(cand.size())]; triangles(w); if (wt.empty()) continue; Bits F; St(F, evalInsert(w)); int k = F.count(); if (!k) { undoEval(); continue; } int u = F.nth(rng(k)), o[MX]; int m = dependents(u, o); if (m != 1 || D[MX].get(u)) { undoEval(); continue; } keepEval(); insert(w, true); erase(u); fullD(); if (freeB.count()) { insert(cand[0] == 0 ? 1 : lastErased); fullD(); erase(look(w)); fullD(); continue; } sw++; } }
    u64 lastErased = 0;
    // population search: a child starts from the union of two parents (all their values, cross triangles included) and is cooled
    long long gaN = 0, gaImp = 0; int gaPop = 8; double gaFrac = 1;
    void ga(const Puzzle& p, double secs, double tau, double gsecs, double za, double zb, int dict, int order, int trace) {
        double t0 = nowS(); vector<pair<int, vector<u64>>> pop; int B = 1 << 30; vector<u64> bs; int lt = -1; int init0 = 0;
        auto finish = [&](vector<u64> set, double a) { best = 1 << 30; init(p, set); note(); annealFor(tau, a, zb); clean(); note(); if (best < B) { B = best; bs = bestSet; } return make_pair(best, bestSet); };
        for (int i = 0; i < gaPop && nowS() - t0 < secs * 0.6; i++) { pop.push_back(finish(grow(p, gsecs, 1.5, 0.2, dict, order, 0), za)); init0 = B; }
        while (nowS() - t0 < secs) { double f = (nowS() - t0) / secs; if (trace && (int)(f * trace) != lt) { lt = f * trace; double m = 0; for (auto& x : pop) m += x.first; cerr << "  ga " << f << " init " << init0 << " best " << B << " mean " << m / pop.size() << " n " << gaN << " imp " << gaImp << "\n"; }
            int a = rng(pop.size()), b = rng(pop.size() - 1); if (b >= a) b++; vector<u64> u = pop[a].second; unordered_set<u64> S(u.begin(), u.end()); vector<u64> tb = pop[b].second; for (u64 v : tb) if (S.insert(v).second) u.push_back(v); if ((int)u.size() > MX - 40) break;
            auto c = finish(u, za); gaN++; unordered_set<u64> cs(c.second.begin(), c.second.end()); auto ov = [&](int i) { int k = 0; for (u64 v : pop[i].second) k += cs.count(v); return k; };
            int w = ov(a) >= ov(b) ? a : b; if (c.first < pop[w].first) gaImp++; if (c.first <= pop[w].first) pop[w] = c; }
        best = B; bestSet = bs; }
    // growth: targets enter one by one, the partial program is annealed in between
    vector<u64> grow(const Puzzle& p, double secs, double za, double zb, int dict, int order, int verbose) {
        Puzzle q = p; q.targets.clear(); init(q, {}); for (int i = 0; i < dict; i++) for (int k = 0; k < 3000; k++) { auto& e = C[rng() & cm]; if (e.k > 1 && look(e.k) < 0 && e.k < 1000000) { insert(e.k); break; } } fullD();
        vector<u64> tg; for (u64 t : p.targets) if (look(t) < 0) tg.push_back(t); sort(tg.begin(), tg.end()); if (order == 1) for (int i = tg.size(); i > 1; i--) swap(tg[i - 1], tg[rng(i)]); if (order == 2) reverse(tg.begin(), tg.end());
        double W = 0, w = 0; for (size_t i = 0; i < tg.size(); i++) W += i + 1;
        for (size_t i = 0; i < tg.size(); i++) { int c0 = cost(); if (!attach(tg[i])) { cerr << "attach failed\n"; exit(5); } int c1 = cost(); annealFor(secs * (i + 1) / W, za, zb); clean(); if (verbose) cerr << "   t" << i + 1 << ": " << c0 << " +" << c1 - c0 << " -> " << cost() << "\n"; }
        vector<u64> out; for (int i = 0; i < hi; i++) if (val[i] && !isS.get(i)) out.push_back(val[i]); return out; }
    double T = 0.3, lam = 0, z = 1, p1 = 0; /* z: mean number of spare values (grand canonical), p1: share of proposals with one triangle only */ int cost() const { return n - ns; } int core() const { return n - ns - freeB.count(); }
    void removeWithDeps(int u) { int o[MX]; int k = dependents(u, o); for (int i = 0; i < k; i++) erase(o[i]); }
    int ntAll = 0, ntFull = 0;   // targets of the full puzzle: partial programs (growth, detached targets) are never recorded
    void note() { if ((int)tslots.size() < ntAll) return; int c = cost(); if (c < best) { best = c; bestSet.clear(); for (int i = 0; i < hi; i++) if (val[i] && !isS.get(i)) bestSet.push_back(val[i]); } }
    // coupled pair move: insert w1 and a value w2 built from it (w2 also has a triangle with K), then drop >= 2 values.
    // Light insertions (no pair-table updates) until the move is accepted. Precondition: evalInsert(w1) overlay was undone.
    double pp = 0; int pk = 6; long long stPair = 0, stPairEv = 0, stPairImp = 0; Bits Dsv[MX + 1], Dsv2[MX + 1];
    int insertLight(u64 v) { triangles(v); int s = slotFree(); addTri(s); val[s] = v; dval[s] = (double)v; act.set(s); hi = max(hi, s + 1); n++; unsigned h = (v * HM) >> 48; bloom[h >> 5] |= 1u << (h & 31); unsigned j = (v * HM) >> 52; while (kh[j] >= 0) j = (j + 1) & 4095; kh[j] = s; return s; }
    void eraseLight(int s) { delTri(s); val[s] = 0; dval[s] = 0; act.clr(s); n--; while (hi && !val[hi - 1]) hi--; }
    bool pairMove(u64 w1) {
        results(w1); static vector<u64> W2; W2.clear(); for (int i = 0; i < nres; i++) __builtin_prefetch(&C[(resb[i] * HM) >> 40 & cm]); for (int i = 0; i < nres; i++) { u64 r = resb[i]; if (r > 1 && r != w1 && C[cfind(r)].k && look(r) < 0) W2.push_back(r); } if (W2.empty()) return false;
        int hi0 = hi; memcpy(Dsv, D, sizeof(Bits) * hi); Bits free0 = freeB; int n0 = cost();
        int s1 = insertLight(w1); St(D[s1], L(D[MX])); { wt = tr[s1]; wdeg = dg[s1]; B512 f = evalInsert(w1); Bits d1 = D[MX]; keepEval(); d1.set(s1); D[s1] = d1; }
        int hi1 = hi; memcpy(Dsv2, D, sizeof(Bits) * hi); bool done = false; vector<u64> rem; u64 w2 = 0;
        for (int q = 0; q < pk && !done; q++) { w2 = W2[rng(W2.size())]; triangles(w2); if ((int)wt.size() < 2) continue; stPairEv++;
            Bits F; St(F, evalInsert(w2)); F.clr(s1); if (!F.count()) { undoEval(); continue; } undoEval();
            int s2 = insertLight(w2); int nf = F.count(); rem.clear(); int c0 = n;
            int u = F.nth(rng(nf)); int o[MX]; fullD(); int m = dependents(u, o); bool bad = false; for (int i = 0; i < m; i++) if (o[i] == s1 || o[i] == s2) bad = true;
            if (!bad) { vector<int> gone; vector<u64> gv; for (int i = 0; i < m; i++) { gone.push_back(o[i]); gv.push_back(val[o[i]]); } rem = gv; for (int i : gone) eraseLight(i); rebuildMember(); fullD(); Bits G = freeB; G.clr(s1); G.clr(s2);
                int g = G.count(); if (g) { int u2 = G.nth(rng(g)); int m2 = dependents(u2, o); bool b2 = false; for (int i = 0; i < m2; i++) { if (o[i] == s1 || o[i] == s2) b2 = true; } if (!b2) for (int i = 0; i < m2; i++) rem.push_back(val[o[i]]); }
                done = rem.size() >= 2; for (int i = (int)gv.size() - 1; i >= 0; i--) insertLight(gv[i]); }
            if (!done) { eraseLight(look(w2)); rebuildMember(); if (!bad) { fullD(); hi1 = hi; memcpy(Dsv2, D, sizeof(Bits) * hi); s1 = look(w1); } else { memcpy(D, Dsv2, sizeof(Bits) * hi1); St(freeB, freeOf()); } } else eraseLight(look(w2)); }
        eraseLight(look(w1)); rebuildMember();
        if (done) { insert(w1); insert(w2); for (u64 v : rem) { int q = look(v); if (q < 0 || isT.get(q) || isS.get(q)) { cerr << "PAIR removes " << v << " slot " << q << " T " << (q >= 0 && isT.get(q)) << " S " << (q >= 0 && isS.get(q)) << " nrem " << rem.size() << "\n"; exit(7); } erase(q); } if (!fullD()) { cerr << "PAIR broke derivability\n"; exit(8); } stPair++; if (cost() < n0) stPairImp++; note(); }
        else fullD();
        return done; }
    void step() {
        int nf = freeB.count();
        if (rng() & 1) { if (!nf) return;
            int u = freeB.nth(rng(nf)); int o[MX]; int k = dependents(u, o); double dE = -k + (lam > 0 ? lam * (tr[u].size() + dg[u].size()) : 0);
            if (rng.u() * z < nf) { for (int i = 0; i < k; i++) erase(o[i]); fullD(); stRem++; note(); } return; }
        if (cand.empty()) return; u64 w = cand[rng(cand.size())];
        if (p1 > 0 && rng.u() < p1) { for (;;) { auto& e = C[rng() & cm]; if (e.k && e.cnt == 1 && look(e.k) < 0) { w = e.k; break; } } }
        triangles(w); stEval++; if (wt.empty()) return; int c = wt.size() + wdeg.size();
        Bits F; St(F, evalInsert(w)); int k = F.count();
        if (k && !(rng.u() * (nf + 1) < z && (rng() & 1))) { int u = F.nth(rng(k)); int o[MX]; int m = dependents(u, o); double dE = 1 - m + lam * ((int)(tr[u].size() + dg[u].size()) - c);
            if (D[MX].get(u)) { undoEval(); return; }
            if (dE <= 0 || rng.u() < exp(-dE / T)) { keepEval(); insert(w, true); for (int i = 0; i < m; i++) erase(o[i]); fullD(); stSwap++; note(); } else undoEval(); return; }
        if (!k && !nf && pp > 0 && n < MX - 8 && rng.u() < pp) { undoEval(); pairMove(w); return; }
        if (n < MX - 8 && (k || rng.u() * (nf + 1) < z)) { keepEval(); insert(w, true); fullD(); stAdd++; } else undoEval();
    }
    // derivation order with recipes
    vector<pair<u64, Rec>> nodes() { fullD(); vector<int> pos(MX, -1); for (size_t i = 0; i < ord.size(); i++) pos[ord[i]] = i; vector<pair<u64, Rec>> out;
        for (int v : ord) { if (isS.get(v)) continue; u64 t = val[v]; if (t == 1) { u64 s = val[ord[0]]; out.push_back({1, {'/', s, s}}); continue; }
            int bx = -1, by = -1, bk = 1 << 30; for (auto q : tr[v]) if (pos[q.x] < pos[v] && pos[q.y] < pos[v]) { int k = max(pos[q.x], pos[q.y]); if (k < bk) { bk = k; bx = q.x; by = q.y; } }
            u64 a = val[bx], b = val[by]; Rec r{0, 0, 0}; if (a < b) swap(a, b); if (a + b == t) r = {'+', a, b}; else if ((u128)a * b == t) r = {'*', a, b}; else if (a - b == t) r = {'-', a, b}; else if (a % b == 0 && a / b == t) r = {'/', a, b}; else { cerr << "bad recipe\n"; exit(2); }
            out.push_back({t, r}); }
        return out; }
    bool check() { for (int t : tslots) if (!val[t] || !isT.get(t)) { cerr << "target lost\n"; return false; } if (!fullD()) { cerr << "underivable\n"; return false; }
    // debug: incremental structures against recomputation
        map<u64, int> m; for (int i = 0; i < hi; i++) if (val[i]) { u64 a = val[i]; if (a <= lim / 2) m[2 * a]++; if (a > 1 && a < (1ULL << 32) && a * a <= lim) m[a * a]++;
            for (int j = 0; j < i; j++) if (val[j]) { u64 b = val[j], x = max(a, b), y = min(a, b); if (x + y <= lim) m[x + y]++; m[x - y]++; if (y > 1) { if ((u128)x * y <= lim) m[x * y]++; if (x % y == 0) m[x / y]++; } } }
        size_t nc = 0; for (auto& [k, c] : m) { auto& e = C[cfind(k)]; if (e.k != k || e.cnt != c) { cerr << "C mismatch " << k << " " << c << " vs " << e.cnt << "\n"; return false; } if (c >= 2 && look(k) < 0) { nc++; if (e.pos < 0 || cand[e.pos] != k) { cerr << "cand\n"; return false; } } }
        if (nc != cand.size() || m.size() != cn) { cerr << "sizes " << nc << " " << cand.size() << " " << m.size() << " " << cn << "\n"; return false; }
        int t3 = 0; for (int i = 0; i < hi; i++) if (val[i]) { int s = tr[i].size(); int ex = 0; for (int x = 0; x < hi; x++) if (val[x] && x != i) for (int y = 0; y <= x; y++) if (val[y] && y != i) { u64 a = max(val[x], val[y]), b = min(val[x], val[y]), v = val[i]; bool ok = (a + b == v) || (b > 1 && v > 1 && (u128)a * b == v) || (x != y && a - b == v) || (x != y && b > 1 && v > 1 && a % b == 0 && a / b == v); ex += ok; } if (ex != s) { cerr << "tri mismatch " << val[i] << " " << s << " vs " << ex << "\n"; return false; } t3 += s; }
        return true; }
};

long long Engine::tierCnt[8];
int main(int argc, char** argv) {
    static Engine E; double secs = 10, T0 = 0.3, T1 = 0.3, lam = 0, z0 = 20, z1 = 0.05, p1 = 0; u64 seed = 1; int trace = 0, chk = 0, tries = 64; bool cold = false; double gs = 0, gz = 2, gz1 = 0.2; int dict = 12, order = 0; double prb = 0; int pev = 100; double gas = 0, gtau = 0.2; double ls = 0, ltau = 0.02, lz = 1, lT0 = 0.5, lT1 = 0.15; int lk = 3;
    for (int i = 1; i < argc; i++) { string a = argv[i]; auto f = [&] { return atof(argv[++i]); };
        if (a == "--time") secs = f(); else if (a == "--T0") T0 = f(); else if (a == "--T1") T1 = f(); else if (a == "--z0") z0 = f(); else if (a == "--z1") z1 = f(); else if (a == "--grow") gs = f(); else if (a == "--gz") gz = f(); else if (a == "--gz1") gz1 = f(); else if (a == "--dict") dict = f(); else if (a == "--order") order = f(); else if (a == "--mbud") E.mbud = f(); else if (a == "--lns") ls = f(); else if (a == "--ltau") ltau = f(); else if (a == "--lz") lz = f(); else if (a == "--lT0") lT0 = f(); else if (a == "--lT1") lT1 = f(); else if (a == "--lk") lk = f(); else if (a == "--pp") E.pp = f(); else if (a == "--pk") E.pk = f(); else if (a == "--ga") gas = f(); else if (a == "--gtau") gtau = f(); else if (a == "--pop") E.gaPop = f(); else if (a == "--probe") prb = f(); else if (a == "--pev") pev = f(); else if (a == "--p1") p1 = f(); else if (a == "--lam") lam = f(); else if (a == "--seed") seed = f(); else if (a == "--trace") trace = f(); else if (a == "--check") chk = f(); else if (a == "--tries") tries = f(); else if (a == "--cold") cold = true; }
    Puzzle p;
    while (readPuzzle(cin, p)) {
        auto rec = prune(p, recipesOf(p)); { unordered_set<u64> a(p.targets.begin(), p.targets.end()); for (u64 v : p.starts) a.erase(v); E.ntFull = a.size(); } vector<u64> set; for (auto& x : rec) set.push_back(x.first); E.rng.seed(seed); mt19937_64 rg(seed);
        if (cold) set = E.coldSet(p, 40); if (gas > 0) { E.ga(p, gas, gtau, gs, gz, gz1, dict, order, trace); set = E.bestSet; } else if (gs > 0) { E.p1 = p1; set = E.grow(p, gs, gz, gz1, dict, order, trace); } E.init(p, set); E.best = 1 << 30; if (prb > 0) { E.z = 0.5; E.annealFor(gtau, 1, 0.2); E.probe(p.id, prb, pev); continue; } if (ls > 0) { E.p1 = p1; E.note(); E.lns(ls, lk, ltau, lz, lT0, lT1, trace); set = E.bestSet; E.init(p, set); E.best = 1 << 30; } E.lam = lam; E.stEval = E.stSwap = E.stAdd = E.stRem = 0; double t0 = nowS(); int lt = -1; E.note(); int start = E.best;
        for (long long it = 0;; it++) { if (!(it & 63)) { double f = (nowS() - t0) / secs; if (f >= 1) break; E.T = T0 * pow(T1 / T0, f); E.z = z0 * pow(z1 / z0, f); E.p1 = p1; int q = f * trace; if (trace && q != lt) { lt = q; cerr << "  f " << f << " z " << E.z << " cost " << E.cost() << " core " << E.core() << " best " << E.best << " tri " << E.nTri << " cand " << E.cand.size() << " free " << E.freeB.count() << " ev " << E.stEval << " sw " << E.stSwap << " add " << E.stAdd << " rem " << E.stRem << " pair " << E.stPair << "/" << E.stPairEv << " imp " << E.stPairImp << "\n"; } }
            E.step(); if (chk && it % chk == 0 && !E.check()) { cerr << "CHECK FAILED at " << it << "\n"; return 1; } }
        E.init(p, E.bestSet); auto nd = prune(p, E.nodes()); unordered_map<u64, double> hint; int k = 0; for (auto& x : rec) hint[x.first] = k++;
        vector<array<int, 4>> out; bool ok = schedule(p, nd, out, tries, rg, nullptr) || schedule(p, nd, out, tries, rg, &hint);
        if (trace) { cerr << "  tiers"; for (int i = 1; i < 8; i++) cerr << " " << i << ":" << E.tierCnt[i]; cerr << "\n"; } cerr << "S " << p.id << " ref " << p.prog.size() << " start " << start << " best " << E.best << " sched " << (ok ? (int)out.size() : -1) << " evals/s " << (long long)(E.stEval / secs) << " swaps/s " << (long long)(E.stSwap / secs) << "\n";
        if (ok) { cout << "R " << p.id << " " << p.prog.size() << " " << out.size() << "\n"; for (auto& x : out) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n"; }
        cout << flush;
    }
}

"""Slow-cooling engine + spare values proposed from a list of likely hidden bases (exp M7). usage: python3 tools/build_bases.py ENGINE_DIR -> bin/gcb
List = fresh/bases.py of claude/dreamy-heisenberg-soyyhj, ported: x in [2^8, 2^21) scored by how many targets lie near a multiple of x, best `bper` per octave.
cfg: bs = share of the add events that propose from the list (0 = off, engine unchanged), bper (default 40). An event picks the octave evenly and the rank with weight
1 / (rank + 1); x is added if one instruction away, else with one random helper. Removals stay the engine's own, so the annealing decides. BASES_DUMP=1 prints the list."""
import shutil, subprocess, sys
from pathlib import Path
d = Path('runs/gcb_src'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(Path(sys.argv[1]) / 'engine', d)
def patch(f, *R):
    s = (d / f).read_text()
    for a, b in R: assert s.count(a) == 1, (f, s.count(a), a); s = s.replace(a, b)
    (d / f).write_text(s)
patch('gcg.cpp', ('    bool addOne() { PFS(18, "addOne");\n', '''    // ---- likely hidden bases
    double bsP = 0; vector<vector<u64>> bsL; vector<double> bsW; ll bTry = 0, bIn = 0, bOne = 0, bTwo = 0, bNo = 0;
    void findBases(int per) {
        const u64 lo = 1 << 8, hi = 1 << 21; vector<float> sc(hi - lo, 0.f);
        for (u64 t : P.targets) for (u64 x = lo; x < hi && 20 * x < t; x++) { const u64 r = t % x, e = min(r, x - r); if (8 * e + 4 < x) sc[x - lo] += (float)(log2((double)x / (2.0 * e + 1)) - 2); }
        for (u64 o = lo; o < hi; o *= 2) { vector<u64> v; for (u64 x = o; x < 2 * o; x++) if (sc[x - lo] > 0) v.push_back(x);
            const size_t k = min<size_t>(per, v.size()); partial_sort(v.begin(), v.begin() + k, v.end(), [&](u64 a, u64 b) { return sc[a - lo] != sc[b - lo] ? sc[a - lo] > sc[b - lo] : a < b; }); v.resize(k); if (k) bsL.push_back(v); }
        double c = 0; for (int i = 0; i < per; i++) bsW.push_back(c += 1.0 / (i + 2));
        if (getenv("BASES_DUMP")) for (auto& v : bsL) for (size_t i = 0; i < v.size(); i++) fprintf(stderr, "B %llu %zu %.2f\\n", v[i], i + 1, sc[v[i] - lo]);
    }
    int addPlaced(u64 w) {   // rel[] from enumerate(w); same bookkeeping as addOne
        int s = addFull(w); double pm = -1, um = 1e18; int t = sup[s];
        if (t >= 0) { int m3[3] = {ta[t], tb[t], tc[t]}; for (int y : m3) if (y != s) pm = max(pm, posv[y]); }
        for (int t2 : inc[s]) { int n3[3] = {ta[t2], tb[t2], tc[t2]}; for (int y : n3) if (y != s && posv[y] > pm) um = min(um, posv[y]); }
        posv[s] = um < 1e17 ? pm + (um - pm) * (0.2 + 0.6 * rng.u()) : pm + 0.5; nAdd++; rAdded(s); return s;
    }
    bool derivable() { for (auto& r : rel) if (relDerives(r)) return true; return false; }
    bool addBase() {
        bTry++; if (bsL.empty()) return false; const auto& v = bsL[rng(bsL.size())]; const double u = rng.u() * bsW[v.size() - 1];
        const u64 x = v[lower_bound(bsW.begin(), bsW.begin() + v.size() - 1, u) - bsW.begin()];
        if (x > L) return false; if (look(x) >= 0) { bIn++; return false; }
        syncPairs(); if (!canAdd()) return false; enumerate(x);
        if (derivable()) { addPlaced(x); bOne++; return true; }
        u64 h = 0; int n = 0; for (int i = 0; i < nal; i++) invOps(x, av[i], L, [&](u64 w, int) { if (w != x && look(w) < 0 && pt.count(w) && rng(++n) == 0) h = w; });
        if (!h) { bNo++; return false; }
        enumerate(h); if (!derivable()) { bNo++; return false; } addPlaced(h);
        enumerate(x); if (!canAdd() || !derivable()) { bNo++; return true; } addPlaced(x); bTwo++; return true;
    }
    bool addOne() { PFS(18, "addOne");
        if (bsP > 0 && rng.u() < bsP) return addBase();
'''))
patch('gc_inc.h', ('oH = (int)c.get("h", 0);', 'oH = (int)c.get("h", 0); bsP = c.get("bs", 0); if (bsP > 0) findBases((int)c.get("bper", 40));'),
  ('    void extra() {', '''    void extra() {
        if (bsP > 0) { set<u64> f; for (auto& v : bsL) f.insert(v.begin(), v.end()); int k = 0; for (u64 v : bestSet) k += f.count(v); printf("  BASES try %lld present %lld one %lld two %lld none %lld | listed in final set %d of %zu\\n", bTry, bIn, bOne, bTwo, bNo, k, bestSet.size()); }'''))
for o, x in (('bin/gcb', []),): subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', *x, str(d / 'gcg.cpp'), '-o', o], check=True)

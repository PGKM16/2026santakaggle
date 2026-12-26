"""Builds bin/gcsp = fleongg's slow-cooling engine (Apache 2.0, not committed) + self-pairs.
Blind spot of the engine: a helper w whose only use is w + w or w * w has one pair relation, so the add step (needs two) never offers it, and the rebuild step never tries
X = w + w or X = w * w. Fix: v / 2 and sqrt(v) of every member v count as candidates (same chance as the others), and the rebuild step tries them for X and for its two-step chains.
usage: python3 tools/build_sp.py ENGINE_DIR [OUT] [SRC_DIR]"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[3] if len(sys.argv) > 3 else 'runs/gcsp_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gcg.cpp', 'u64 w = pt.cand[rng(pt.cand.size())]; if (wSel)', '''u64 w = 0;
        if (oSp > 0) { for (int g = 0; g < 200 && !w; g++) { u64 n = pt.cand.size(), r = rng(n + 2 * nal); if (r < n) { w = pt.cand[r]; break; } r -= n; u64 v = av[r >> 1], c = r & 1 ? (v & 1 ? 0 : v / 2) : isq(v); if (c > 1 && look(c) < 0 && pt.count(c) == 1) { w = c; nSp++; } } if (!w) return false; }
        else w = pt.cand[rng(pt.cand.size())];
        if (wSel)''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'oSp = (int)c.get("sp", 1); plan = (int)c.get("plan", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        printf("  SP adds %lld\\n", nSp);\n')
sub('walk.h', '    bool rebuildMove() { PFS(15, "rebuildMove");', '''    int oSp = 1; ll nSp = 0;
    static inline u64 isq(u64 v) { u64 r = (u64)(sqrt((double)v) + 0.5); return r * r == v ? r : 0; }
    bool rebuildMove() { PFS(15, "rebuildMove");''')
sub('walk.h', 'else if (r) w2m.push_back(w); }); }\n', '''else if (r) w2m.push_back(w); }); }
        if (oSp) { u64 h2[2] = {X & 1 ? 0 : X / 2, isq(X)}; for (u64 w : h2) if (w > 1 && first(w)) w2m.push_back(w); }
''')
sub('walk.h', '            { PFS(22, "mul2a"); buildClasses();\n', '''            if (oSp) { auto selfP = [&](u64 w2) { if (w2 < 4 || w2 > L) return; if (!(w2 & 1) && flt1(sf, fw, w2 / 2 * HC)) ph.push_back({w2 / 2, w2, 0}); u64 q = isq(w2); if (q && flt1(sf, fw, q * HC)) ph.push_back({q, w2, 0}); };
              for (int i = 0; i < nk; i++) { if (okM[i]) selfP(X > kv[i] ? X - kv[i] : kv[i] - X); if (okP[i]) selfP(X + kv[i]); } for (u64 w2 : w2m) selfP(w2); }
            { PFS(22, "mul2a"); buildClasses();
''')
sub('deep_inc.h', '    if (lim >= 2) { kind = 4; PFS(27, "deepC2");\n', '''    if (lim >= 2) { kind = 4; PFS(27, "deepC2");
        if (oSp) { size_t j = nl.lb(max<u64>(1, (u64)sqrt((double)X))); auto f = [&](u64 w) { if (w > 1 && w <= L / w) add(w * w, w, 0, 2); }; up(j, 3, f); dn(j, 3, f); if (X > 3) { j = nl.lb(X / 2); auto g = [&](u64 w) { if (w <= L - w) add(2 * w, w, 0, 2); }; up(j, 1, g); dn(j, 1, g); } }
''')
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', sys.argv[2] if len(sys.argv) > 2 else 'bin/gcsp'], check=True); print('built')

"""Slow-cooling engine + unbuilt targets (exp 43). usage: python tools/build_unbuilt.py ENGINE_DIR -> bin/gcu
Options in the arm string: lam0, lam1 (price of an unbuilt target, linear until lamend), lamend (share of the run), pdrop, patt, maxu (most targets unbuilt at once). lam0=0: unchanged engine."""
import shutil, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; O = R / 'runs/gcu_src'; shutil.rmtree(O, ignore_errors=True); shutil.copytree(Path(sys.argv[1]) / 'engine', O); shutil.copy(R / 'src/unbuilt_inc.h', O)
def sub(f, *prs):
    t = (O / f).read_text()
    for a, b in prs: assert t.count(a) == 1, (f, t.count(a), a); t = t.replace(a, b)
    (O / f).write_text(t)
sub('walk.h',
 ('        for (int s : seeds) { vis[s] = true; que[qt++] = s; }\n        if (one >= 0 && !vis[one] && !gone[one]', '        for (int s : seeds) if (!freeMark[s]) { vis[s] = true; que[qt++] = s; }\n        if (one >= 0 && !vis[one] && !gone[one]'),
 ('        int x; int guard = 0; do { x = al[rng(nal)]; } while (fre(x) && ++guard < 100);\n        if (fre(x) || !anyRm(x)) return false;',
  '        if (lamOpen && rng.u() < pDrop) return dropMove();\n        const bool sr = !src.empty() && rng.u() < pAtt; int x; int guard = 0; if (sr) x = src[rng(src.size())]; else { do { x = al[rng(nal)]; } while (fre(x) && ++guard < 100);\n        if (fre(x) || !anyRm(x)) return false; }'),
 ('int f = computeRm(x, oRmCap);', 'int f = computeRm(x, sr ? 0 : oRmCap); if (sr) { f = max(1, (int)(lamNow + rng.u())); if (!lamOpen) nStuck++; }'),
 ('bool ok = applyPlan(x, Rm, bestPlan, up1 ? 1 : 0);', 'bool ok = sr ? attachApply(x, bestPlan) : applyPlan(x, Rm, bestPlan, up1 ? 1 : 0);'),
 ('#include "deep_inc.h"', '#include "deep_inc.h"\n#include "unbuilt_inc.h"'))
sub('gcg.cpp',
 ('sNow = s; gcUp =', 'sNow = s; unbSet(fr); if (!src.empty() && !lamOpen && nStuck > 400 * (ll)src.size()) forceAttach(src[rng(src.size())]); gcUp ='),
 ('if (s >= shrS) shrT0 = tn;', 'if (s >= shrS || !src.empty()) shrT0 = tn;'),
 ('set<u64> have(P.start.begin(), P.start.end());', 'set<u64> have; for (int q : seeds) have.insert(val[q]);'))
sub('gc_inc.h',
 ('    void endCycle() {', '    void endCycle() { closeAll();'),
 ('if (trPath.empty() || fr', 'if (trPath.empty() || !src.empty() || fr'),
 ('coolLoop(c0, T, shi, slo); endCycle();\n        }\n    }', 'unbInit(); coolLoop(c0, T, shi, slo); endCycle();\n        }\n    }'),
 ('        plan = (int)c.get("plan", 0);', '        lam0 = c.get("lam0", 0); lam1 = c.get("lam1", lam0); lamEnd = c.get("lamend", 0.6); maxU = (int)c.get("maxu", 2); pDrop = c.get("pdrop", 0.1); pAtt = c.get("patt", 0.3);\n        plan = (int)c.get("plan", 0);'),
 ('        if (gHot < 1) printf("  GATE', '        if (lam0 > 0) { printf("  UNB drop %lld attach %lld force %lld | mean unbuilt per tenth", nDrop, nAtt, nForce); for (int i = 0; i < 10; i++) printf(" %.1f", srcSum[i] / max(1ll, srcN[i])); printf("\\n"); }\n        if (gHot < 1) printf("  GATE'))
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', str(O / 'gcg.cpp'), '-o', str(R / 'bin/gcu')], check=True)

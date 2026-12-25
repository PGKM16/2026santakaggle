"""Builds bin/gcleash = bin/gcrelay (tools/build_relay.py) plus a leash: a price for losing helpers of the start program.
m = number of start helpers (no starting values, no targets) that are missing from the current set. Energy E(m) = lam * d + lq * d * d / 2 with d = max(0, m - lb).
A removal or rebuild that raises E by dE is accepted with probability exp(-dE); bringing a start helper back is always free, so the balance of the annealer is kept.
Only the cooling pays the price: measuring and the final clean-up prune freely, so a program can still get shorter at the end.
Options in the cfg line: lb=<budget; negative = no leash> lam=<price per helper over the budget> lq=<rise of that price per helper>. With lb=-1 the run is that of gcrelay.
usage: python3 tools/build_leash.py ENGINE_DIR"""
import os, shutil, subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, 'tools/build_relay.py', sys.argv[1]], check=True); src, dst = Path('runs/gcrelay_src'), Path('runs/gcleash_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('engine.h', '    bool ppHot = false; double posv[MV];', '''    // leash: lkP = start helpers present now, kept up to date by addLight / delLight
    int lkB = -1, lkP = 0; double lkL = 0, lkQ = 0; bool lkOn = false; ll lkNo = 0, lkYes = 0; unordered_set<u64> lkRef; bool isRef[MV] = {};
    double lkE(int m) const { double d = max(0, m - lkB); return lkL * d + lkQ * d * d / 2; }
    int lkMiss() const { return (int)lkRef.size() - lkP; }
    bool lkOk(int dm) { if (lkB < 0 || !lkOn || dm <= 0) return true; double e = lkE(lkMiss() + dm) - lkE(lkMiss()); if (e <= 0) return true; if (rng.u() < exp(-e)) { lkYes++; return true; } lkNo++; return false; }
    void lkInit(const vector<u64>& S) { lkRef.clear(); for (u64 v : S) { int s = look(v); if (s < 0 || (!isS[s] && !isT[s])) lkRef.insert(v); } lkP = 0; for (int i = 0; i < nal; i++) { isRef[al[i]] = lkRef.count(av[i]) > 0; lkP += isRef[al[i]]; } }
    bool ppHot = false; double posv[MV];''')
sub('engine.h', '        if (w == 1) one = s;\n', '        if (w == 1) one = s;\n        isRef[s] = lkB >= 0 && lkRef.count(w) > 0; lkP += isRef[s];\n')
sub('engine.h', '        alive[s] = false; freeS.push_back(s);', '        lkP -= isRef[s]; isRef[s] = false; alive[s] = false; freeS.push_back(s);')
sub('engine.h', 'if (u == keep || !alive[u] || !removable(u)) continue;', 'if (u == keep || !alive[u] || !removable(u)) continue; if (isRef[u] && !lkOk(1)) continue;')
sub('gcg.cpp', 'if (frz[u]) return; nTry++;', 'if (frz[u]) return; if (isRef[u] && !lkOk(1)) return; nTry++;')
sub('walk.h', '        stRbHit++; vector<u64> bestPlan(bp, bp + nbp);', '''        if (lkB >= 0 && lkOn) { int dm = 0; for (int r : Rm) if (isRef[r]) { bool keep = false; for (int i = 0; i < nbp; i++) keep |= bp[i] == val[r]; dm += !keep; } for (int i = 0; i < nbp; i++) if (look(bp[i]) < 0 && lkRef.count(bp[i])) dm--; if (!lkOk(dm)) return false; }
        stRbHit++; vector<u64> bestPlan(bp, bp + nbp);''')
sub('gc_inc.h', 'coolLoop(clk(), T, hi, lo); ppThaw();', 'lkOn = true; coolLoop(clk(), T, hi, lo); lkOn = false; lkM[i] = lkMiss(); ppThaw();')
sub('gc_inc.h', 'int n = ptN; vector<vector<u64>> S(n, bestSet);', 'if (lkB >= 0) lkInit(bestSet); int n = ptN; vector<int> lkM(n, 0); vector<vector<u64>> S(n, bestSet);')
sub('gc_inc.h', 'printf(" %d/%d", c[i], anc[i]); printf("\\n");', 'printf(" %d/%d", c[i], anc[i]); if (lkB >= 0) { printf(" | LOST"); for (int x : lkM) printf(" %d", x); } printf("\\n");')
sub('gc_inc.h', 'rLim = (int)c.get("rlim", 3);', 'rLim = (int)c.get("rlim", 3); lkB = (int)c.get("lb", -1); lkL = c.get("lam", 0); lkQ = c.get("lq", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (lkB >= 0) printf("  LEASH ref %zu budget %d paid %lld refused %lld\\n", lkRef.size(), lkB, lkYes, lkNo);\n')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcleash'], check=True); print('built gcleash')

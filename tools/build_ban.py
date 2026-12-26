"""Builds bin/gcban: the engine of bin/gcpop (tools/build_drift.py) plus a list of forbidden values (exp M25). Environment GCR_BAN=<file>, lines 'PUZZLE_ID v v v ...':
a listed value is never added (single adds, rebuild moves, final repair); targets and starting values are exempt; a listed value of the start program may leave but not return.
Option fr1=1 in the cfg line: the value 1 can be removed during the cooling like any other helper (the original never removes it before the final prune, although it costs an instruction).
Without GCR_BAN and fr1 the engine is unchanged. Prints '  BAN n listed, k in the final set'.   usage: python3 tools/build_ban.py ENGINE_DIR"""
import subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, str(Path(__file__).with_name('build_drift.py')), sys.argv[1], 'gcban'], check=True); d = Path('runs/gcban_src')
def sub(f, a, b):
    s = (d / f).read_text(); assert s.count(a) == 1, (f, s.count(a), a); (d / f).write_text(s.replace(a, b))
sub('gcg.cpp', 'if (w > L || look(w) >= 0) return false;\n', 'if (w > L || look(w) >= 0 || isPB(w)) return false;\n')
sub('repair.h', 'if (v == 1 || v > w.L || w.look(v) >= 0) return false;', 'if (v == 1 || v > w.L || w.look(v) >= 0 || w.isPB(v)) return false;')
sub('gc_inc.h', '    void runGC(double secs) {\n', '''    int nBan = 0;
    void loadBan() { const char* h = getenv("GCR_BAN"); if (!h) return; ifstream f(h); string l; pban.init(10);
        while (getline(f, l)) { istringstream is(l); string id; is >> id; if (id != P.id) continue; u64 v; while (is >> v) { if (count(P.targets.begin(), P.targets.end(), v) || count(P.start.begin(), P.start.end(), v)) continue; nBan += pban.insert(v); } }
        hasPban = nBan > 0; }
    void runGC(double secs) {
''')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (hasPban) { int k = 0; for (u64 v : bestSet) k += isPB(v); printf("  BAN %d listed, %d in the final set\\n", nBan, k); }\n')
sub('gcg.cpp', 'w->setCfg(C); w->jobSeed = J.seed;', 'w->setCfg(C); w->loadBan(); w->jobSeed = J.seed;')
sub('engine.h', 'if (alive[s] && removable(s) && s != one) remM', 'if (alive[s] && removable(s) && (s != one || fr1)) remM')
sub('engine.h', 'int one = -1; vector<int> seeds;', 'int one = -1; bool fr1 = false; vector<int> seeds;')
sub('gcg.cpp', 'r = removable(u) && u != one && tryRemove(u);', 'r = removable(u) && (u != one || fr1) && tryRemove(u);')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); fr1 = c.get("fr1", 0) > 0; if (one >= 0) setRemM(one);')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(d / 'gcg.cpp'), '-o', 'bin/gcban'], check=True); print('built gcban with ban list')

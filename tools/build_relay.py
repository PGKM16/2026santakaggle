"""Builds bin/gcrelay = gcpop (tools/build_drift.py) that also reports every final replica of plan=7. The original writes only the program of the LAST replica,
which is often longer than the best one, so a relay would start from the wrong program. Search itself is unchanged.
Extra stdout lines: 'FSET <len> <values>' per replica and for the best shrink; 'FPROG <len> <op a b d ...>' for each one that is placed in 48 registers.
usage: python3 tools/build_relay.py ENGINE_DIR [ban]   (cfg: rlim=<longest set to place, over the start> rpl=<seconds per placement>)"""
import os, subprocess, sys
from pathlib import Path
BASE, OUT = ('gcban', 'gcrban') if 'ban' in sys.argv[2:] else ('gcrelay', 'gcrelay')   # ban: on top of tools/build_ban.py (options fr1=1, GCR_BAN) -> bin/gcrban
subprocess.run([sys.executable, 'tools/build_ban.py' if BASE == 'gcban' else 'tools/build_drift.py', sys.argv[1]] + (['gcrelay'] if BASE == 'gcrelay' else []), check=True); dst = Path(f'runs/{BASE}_src')
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', 'if (g + 1 == ppSeg) { endCycle(); c[i] = ends.back(); }', 'if (g + 1 == ppSeg) { endCycle(); c[i] = ends.back(); S[i] = curSetOrdered(); }')
sub('gc_inc.h', 'c[b] = c[a]; anc[b] = anc[a]; } } } }\n    }\n', '''c[b] = c[a]; anc[b] = anc[a]; } } } }
        vector<u64> keepS = curSetOrdered(); vector<int> o(n); iota(o.begin(), o.end(), 0); stable_sort(o.begin(), o.end(), [&](int a, int b) { return c[a] < c[b]; });
        auto show = [&](const vector<u64>& V) { printf("FSET %zu", V.size()); for (u64 v : V) printf(" %llu", (unsigned long long)v); printf("\\n"); };
        auto prg = [&](const vector<Ins>& V) { printf("FPROG %zu", V.size()); for (auto& I : V) printf(" %c %d %d %d", I.op, I.a, I.b, I.d); printf("\\n"); };
        if (!shrProg.empty()) { show(shrSet); prg(shrProg); }
        for (int i : o) { show(S[i]); if (c[i] > startLen + rLim) continue; vector<Ins> out; if (loadSet(S[i]) && place(out, rPl, 1 << 30)) prg(out); }
        loadSet(keepS); fflush(stdout);
    }
''')
sub('gc_inc.h', '    void runPop(double secs) {', '    int rLim = 3; double rPl = 3;\n    void runPop(double secs) {')
sub('gc_inc.h', 'ppSeg = (int)c.get("seg", 24);', 'ppSeg = (int)c.get("seg", 24); rLim = (int)c.get("rlim", 3); rPl = c.get("rpl", 3);')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', f'bin/{OUT}'], check=True); print('built', OUT)

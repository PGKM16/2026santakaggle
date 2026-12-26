"""Builds bin/gclong: bin/gcpop (tools/build_drift.py, on fleongg's slow-cooling engine, Apache 2.0) plus saved states for plan=7, so one cooling can last many hours.
  python3 tools/build_long.py [NAME=gclong]           (needs runs/gcpop_src, i.e. build_drift.py ENGINE_DIR gcpop first; writes bin/NAME)
Option fr1=1 in the cfg line (long_run.py: "fr1": 1 in the job): the value 1 can be removed during the cooling like any other helper (found and first patched by gifted-mayer,
tools/build_ban.py there). Default off = same run as before. The state format is the same, so a run may switch at any piece end.
Environment GCL_CK=<dir>: after every copy of every step (n * seg per run) the state goes to <dir>/<id>_<GCL_TAG>.ck (elapsed clock seconds, step, copy, lengths, ancestors, all n value sets)
and the best program found on the way to <...>.prog. If the file exists the run goes on from there. The last step is always repeated as a whole. Without GCL_CK the engine is unchanged."""
import os, shutil, subprocess, sys
from pathlib import Path
NAME = sys.argv[1] if len(sys.argv) > 1 else 'gclong'; src, dst = Path('runs/gcpop_src'), Path(f'runs/{NAME}_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runPop(double secs) {\n', r'''    string lgF() { const char* d = getenv("GCL_CK"); if (!d) return ""; const char* t = getenv("GCL_TAG"); return string(d) + "/" + P.id + "_" + (t ? t : "0") + ".ck"; }
    void lgSave(const string& fn, double el, int g, int i, const vector<vector<u64>>& S, const vector<int>& c, const vector<int>& anc) {
        if (shrBest < startLen && !shrProg.empty()) { string pt = fn + ".prog.tmp"; FILE* f = fopen(pt.c_str(), "w"); if (f) { fprintf(f, "%zu\n", shrProg.size()); for (auto& I : shrProg) fprintf(f, "%c %d %d %d\n", I.op, I.a, I.b, I.d); bool ok = !ferror(f); ok &= !fclose(f); if (ok) rename(pt.c_str(), (fn + ".prog").c_str()); } }
        string t = fn + ".tmp"; FILE* f = fopen(t.c_str(), "w"); if (!f) return; fprintf(f, "LONG1 %.2f %d %d %zu\n", el, g, i, S.size());
        for (size_t q = 0; q < S.size(); q++) { fprintf(f, "%d %d %zu", c[q], anc[q], S[q].size()); for (u64 v : S[q]) fprintf(f, " %llu", (unsigned long long)v); fprintf(f, "\n"); }
        fprintf(f, "END\n"); bool ok = !ferror(f); ok &= !fclose(f); if (ok) rename(t.c_str(), fn.c_str()); }
    bool lgLoad(const string& fn, double& el, int& g, int& i, vector<vector<u64>>& S, vector<int>& c, vector<int>& anc) {
        ifstream f(fn); string h; size_t n; double e; int g1, i1; if (!(f >> h >> e >> g1 >> i1 >> n) || h != "LONG1" || n != S.size()) return false;
        auto S1 = S; auto c1 = c, a1 = anc; for (size_t q = 0; q < n; q++) { size_t m; if (!(f >> c1[q] >> a1[q] >> m) || m > 5000) return false; S1[q].resize(m); for (auto& v : S1[q]) if (!(f >> v)) return false; }
        if (!(f >> h) || h != "END") return false; S = S1; c = c1; anc = a1; el = e; g = g1; i = i1;
        ifstream p(fn + ".prog"); size_t m; if (p >> m && m < 2000) { vector<Ins> v(m); bool ok = true; for (auto& I : v) { string o; int a, b, d; if (!(p >> o >> a >> b >> d)) { ok = false; break; } I.op = o[0]; I.a = a; I.b = b; I.d = d; } if (ok && (int)m < shrBest && validateProg(P, v) == (int)m) { shrBest = (int)m; shrProg = v; } }
        return true; }
    void runPop(double secs) {
''')
sub('gc_inc.h', 't0 = clk();\n        for (int g = 0; g < ppSeg; g++) { double hi', '''t0 = clk(); const string lf = lgF(); int g0 = 0, i0 = 0;
        if (!lf.empty()) { double el; if (lgLoad(lf, el, g0, i0, S, c, anc)) { t0 -= el; printf("  LONG goes on at %.0f s, step %d copy %d\\n", el, g0, i0); } else printf("  LONG new run\\n"); fflush(stdout); }
        for (int g = g0; g < ppSeg; g++) { double hi''')
sub('gc_inc.h', 'for (int i = 0; i < n; i++) { double left = secs - (clk() - t0), T = left / ((ppSeg - g) * n - i);', 'for (int i = g == g0 ? i0 : 0; i < n; i++) { double left = secs - (clk() - t0), T = left / ((ppSeg - g) * n - i);')
sub('gc_inc.h', 'else { pruneAll(-1); c[i] = cost(); } }\n', 'else { pruneAll(-1); c[i] = cost(); if (!lf.empty() && i + 1 < n) lgSave(lf, clk() - t0, g, i + 1, S, c, anc); } }\n')
sub('gc_inc.h', 'if (c[a] < c[b]) { S[b] = S[a]; c[b] = c[a]; anc[b] = anc[a]; } } } }\n', 'if (c[a] < c[b]) { S[b] = S[a]; c[b] = c[a]; anc[b] = anc[a]; } } }\n            if (!lf.empty() && g + 1 < ppSeg) lgSave(lf, clk() - t0, g + 1, 0, S, c, anc); }\n')
# fr1: the value 1 may leave during the cooling
sub('engine.h', 'if (alive[s] && removable(s) && s != one) remM', 'if (alive[s] && removable(s) && (s != one || fr1)) remM')
sub('engine.h', 'int one = -1; vector<int> seeds;', 'int one = -1; bool fr1 = false; vector<int> seeds;')
sub('gcg.cpp', 'r = removable(u) && u != one && tryRemove(u);', 'r = removable(u) && (u != one || fr1) && tryRemove(u);')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); fr1 = c.get("fr1", 0) > 0; if (one >= 0) setRemM(one);')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', f'bin/{NAME}'], check=True); print('built', NAME)

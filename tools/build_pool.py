"""Builds bin/gcv: the drift engine (tools/build_drift.py) plus plan=8, 'delete and rebuild'. Every block starts again from the start program, frees one part of it
(the rest is frozen until the final prune), cools from rhs to slo and writes the pruned value set to a pool file if it is at most sl instructions longer.
Per block, at random: which part (R random helpers, W a stretch of the program: first / last / anywhere, C connected in the operand graph), its size m (8 / 15 / 30 / 60),
the ban share (0 / 0.5 / 1 of the freed values may not come back once removed) and rhs (2 or 10). Pool line: id mode m ban rhs length-start nNew new values.
usage: python tools/build_pool.py ENGINE_DIR     cfg: plan=8 bt=<s per block> sl=<slack>; environment POOL_DIR"""
import subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, str(Path(__file__).with_name('build_drift.py')), sys.argv[1], 'gcv'], check=True); dst = Path('runs/gcv_src')
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gc_inc.h', '    void runGC(double secs) {\n', '''    int poSl = 3;
    void runPool(double secs) {
        drInit(); double t0 = clk(); loadSet(curSetOrdered()); pruneAll(-1); best = cost(); startLen = best; bestSet = curSetOrdered(); vector<u64> C = bestSet; set<u64> C0(C.begin(), C.end()); int hist[16] = {};
        FILE* f = fopen((string(getenv("POOL_DIR")) + "/" + P.id + ".pool").c_str(), "a"); const int sz[4] = {8, 15, 30, 60};
        while (clk() - t0 < secs) {
            loadSet(C); int mode = rng(3), m = sz[rng(4)]; double ban = 0.5 * rng(3), hi = rng(2) ? 10 : 2; vector<u64> H; for (u64 v : C) { int x = look(v); if (x >= 0 && !isT[x] && !isS[x]) H.push_back(v); }
            m = min<int>(m, H.size()); vector<u64> D;
            if (mode == 2) { drReg = m; freeze(); for (u64 v : H) if (!frz[look(v)]) D.push_back(v); drReg = 0; }
            else { if (mode == 0) for (int i = 0; i < m; i++) { swap(H[i], H[i + rng(H.size() - i)]); D.push_back(H[i]); }
                else { int w = rng(3), a = w == 0 ? 0 : w == 1 ? (int)H.size() - m : (int)rng(H.size() - m + 1); D.assign(H.begin() + a, H.begin() + a + m); }
                for (int i = 0; i < nal; i++) frz[al[i]] = !isS[al[i]] && !isT[al[i]]; for (u64 v : D) frz[look(v)] = 0; }
            pban.init(10); hasPban = ban > 0; for (u64 v : D) if (rng.u() < ban) pban.insert(v);
            touchR(); pRbL = 0; coolLoop(clk(), min(drT, secs - (clk() - t0)), hi, slo); gcMode = false; memset(frz, 0, sizeof frz); hasPban = false; touchR(); pruneAll(-1); drN++;
            int c = cost(), d = c - startLen; hist[max(0, min(15, d + 5))]++; if (d > poSl) continue; vector<u64> N; for (u64 v : curSetOrdered()) if (!C0.count(v)) N.push_back(v); if (N.empty()) { drSame++; continue; }
            fprintf(f, "%s %c %d %.1f %.0f %d %zu", P.id.c_str(), "RWC"[mode], m, ban, hi, d, N.size()); for (u64 v : N) fprintf(f, " %llu", (unsigned long long)v); fprintf(f, "\\n"); fflush(f);
            if (c < best) { best = c; bestSet = curSetOrdered(); noteRaw(c, bestSet, startLen); printf("  SHORTER SET %s %d -> %d at %.0f s\\n", P.id.c_str(), startLen, c, clk() - t0); }
        }
        fclose(f); printf("  POOL %s blocks %lld same %lld | length - start, -5..10:", P.id.c_str(), drN, drSame); for (int h : hist) printf(" %d", h); printf("\\n"); loadSet(C); best = startLen; bestProg.clear(); ends.push_back(best);
    }
    void runGC(double secs) {
        if (plan == 8) { runPool(secs); return; }
''')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); poSl = (int)c.get("sl", 3);')
sub('gcg.cpp', 'if (w > L || look(w) >= 0) return false;', 'if (w > L || look(w) >= 0 || (hasPban && pban.has(w))) return false;')
sub('gcg.cpp', '(w->plan == 5 || w->plan == 3) && endProg.empty()', '(w->plan == 5 || w->plan == 3 || w->plan == 8) && endProg.empty()')   # nothing to place: hand back the start
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcv'], check=True); print('built gcv')

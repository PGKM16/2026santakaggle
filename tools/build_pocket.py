"""Builds bin/gcpk = the drift engine (tools/build_drift.py, plan=5) that also writes every accepted equal-length value set holding a value
not seen before to the file $DR_DUMP ('D id n values...'), as the gene pool of bin/gen.  usage: python tools/build_pocket.py ENGINE_DIR"""
import subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, 'tools/build_drift.py', sys.argv[1], 'gcpk'], check=True); d = Path('runs/gcpk_src'); s = (d / 'gc_inc.h').read_text()
a = 'drAcc++; drE += ce;'; assert s.count(a) == 1
s = s.replace(a, a + ' if (const char* dd = getenv("DR_DUMP")) { static thread_local unordered_set<u64> seen; bool nw = false; for (u64 v : C) nw |= seen.insert(v).second; if (nw && c <= startLen) { static mutex mm; lock_guard<mutex> g(mm); static FILE* f = fopen(dd, "a"); fprintf(f, "D %s %d", P.id.c_str(), (int)C.size()); for (u64 v : C) fprintf(f, " %llu", v); fprintf(f, "\\n"); fflush(f); } }')
(d / 'gc_inc.h').write_text(s); subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(d / 'gcg.cpp'), '-o', 'bin/gcpk'], check=True); print('built bin/gcpk')

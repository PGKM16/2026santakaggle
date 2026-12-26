"""runs/gcfr1_src and bin/gcfr1: bin/gcpop plus the option fr1=1 (cfg line): the value 1 may leave during the cooling. Flaw and fix found by gifted-mayer (tools/build_ban.py there)."""
import os, shutil, subprocess
from pathlib import Path
src, dst = Path('runs/gcpop_src'), Path('runs/gcfr1_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('engine.h', 'if (alive[s] && removable(s) && s != one) remM', 'if (alive[s] && removable(s) && (s != one || fr1)) remM')
sub('engine.h', 'int one = -1; vector<int> seeds;', 'int one = -1; bool fr1 = false; vector<int> seeds;')
sub('gcg.cpp', 'r = removable(u) && u != one && tryRemove(u);', 'r = removable(u) && (u != one || fr1) && tryRemove(u);')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); fr1 = c.get("fr1", 0) > 0; if (one >= 0) setRemM(one);')
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcfr1'], check=True); print('built gcfr1')

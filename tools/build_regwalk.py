"""Builds bin/rw (src/regwalk.cpp) on a patched copy of fleongg's slow-cooling engine (Apache 2.0, not committed here): the five steps of
rebuildMove that decide WHAT is free, WHAT is available and HOW a plan is applied become virtual, so regwalk can replace them by
versions that follow the program order and the register limit.   usage: python tools/build_regwalk.py [ENGINE_DIR] [OUT]"""
import shutil, subprocess, sys
from pathlib import Path
src = Path(sys.argv[1] if len(sys.argv) > 1 else 'data/raw/slow-cooling/engine'); out = sys.argv[2] if len(sys.argv) > 2 else 'bin/rw'
dst = Path('runs/rw_src'); shutil.copytree(src, dst, dirs_exist_ok=True); s = (dst / 'walk.h').read_text()
for a in ('bool anyRm(int x)', 'int computeRm(int x, int capRm)', 'void releaseRm()', 'int closureK()', 'bool applyPlan(int x, const vector<int>& Rm, const vector<u64>& plan, int allow)'):
    assert s.count('    ' + a) == 1, a; s = s.replace('    ' + a, '    virtual ' + a)
(dst / 'walk.h').write_text(s); Path(out).parent.mkdir(exist_ok=True)
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', '-I', str(dst), 'src/regwalk.cpp', '-o', out + '.new'], check=True); Path(out + '.new').replace(out); print('built', out)

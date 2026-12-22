"""Build bin/gcj = fleongg's slow-cooling engine (Apache 2.0, not committed) + src/joint_inc.h (cfg key joint=share of
repair moves that are joint). usage: python tools/build_joint.py ENGINE_DIR   (the folder with gcg.cpp)"""
import sys, shutil, subprocess
from pathlib import Path
src, dst = Path(sys.argv[1]), Path('runs/gcj_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst); shutil.copy('src/joint_inc.h', dst)
def sub(f, a, b, n=1):
    s = (dst / f).read_text(); assert s.count(a) == n, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('walk.h', '#include "deep_inc.h"\n', '#include "deep_inc.h"\n#include "joint_inc.h"\n')
sub('gcg.cpp', 'rebuildMove(); nRb++;', '(oJ > 0 && rng.u() < oJ ? jointMove() : rebuildMove()); nRb++;', 2)
sub('gc_inc.h', 'oDeep = (int)c.get("deep", 0);', 'oJ = c.get("joint", 0); oDeep = (int)c.get("deep", 0);')
sub('gc_inc.h', '    void extra() {\n', '    void extra() {\n        if (oJ > 0) { printf("  JOINT try %lld heavy %lld opt %lld | kind hit/acc/gain", jTry, jHeavy, jOpt); for (int k = 1; k < 5; k++) printf(" %d:%lld/%lld/%lld", k, jHit[k], jAcc[k], jGain[k]); printf("\\n"); }\n')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcj'], check=True); print('built bin/gcj')

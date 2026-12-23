"""Builds bin/gck: fleongg's slow-cooling engine (Apache 2.0) with a bent schedule. Cfg options: sk=<s at the bend> fk=<share of the time until the bend>:
s falls geometrically from shi to sk within fk of the time, then from sk to slo. Without fk the engine is unchanged.
usage: python tools/build_knee.py ENGINE_DIR"""
import shutil, subprocess, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path('runs/gck_src'); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub('gcg.cpp', 's = hi * pow(lo / hi, schP == 1 ? fr : pow(fr, schP));', 's = kF > 0 ? (fr < kF ? hi * pow(kS / hi, fr / kF) : kS * pow(lo / kS, (fr - kF) / (1 - kF))) : hi * pow(lo / hi, schP == 1 ? fr : pow(fr, schP));')
sub('gc_inc.h', '    double schP = 1;', '    double kS = 1, kF = 0; double schP = 1;')
sub('gc_inc.h', 'plan = (int)c.get("plan", 0);', 'plan = (int)c.get("plan", 0); kS = c.get("sk", 1); kF = c.get("fk", 0);')
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gck'], check=True); print('built gck')

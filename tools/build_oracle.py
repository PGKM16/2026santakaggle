"""Builds bin/gcoracle = bin/gcrelay (tools/build_relay.py) with one change to the freeze of GCR_HOT with plan=7: a frozen value may be the ROOT of a rebuild (it stays, only free helpers below it are replaced).
In the original every frozen value, all targets included, was skipped by rebuildMove, so a frozen run could not re-derive any target by a rebuild. Removing a frozen value stays impossible: every removal,
also those planned by computeRm, goes through tryRemove, which refuses it.   usage: python3 tools/build_oracle.py  (needs runs/gcrelay_src from build_relay.py)"""
import os, shutil, subprocess
from pathlib import Path
src, dst = Path('runs/gcrelay_src'), Path('runs/gcoracle_src'); shutil.copytree(src, dst, dirs_exist_ok=True); f = dst / 'walk.h'; s = f.read_text()
a = 'while ((fre(x) || frz[x]) && ++guard < 100); if (frz[x]) return false;'; assert s.count(a) == 1; f.write_text(s.replace(a, 'while (fre(x) && ++guard < 100);'))
subprocess.run(['g++', '-O3', '-march=' + os.environ.get('MARCH', 'x86-64-v4'), '-std=c++20', '-pthread', '-w', str(dst / 'gcg.cpp'), '-o', 'bin/gcoracle'], check=True); print('built gcoracle')

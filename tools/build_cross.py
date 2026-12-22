"""Build bin/gcx = fleongg's engine with a job loader that accepts any number of registers (start sets that are unions of
several programs). Results are still 48-register programs. usage: python tools/build_cross.py ENGINE_DIR/engine"""
import sys, shutil, subprocess
from pathlib import Path
dst = Path('runs/gcx_src'); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(sys.argv[1], dst); f = dst / 'gcg.cpp'; s = f.read_text()
a = 'vector<u64> R(48, 0), S;'; assert s.count(a) == 1; s = s.replace(a, 'vector<u64> R(4096, 0), S;')
b = 'S.push_back(R[I.d]); }'; assert s.count(b) == 1; f.write_text(s)
subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', str(f), '-o', 'bin/gcx'], check=True); print('built bin/gcx')

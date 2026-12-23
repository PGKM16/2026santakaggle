"""Builds bin/rc (src/regcool.cpp) against fleongg's slow-cooling engine (Apache 2.0, not committed here).  usage: python tools/build_regcool.py [ENGINE_DIR] [OUT]"""
import subprocess, sys
from pathlib import Path
src = sys.argv[1] if len(sys.argv) > 1 else 'data/raw/slow-cooling/engine'; out = sys.argv[2] if len(sys.argv) > 2 else 'bin/rc'; Path(out).parent.mkdir(exist_ok=True)
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', '-I', src, 'src/regcool.cpp', '-o', out + '.new'], check=True); Path(out + '.new').replace(out); print('built', out)

"""Builds bin/gct = bin/gcpop's source (tools/build_drift.py) plus two rebuild options for the factorial screen (exp T1), defaults unchanged:
upm=<x>: rebuilds may end one longer x times as often as detailed balance says (default 1). f2p=<p>: share of rebuilds with only 2 freed values that are searched (default 1).
usage: python3 tools/build_tune.py   (after build_drift.py ENGINE_DIR gcpop)"""
import shutil, subprocess, os
from pathlib import Path
src, dst = Path("runs/gcpop_src"), Path("runs/gct_src"); shutil.copytree(src, dst, dirs_exist_ok=True)
def sub(f, a, b):
    s = (dst / f).read_text(); assert s.count(a) == 1, (f, a, s.count(a)); (dst / f).write_text(s.replace(a, b))
sub("walk.h", "bool up1 = gcMode ? rng.u() < gcUp :", "bool up1 = gcMode ? rng.u() < min(0.5, gcUp * oUpm) :")
sub("walk.h", "        stHeavy++; syncPairs(); closureK();", "        if (f == 2 && oF2p < 1 && rng.u() >= oF2p) { releaseRm(); return false; }\n        stHeavy++; syncPairs(); closureK();")
sub("walk.h", "    int oRmCap = 6, oPref = 0;", "    double oUpm = 1, oF2p = 1; int oRmCap = 6, oPref = 0;")
sub("gc_inc.h", 'plan = (int)c.get("plan", 0);', 'oUpm = c.get("upm", 1); oF2p = c.get("f2p", 1); plan = (int)c.get("plan", 0);')
subprocess.run(["g++", "-O3", "-march=" + os.environ.get("MARCH", "x86-64-v4"), "-std=c++20", "-pthread", "-w", str(dst / "gcg.cpp"), "-o", "bin/gct"], check=True); print("built gct")

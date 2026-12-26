"""Exp M28c: does the search for plans with 3-5 new values (deepNear) lose its value on long numbers? Profiling copy of gcpop (runs/gcnear_src -> bin/gcnear) run from bank programs, q8:
time share of the parts, plans applied (gain) per call and per second for kind 1 (ordinary rebuild) and kinds 3 4 5 7 (near misses), and bits of the remainder R = |X - P| when a near miss improves the plan.
usage: python3 experiments/near_share.py build | run [SECS]"""
import re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
d = Path('runs/gcnear_src'); W = Path('runs/near'); W.mkdir(parents=True, exist_ok=True)
SETS = [(12, x) for x in ('0986', '0754', '0481', '0854')] + [(15, x) for x in ('0381', '0552')] + [(17, '0827')] + [(18, x) for x in ('0160', '0681', '0262', '0279')]
if sys.argv[1] == 'build':
    shutil.rmtree(d, ignore_errors=True); shutil.copytree('runs/gcpop_src', d)
    def sub(f, a, b, n=1): s = (d / f).read_text(); assert s.count(a) == n, (f, a, s.count(a)); (d / f).write_text(s.replace(a, b))
    s = (d / 'simd.h').read_text(); s = s.replace('pfT[32], pfN[32]', 'pfT[48], pfN[48]').replace('pfNm[32]', 'pfNm[48]'); assert 'pfT[48]' in s; (d / 'simd.h').write_text(s)
    s = (d / 'deep_inc.h').read_text(); s, n = re.subn(r'PFS\((\d+), "(\w+)"\)', lambda m: f'PFS({int(m[1]) + 10}, "{m[2]}")', s); assert n >= 5, n; (d / 'deep_inc.h').write_text(s)
    sub('deep_inc.h', 'strip(z); finishP(z, lim, offer); } nc.clear(); };', 'strip(z); int b0 = bestC; finishP(z, lim, offer); if (bestC < b0) { nrN[kind]++; nrB[kind] += z.R ? 64 - __builtin_clzll(z.R) : 0; } } nc.clear(); };')
    sub('deep_inc.h', 'int oDeep = 0,', 'll nrN[10] = {}, nrB[10] = {}; int oDeep = 0,')
    sub('gc_inc.h', '        if (oDeep) { printf("  RB heavy', '        for (int k = 3; k < 6; k++) printf("  REM %d n %lld bits %.1f\\n", k, nrN[k], nrN[k] ? (double)nrB[k] / nrN[k] : 0.0);\n        for (int k = 0; k < 48; k++) if (pfN[k]) printf("  TIME %s %.4f\\n", pfNm[k], pfT[k] / 1e9);\n        if (oDeep) { printf("  RB heavy')
    subprocess.run(['g++', '-O3', '-march=x86-64-v4', '-std=c++20', '-pthread', '-w', '-DPROF', str(d / 'gcg.cpp'), '-o', 'bin/gcnear'], check=True); print('built')
else:
    secs = int(sys.argv[2]) if len(sys.argv) > 2 else 40; P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
    print('digits id bank | kind 1: gain per 1000 heavy | near: calls % of heavy, kinds 3 4 5 7 gain per 1000 calls | time % of rebuildMove: near, C2, C3, H, list | gain per 1e9 ticks: ordinary, C2 (4), C3 (5), H (7) | bits of accepted remainder kinds 4 5')
    for shi in (20, 5):
        for dig, x in SETS:
            k = 'scored_' + x; g = B[k]; t = W / f'{x}_{shi}'; Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.cfg').write_text(f'q8 deep=1 h=1 M=200 shi={shi} slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2\n')
            Path(f'{t}.jobs').write_text(f'J {k} {secs} 1 {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(i) for i in g))
            o = subprocess.run(['bin/gcnear', '--puzzles', 'data/puzzles.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', '3', '--rb', '0.5', '--cpu', '1', '--cfg', f'{t}.cfg'], capture_output=True, text=True, timeout=1200).stdout; Path(f'{t}.txt').write_text(o)
            T = {a: float(b) for a, b in re.findall(r'TIME (.+?) ([\d.]+)\n', o)}; h, c = map(int, re.search(r'RB heavy (\d+) deep (\d+)', o).groups()); G = {int(a): int(b) for a, b in re.findall(r' (\d):\d+/\d+/(\d+)', o)}; R = dict(re.findall(r'REM (\d) n \d+ bits ([\d.]+)', o))
            r = T['rebuildMove']; q = lambda n: T.get(n, 0); own = r - q('deepNear')
            print(shi, dig, x, len(g), f'| {1000 * G[1] / h:.0f} | {100 * c / h:.0f}%', *(f'{1000 * G[i] / c:.1f}' for i in (3, 4, 5, 7)), '|', *(f'{100 * q(n) / r:.0f}' for n in ('deepNear', 'deepC2', 'deepC3', 'deepH', 'genNear')), '|', *(f'{y:.0f}' if y >= 10 else f'{y:.1f}' for y in (G[1] / own, G[4] / max(q('deepC2'), 1e-9), G[5] / max(q('deepC3'), 1e-9), G[7] / max(q('deepH'), 1e-9))), '|', R.get('4'), R.get('5'), flush=True)

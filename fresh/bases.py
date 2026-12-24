#!/usr/bin/env python3
"""bases.py: likely hidden base numbers x of a puzzle, from its targets alone.

  python3 bases.py data/puzzles.csv scored_0161 [scored_0671 ...] [--per 40] [--lo 8] [--hi 21] [--json]

Idea: many targets of mixed puzzles are t = k*x +- r with small r, for a few hidden x. For every x in
[2^lo, 2^hi) add up, over the targets t > 20x, max(0, log2(x / (2e+1)) - 2), where e is the distance from
t to the nearest multiple of x. Large x score higher by chance, so ranks are only comparable inside one
octave [2^o, 2^(o+1)); the best `per` of each octave are listed.

Output, one line per number:  id  x  octave  rank_in_octave(1=best)  score
--json: {"id": [[x, octave, rank, score], ...]}

Use inside an annealer (as in triad.cpp, --mb / --bper): propose x as an extra unused value while the
search still holds many spares, choosing evenly over octaves and with weight 1/(rank+1) inside one (rank from
1), add one helper if x is not one instruction away, and let the normal moves decide whether it stays.
A list entry is a guess: most are wrong. Checked on 18 bench puzzles (mixed and structured): of 165
helpers that recur in several gcg runs, 51 were in the top 1 % of their octave and 23 in the top 0.1 %."""
import argparse, csv, json, sys
import numpy as np

def scan(targets, lo, hi):
    x = np.arange(1 << lo, 1 << hi, dtype=np.int64); s = np.zeros(len(x), np.float32)
    for t in targets:
        r = t % x; e = np.minimum(r, x - r)
        s += np.where(t > 20 * x, np.maximum(0, np.log2(x / (2.0 * e + 1)) - 2), 0).astype(np.float32)
    return s

def bases(targets, per=40, lo=8, hi=21):
    s = scan(targets, lo, hi); out = []
    for o in range(lo, hi):
        a = (1 << o) - (1 << lo); seg = s[a:a + (1 << o)]
        out += [((1 << o) + int(i), o, k + 1, round(float(seg[i]), 2)) for k, i in enumerate(np.argsort(-seg, kind='stable')[:per]) if seg[i] > 0]
    return out

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('puzzles'); p.add_argument('ids', nargs='+'); p.add_argument('--json', action='store_true')
    for k, v in (('per', 40), ('lo', 8), ('hi', 21)): p.add_argument('--' + k, type=int, default=v)
    a = p.parse_args(); csv.field_size_limit(1 << 30)
    P = {r['id']: json.loads(r['targets']) for r in csv.DictReader(open(a.puzzles)) if r['id'] in a.ids}
    if set(a.ids) - set(P): sys.exit(f'unknown id: {sorted(set(a.ids) - set(P))}')
    R = {i: bases(P[i], a.per, a.lo, a.hi) for i in a.ids}
    if a.json: print(json.dumps(R))
    else:
        for i in a.ids:
            for b in R[i]: print(i, *b)

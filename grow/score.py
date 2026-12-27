"""Growth for the score: 25 mixed puzzles with 12-digit targets, stock settings with the fallback, 1600 s, seed 242 (plan in PLAN.md).   python3 grow/score.py run | report"""
import json, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
import run as g
IDS = ['scored_' + x for x in '0739 0782 0480 0291 0609 0351 0605 0756 0588 0903 0644 0382 0708 0413 0201 0076 0408 0489 0384 0885 0546 0606 0734 0878 0161'.split()]; Z = 242
LOG = g.R / 'grow/score.jsonl'; BANK = g.R / 'grow/score_bank.json'
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run(Z=Z, IDS=IDS):
    P = g.load_puzzles(g.r.PUZ); D = done(); miss = [k for k in IDS if k not in P]; assert not miss, miss
    def f(k):
        try: g.r.save(P, g.one(P, k, Z, name='score'), LOG)
        except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for k in IDS if f'score_{Z}_{k}' not in D]))
def report():
    D = done(); B = json.loads(BANK.read_text()); d, h = [], 0
    for k in IDS:
        if x := D.get(f'score_{Z}_{k}'): d.append((x['proglen'] or 999) - B[k]); h += x['wall'] / 3600; print(k[-4:], 'bank', B[k], 'program', x['proglen'], 'set', x['set'], f'{d[-1]:+d}', '<-- shorter' if d[-1] < 0 else '')
    if d: w = -sum(x for x in d if x < 0); print(f'{len(d)} puzzles, {h:.1f} core h, mean {st.mean(d):+.2f}, equal {d.count(0)}, shorter {sum(x < 0 for x in d)}, {w} instructions saved', f'= {h / w:.1f} core h per instruction' if w else '')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]]()

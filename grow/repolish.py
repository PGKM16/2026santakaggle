"""Second polishing (PLAN.md, "Does repeated reheating go on?"): the polished ends of grow/polish.py within +1 of the bank as starts, same settings, new seeds.   BANK=<bank csv> python3 grow/repolish.py run | show"""
import json, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
import polish as p
LOG = p.R / 'grow/repolish_log.jsonl'; K = '0140 0194 0843 0861 0530 0353 0158'.split(); J = [(k, 262) for k in K] + [(k, 1262) for k in K[:5]]; S = p.done()
done = lambda: {(x['k'], x['seed']): x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def show():
    D = done(); N = p.read_submission(p.os.environ['BANK']); w = {}
    for k, z in J:
        if (k, z) not in D: continue
        x = D[k, z]; b = p.B['scored_' + k]; a, c, n = p.vals(k, x['prog']), p.vals(k, S[k]['prog']), p.vals(k, N['scored_' + k]); w[k] = max(w.get(k, 0), b - x['proglen']); L = open(p.T / f'{k}_{z}.log').read(); v = sorted(int(l.split()[1]) for l in L.split('\n') if l.startswith('FSET '))
        print(k, z, 'bank', b, 'start', x['start'], 'set', x['set'], 'program', x['proglen'], f"{x['proglen'] - x['start']:+d}", 'sets of the copies', v, f'| shared with the start {len(a & c) / min(len(a), len(c)):.0%}, with the bank {len(a & n) / min(len(a), len(n)):.0%}')
    if D: print('runs', len(D), 'mean set minus start', round(st.mean(x['set'] - x['start'] for x in D.values()), 2), '| instructions below the bank, best per puzzle', sum(w.values()))
if __name__ == '__main__':
    if sys.argv[1] == 'run':
        D = done()
        with ThreadPoolExecutor(4) as e: list(e.map(lambda j: p.one(j[0], S[j[0]]['prog'], j[1], LOG), [j for j in J if j not in D]))
    show()

"""Paired summary of bench arms: python3 moves/arms.py [--new] CONTROL ARM [ARM ...]  (--new: seeds 200-215)  (marks: 65 64 67 70 on the four cuts; accepted rebuilds from the local logs)"""
import glob, json, re, statistics as st, sys
b = {'0281': 65, '0318': 64, '0481': 67, '0765': 70}; S = range(100, 116) if '--new' not in sys.argv else range(200, 216); sys.argv = [x for x in sys.argv if x != '--new']; A = {(r['arm'], r['k'][7:11], r['seed']): r for r in map(json.loads, open('moves/runs.jsonl'))}; c = sys.argv[1]
def acc(a):
    v = []
    for k in b:
        for s in S:
            try: o = open(f'runs/moves/{a}_scored_{k}_10_150_{s}.log').read()
            except FileNotFoundError: continue
            v.append([sum(int(x.split('/')[1]) for x in re.findall(r' \d:(\d+/\d+/-?\d+)', re.search(r'kind hit/acc/gain(.*)', o)[1])), int(re.search(r'EV add (\d+)', o)[1]), int(re.search(r'RB heavy (\d+)', o)[1])])
    return [round(st.mean(x)) for x in zip(*v)]
for a in sys.argv[1:]:
    C = [A[a, k, s] for k in b for s in S]; print(a, 'mean %.2f' % st.mean(r['set'] for r in C), 'at best known', sum(r['set'] <= b[r['k'][7:11]] for r in C), 'unfit', sum((r['len'] or 999) != r['set'] for r in C), 'no program', sum(r['len'] is None for r in C), '| per run: accepted rebuilds, additions, searched rebuilds', acc(a))
    if a != c:
        D = []
        for k in b: d = [A[a, k, s]['set'] - A[c, k, s]['set'] for s in S]; D += d; print(f'  {k}: mean {st.mean(A[a, k, s]["set"] for s in S):.2f} shortest {min(A[a, k, s]["set"] for s in S)} minus {c} {st.mean(d):+.2f} (se {st.stdev(d) / len(d)**.5:.2f})')
        print(f'  all: {st.mean(D):+.2f} (se {st.stdev(D) / len(D)**.5:.2f})')

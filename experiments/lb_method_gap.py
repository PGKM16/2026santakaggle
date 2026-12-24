"""Leaderboard evidence for a method gap (docs/CONTRARIAN.md).

Input: top100_by_snapshot.csv from branch claude/kaggle-downloads
(mahdiseddigh/santa-2026-leaderboard-history, extract):
  git show origin/claude/kaggle-downloads:mahdiseddigh/santa-2026-leaderboard-history/top100_by_snapshot.csv > /tmp/top100.csv
  python3 experiments/lb_method_gap.py /tmp/top100.csv 123773
"""
import collections, csv, sys

path, bank = sys.argv[1], int(sys.argv[2])
by = collections.defaultdict(dict)
for r in csv.DictReader(open(path)):
    by[r['snapshot_utc']][r['team']] = (int(float(r['score'])), int(r['submissions']))
snaps = sorted(by)
last = by[snaps[-1]]
print('last snapshot', snaps[-1])
print('teams below our bank', bank, ':', sum(s < bank for s, _ in last.values()))
few = sorted((s, n, t) for t, (s, n) in last.items() if n <= 10 and s < bank)
print('of them with <= 10 submissions:', len(few))
for x in few: print('  ', x)
for d in sorted({s[:10] for s in snaps}):
    s = max(x for x in snaps if x.startswith(d))
    L = sorted(by[s].values())
    lo = [x for x in L if x[1] <= 3]
    print(d, 'rank1', L[0][0], 'rank50', L[min(49, len(L)-1)][0], 'rank100', L[-1][0],
          'best<=3subs', lo[0] if lo else None)

"""Exp G40: warped schedule (W) against plain (P), same engine, paired by seed, and the stored baseline.  python3 experiments/warp_report.py LOG.jsonl"""
import json, statistics as st, sys
b = lambda r: min(x for x in (r["set"], r["len"]) if x); R = [json.loads(l) for l in open(sys.argv[1])]; B = [json.loads(l) for l in open("data/room_baseline.jsonl")]
W, P = ({(r["k"], r["seed"]): b(r) for r in R if r["name"] == n} for n in "WP"); O = {(r["k"], r["seed"]): b(r) for r in B}; K = ["scored_" + x for x in ("0861", "0934", "0782", "0201")]; d = []; o = []; h = [0, 0, 0]
for k in K:
    w, p, q = ([A[k, s] for s in range(1, 17)] for A in (W, P, O)); m = min(w + p + q); e = [x - y for x, y in zip(w, p)]; d += e; o += [x - y for x, y in zip(w, q)]; c = [v.count(m) for v in (w, p, q)]; h = [x + y for x, y in zip(h, c)]
    print(k[-4:], "mean W %.2f P %.2f baseline %.2f | shortest %d %d %d | W-P %+.2f (se %.2f) | at best length %d: W %d P %d baseline %d" % (st.mean(w), st.mean(p), st.mean(q), min(w), min(p), min(q), st.mean(e), st.stdev(e) / 4, m, *c))
print("W-P %+.2f (se %.2f, 64 pairs), shorter/equal/longer %d/%d/%d | W-baseline %+.2f (se %.2f) | at best length W %d P %d baseline %d" % (st.mean(d), st.stdev(d) / 8, sum(x < 0 for x in d), d.count(0), sum(x > 0 for x in d), st.mean(o), st.stdev(o) / 8, *h))

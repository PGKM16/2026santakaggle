"""Exp G39: large population (F32, n=32 k=8, 600 s) against the best of four plain q8 runs of 150 s (fixed seed groups 71-74, 75-78, 79-82, 83-86).  python3 experiments/fork_report.py LOG.jsonl"""
import json, statistics as st, sys
KNOWN = {'scored_0281': 65, 'scored_0318': 64, 'scored_0481': 67, 'scored_0765': 70}; R = [json.loads(l) for l in open(sys.argv[1])]
for q in ("set", "len"):
    F = {(r["k"], r["seed"]): r[q] for r in R if r["name"] == "F32"}; P = {(r["k"], r["seed"]): r[q] for r in R if r["name"] == "plain"}; d = []; hf = hp = 0
    for k in KNOWN:
        f = [F[k, s] for s in range(71, 75)]; g = [min(P[k, 71 + 4 * i + j] for j in range(4)) for i in range(4)]; e = [b - a for a, b in zip(f, g)]; d += e; hf += sum(x <= KNOWN[k] for x in f); hp += sum(x <= KNOWN[k] for x in g)
        allp = [P[k, s] for s in range(71, 87)]; print(q, k[-4:], "F", f, "best of 4", g, "F shorter by %+.2f" % st.mean(e), "| plain mean %.2f min %d" % (st.mean(allp), min(allp)))
    print(q, "F shorter by %+.2f on average, se %.2f (16 pairs), shorter/equal/longer %d/%d/%d; at or below the best known: F %d, groups %d of 16" % (st.mean(d), st.stdev(d) / 16 ** .5, sum(x > 0 for x in d), d.count(0), sum(x < 0 for x in d), hf, hp))

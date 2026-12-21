"""Frontier management CLI.

  python -m tools.frontier score  --puzzles data/puzzles.csv data/best_programs.csv
  python -m tools.frontier merge  --puzzles data/puzzles.csv --out runs/merged.csv a.csv b.csv ...
  python -m tools.frontier gaps   --puzzles data/puzzles.csv --ours runs/merged.csv data/lengths/*.csv

`merge` replays every program in every bank and keeps the shortest valid one per puzzle.
`gaps` compares our lengths with published per-puzzle lengths: wherever a published length is
shorter, a shorter program provably exists — those puzzles are where search time should go.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, write_submission  # noqa: E402


def cmd_score(a):
    P = load_puzzles(a.puzzles)
    for path in a.banks:
        S = read_submission(path)
        ok, tot, bad = 0, 0, []
        for pid, p in P.items():
            try:
                tot += replay(p, S[pid])
                ok += 1
            except (KeyError, ValueError) as e:
                bad.append((pid, str(e)))
        print(f"{path}: {ok}/{len(P)} valid, total {tot:,}" + (f"  ({len(bad)} invalid, e.g. {bad[0]})" if bad else ""))


def cmd_merge(a):
    P = load_puzzles(a.puzzles)
    best, who = {}, {}
    for path in a.banks:
        try:
            S = read_submission(path)
        except Exception as e:  # noqa: BLE001
            print(f"skip {path}: {e}")
            continue
        wins = 0
        for pid, prog in S.items():
            if pid not in P:
                continue
            try:
                n = replay(P[pid], prog)
            except ValueError:
                continue
            if pid not in best or n < len(best[pid]):
                wins += pid in best
                best[pid], who[pid] = prog, path
        print(f"{path}: improved {wins} puzzles")
    missing = set(P) - set(best)
    if missing:
        raise SystemExit(f"no valid program for {len(missing)} puzzles, e.g. {sorted(missing)[:3]}")
    total = write_submission(a.out, P, best)
    print(f"merged -> {a.out}: total {total:,}")


def read_lengths(path) -> dict[str, int]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        if "program" in cols:  # a full submission: use program lengths
            import json
            return {r["id"]: len(json.loads(r["program"])) for r in rd}
        lc = next((c for c in cols if "len" in c.lower() or c.lower() in ("steps", "n", "instructions")), None)
        if lc is None:
            raise ValueError(f"{path}: no length column in {cols}")
        return {r["id"]: int(float(r[lc])) for r in rd}


def cmd_gaps(a):
    P = load_puzzles(a.puzzles)
    ours = {pid: len(prog) for pid, prog in read_submission(a.ours).items()}
    best = {}
    for path in a.lengths:
        L = read_lengths(path)
        tot = sum(L.get(pid, 0) for pid in P)
        print(f"{path}: total {tot:,} over {len(L)} puzzles")
        for pid, n in L.items():
            if pid in ours and n < best.get(pid, (10**9, ""))[0]:
                best[pid] = (n, Path(path).stem)
    rows = sorted(((ours[pid] - n, pid, ours[pid], n, src) for pid, (n, src) in best.items() if n < ours[pid]),
                  key=lambda r: (-r[0], r[2]))
    print(f"\n{len(rows)} puzzles with a proven shorter program, {sum(r[0] for r in rows)} instructions in total")
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "gap", "ours", "best_known", "source", "targets", "limit"])
        for g, pid, o, n, src in rows:
            w.writerow([pid, g, o, n, src, len(P[pid].targets), P[pid].limit])
    for g, pid, o, n, src in rows[:25]:
        print(f"  {pid}: {o} -> {n}  (-{g}, {src})")
    print(f"written to {a.out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score"); s.add_argument("--puzzles", required=True); s.add_argument("banks", nargs="+")
    m = sub.add_parser("merge"); m.add_argument("--puzzles", required=True); m.add_argument("--out", required=True); m.add_argument("banks", nargs="+")
    g = sub.add_parser("gaps"); g.add_argument("--puzzles", required=True); g.add_argument("--ours", required=True)
    g.add_argument("--out", default="runs/gaps.csv"); g.add_argument("lengths", nargs="+")
    a = ap.parse_args()
    Path("runs").mkdir(exist_ok=True)
    {"score": cmd_score, "merge": cmd_merge, "gaps": cmd_gaps}[a.cmd](a)


if __name__ == "__main__":
    main()

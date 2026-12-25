"""Hand value sets that have no 48-register program yet to the engine's repair walk (bin/gcp --finish 1: neutral swaps + schedule annealing,
`Repair::run`), shortest first. The engine resumes from a checkpoint (the start program's value set) and repairs the sets of its .raw file.
python -m tools.repair_sets ID START.csv SETS.json SECS [--exe bin/gcp] [--seed 1]   (SETS.json: list of lists of derived values)
TRAP: only sets shorter than the number of different VALUES of the start program are tried (a program that computes a value twice has fewer values
than instructions). Check 'tried' in the REP line; if it is 0, start from a longer program.
Prints the repaired length; a valid shorter program is printed as JSON on the last line."""
import argparse, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid, values_of


def repair(k, prog, sets, secs, exe='bin/gcp', seed=1, tmp='runs/rep_tmp'):
    P = load_puzzles('data/puzzles.csv'); p = P[k]; T = Path(tmp); T.mkdir(parents=True, exist_ok=True); ck = T / f'{k}_{seed}.ck'
    cur = [v for v in values_of(p, prog)]
    ck.write_text('0.0 %d %s END\n' % (len(cur), ' '.join(map(str, cur))))
    Path(f'{ck}.raw').write_text(''.join('%d %s END\n' % (len(s), ' '.join(map(str, s))) for s in sorted(sets, key=len)))
    j = T / f'{k}_{seed}.jobs'; o = T / f'{k}_{seed}.out'; cfg = T / f'{k}_{seed}.cfg'; o.unlink(missing_ok=True)
    j.write_text(f'J {k} {secs} {seed} {len(prog)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); cfg.write_text('c deep=1 h=1 M=200 shi=40 slo=0.01 shr=0\n')
    r = subprocess.run([exe, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', str(j), '--threads', '1', '--secs', str(secs), '--cyc', str(secs),
                        '--repair', str(secs), '--rb', '0.5', '--cfg', str(cfg), '--out', str(o), '--finish', '1', '--ckdir', str(T)], capture_output=True, text=True).stdout
    L = o.read_text().split('\n') if o.exists() else []
    g = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    ok = g is not None and is_valid(p, g)
    return (g if ok else None), r


if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('id'); q.add_argument('start'); q.add_argument('sets'); q.add_argument('secs', type=float)
    q.add_argument('--exe', default='bin/gcp'); q.add_argument('--seed', type=int, default=1); a = q.parse_args()
    prog = read_submission(a.start)[a.id]; sets = json.load(open(a.sets))
    g, out = repair(a.id, prog, sets, a.secs, a.exe, a.seed)
    print('\n'.join(l for l in out.split('\n') if 'REP' in l or 'start' in l or 'no checkpoint' in l))
    print('start', len(prog), 'sets', sorted(len(s) for s in sets), '-> repaired', len(g) if g else None)
    if g and len(g) < len(prog): print(json.dumps(g))

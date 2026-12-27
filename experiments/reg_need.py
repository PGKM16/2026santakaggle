"""How few registers does the engine's scheduler need for a fixed value set, against time? argv: seconds, items: puzzle:file (json list of values, or a program 'op a b dest'), bin/gcst from tools/build_sp.py"""
import json, os, subprocess, sys, tempfile; sys.path[:0] = ['.', 'experiments']; from concurrent.futures import ThreadPoolExecutor
from santa.core import *; from exam import puzzle; from deep_apply import order
def need(it, secs, seed=1):
    k, f = it.split(':'); p = puzzle(k); x = open(f).read(); J = json.loads(x) if x[0] in '[{' else None; tg = J['targets'] if isinstance(J, dict) else list(p.targets); V = (J['values'] if isinstance(J, dict) else J) if J else values_of(p, [(a[0], *map(int, a[1:])) for a in (l.split() for l in x.split('\n')) if a]); o = order(p, set(V) | set(tg))
    if not o: return it, 'not derivable'
    with tempfile.TemporaryDirectory() as d:
        open(d + '/p.csv', 'w').write('id,starting_values,targets,value_limit,registers\nX,"%s","%s",%d,%d\n' % (json.dumps(list(p.starts)), json.dumps(tg), p.limit, p.registers)); open(d + '/b.csv', 'w').write('id,program\n'); open(d + '/j', 'w').write(f'J X 1 {seed} {len(o)}\n' + ''.join('%s %d %d %d\n' % tuple(q) for q in o))
        r = subprocess.run([os.getcwd() + '/bin/gcst', '--puzzles', 'p.csv', '--best', 'b.csv', '--jobs', 'j', '--threads', '1'], cwd=d, env={**os.environ, 'SCHEDTEST': str(secs)}, capture_output=True, text=True)
    L = [l.split() for l in r.stdout.split('\n') if l.startswith('SCHED')]; return it, len(o), ' '.join(f'{a[2]}@{a[1]}s' for a in L) or r.stderr[-200:]
if __name__ == '__main__':
    with ThreadPoolExecutor(int(os.environ.get('PAR', 4))) as ex:
        for r in ex.map(lambda i: need(i, float(sys.argv[1])), sys.argv[2:]): print(*r, flush=True)

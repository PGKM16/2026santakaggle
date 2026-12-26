import collections
def uses(p, g):   # helper -> number of instructions that read it
    reg = dict(enumerate(p.starts)); u = collections.Counter()
    for o, a, b, d in g:
        x, y = reg[a], reg[b]; u[x] += 1; u[y] += x != y; reg[d] = x + y if o == '+' else x - y if o == '-' else x * y if o == '*' else x // y
    return {v: n for v, n in u.items() if v not in p.starts and v not in p.targets}

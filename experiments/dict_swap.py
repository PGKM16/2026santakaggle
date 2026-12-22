"""Exp 22: is the early dictionary generic or tuned to the targets?
Dictionary = every value a best program builds before its first target (W steps). Control: keep it. Swap: replace it
by a random prefix of the same length, step by step a random one-op value over the current pool whose bit length
matches the original value's (+-1 bit, widened if nothing fits). Both arms are rebuilt by the same solver (joint
decoding: bin/mitm enum + CP-SAT minimum union, repeated while targets become reachable), no reference fallback.
Result per arm: rebuilt DAG size (prefix values that end up unused are pruned) and targets left unreached.
usage: python experiments/dict_swap.py ID [N_SWAPS] [K] [CAP] [ROUNDS]
"""
import sys, random, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pool_depth import P, B
from joint_decode import enum, select
from santa.core import apply_op

OPS = '+-*/'
VERBOSE = bool(__import__('os').environ.get('VERBOSE'))


def prefix_of(p, prog):
    """(W, list of (value, recipe)) for the steps before the first target"""
    T = set(p.targets); regs = list(p.starts) + [None] * (p.registers - len(p.starts)); out = []
    for s, (op, i, j, d) in enumerate(prog):
        a, b = regs[i], regs[j]; v = apply_op(op, a, b)
        if v in T: return s, out
        out.append((v, (op, a, b))); regs[d] = v
    return len(prog), out


def random_prefix(p, orig, rng):
    pool = list(dict.fromkeys(p.starts)); rec = []
    for v0, _ in orig:
        bl = v0.bit_length(); T = set(p.targets)
        for tol in (1, 2, 4, 8, 64):
            c = []
            for a in pool:
                for b in pool:
                    for op in OPS:
                        r = apply_op(op, a, b)
                        if r is not None and 1 <= r <= p.limit and r not in T and abs(r.bit_length() - bl) <= tol and r not in pool:
                            c.append((r, (op, a, b)))
            if c: break
        r, rc = rng.choice(c); pool.append(r); rec.append((r, rc))
    return rec


def rebuild(p, pre, K, cap, rounds):
    S = set(p.starts); rec = {v: r for v, r in pre}
    pool = list(dict.fromkeys(list(p.starts) + [v for v, _ in pre]))
    open_t = [t for t in dict.fromkeys(p.targets) if t not in S and t not in rec]
    for rd in range(rounds):
        if not open_t: break
        t0 = time.time()
        opts, cst = enum(pool, p.limit, open_t, K if len(pool) <= 48 else min(K, 5), cap)
        chosen, indep, nT = select(opts)
        if not chosen: break
        new = {v: r for v, r in chosen.items() if v not in rec and v not in S}
        rec.update(new); open_t = [t for t in open_t if t not in rec]
        pool = list(dict.fromkeys(pool + list(new)))
        if VERBOSE: print(f"    round {rd}: reachable {nT}, new {len(new)}, open {len(open_t)}, pool {len(pool)}  {time.time() - t0:.0f}s", flush=True)
    need = set(); st = [t for t in p.targets if t in rec and t not in S]
    while st:
        v = st.pop()
        if v in S or v in need: continue
        need.add(v); st += [rec[v][1], rec[v][2]]
    used_pre = sum(1 for v, _ in pre if v in need)
    return len(need), len(open_t), used_pre


def main():
    k = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 6; cap = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
    rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 6
    p = P[k]; prog = B[k]; W, pre = prefix_of(p, prog); t0 = time.time()
    bits = sorted(v.bit_length() for v, _ in pre)
    print(f"{k}: L={len(prog)} dictionary W={W} values, bits median {bits[len(bits) // 2]} max {bits[-1]}", flush=True)
    size, un, up = rebuild(p, pre, K, cap, rounds)
    print(f"  control (original dictionary): DAG {size}  unreached {un}  dictionary values used {up}/{W}  {time.time() - t0:.0f}s", flush=True)
    for s in range(n):
        rp = random_prefix(p, pre, random.Random(s))
        size, un, up = rebuild(p, rp, K, cap, rounds)
        print(f"  swap {s}: DAG {size}  unreached {un}  dictionary values used {up}/{W}  {time.time() - t0:.0f}s", flush=True)


if __name__ == '__main__':
    main()

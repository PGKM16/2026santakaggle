"""Collects the 'gene pool': every distinct referee-valid public program (distinct = different value set) of every puzzle,
from ALL VERSIONS of the public Kaggle datasets, plus every data/best.csv in our git history. Written to runs/pool.jsonl
({k, n, src, p}); versions already read are listed in runs/pool_seen.txt, so it can be re-run to pick up new ones.
usage: python -m tools.gene_pool [--slack 12]   (programs more than `slack` above our bank are ignored)"""
import argparse, csv, io, json, subprocess, time, urllib.error, urllib.request, zipfile
from pathlib import Path
from santa.core import load_puzzles, needed_recipes, read_submission, recipes_of, replay
q = argparse.ArgumentParser(); q.add_argument('--slack', type=int, default=12); a = q.parse_args()
DS = '''goodpjw2008/santa-2026-dag-lns-programs asteriospanoras/santa-2026-elf-programs-and-experiments fleongg/santa-2026-slow-cooling-engine-and-programs
sefacicek46/santa-2026-hyperwalk-programs-127988 raunakdey07/santa-2026-solver vibekaggler/santa-2026-v216-frontier-126756 hillsidecollective/hillside-santa-2026-frontier
aristophanivan/santa-2026-slowcool-124153 b05204047elias/santa-2026-basin-lineage-programs b05204047elias/santa-2026-division-physics-programs ozertuu/santa-2026-sota-portfolio-programs
alexchilton/santa-2026-rudolph-programs suyongan/santa-2026-elf-calculator-125303-programs mufasasimon/santa-2026-annealed-programs ishankarnick/santa-2026-frontier-programs'''.split()
P = load_puzzles('data/puzzles.csv'); B = {k: len(v) for k, v in read_submission('data/best.csv').items()}
OUT, SEEN = Path('runs/pool.jsonl'), Path('runs/pool_seen.txt'); have = {}; raw = set()
if OUT.exists():
    for l in OUT.open(): r = json.loads(l); have.setdefault(r['k'], set()).add(r['h'])
seen = set(SEEN.read_text().split()) if SEEN.exists() else set(); fo = OUT.open('a')
def feed(text, src):
    rd = csv.reader(io.StringIO(text)); head = next(rd, [])
    if 'id' not in head or 'program' not in head: return
    i, j = head.index('id'), head.index('program'); new = 0
    for row in rd:
        if len(row) <= max(i, j) or row[i] not in P: continue
        k, s = row[i], row[j]; h0 = hash((k, s))
        if h0 in raw: continue
        raw.add(h0)
        try: g = json.loads(s); n = replay(P[k], g)
        except Exception: continue
        if n > B[k] + a.slack: continue
        need = needed_recipes(P[k], recipes_of(P[k], g)); h = str(sum(v * 0x9E3779B97F4A7C15 % (2**61 - 1) for v in need) % 2**61)
        if h in have.setdefault(k, set()): continue
        have[k].add(h); new += 1; fo.write(json.dumps(dict(k=k, n=len(need), h=h, src=src, p=g), separators=(',', ':')) + '\n')
    fo.flush(); print(src, 'new', new, flush=True)
csv.field_size_limit(1 << 30)
for c in subprocess.run(['git', 'log', '--all', '--format=%h', '--', 'data/best.csv'], capture_output=True, text=True).stdout.split():
    if 'git:' + c not in seen:
        feed(subprocess.run(['git', 'show', c + ':data/best.csv'], capture_output=True, text=True).stdout, 'git:' + c); open(SEEN, 'a').write('git:' + c + '\n')
for d in DS:
    v = 0; stop = False
    while not stop:
        v += 1; tag = f'{d}@{v}'
        if tag in seen: continue
        for tr in range(5):
            try:
                z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f'https://www.kaggle.com/api/v1/datasets/download/{d}?datasetVersionNumber={v}', timeout=120).read()))
                for n in z.namelist():
                    if n.endswith('.csv') and z.getinfo(n).file_size > 1e4 and 'sample' not in n: feed(z.read(n).decode('utf-8-sig', 'replace'), f'{tag}:{n}')
                open(SEEN, 'a').write(tag + '\n'); break
            except urllib.error.HTTPError as e:
                if e.code == 429: print('429, waiting'); time.sleep(60); continue
                print(tag, e.code, '-> end'); stop = True; break
            except Exception as e: print(tag, 'failed', e); time.sleep(5)
        else: stop = True
print('pool', sum(map(len, have.values())), 'programs')

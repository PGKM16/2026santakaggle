"""Downloads finished notebooks one after another, waiting exactly as long as Kaggle's Retry-After asks.  python3 tools/kaggle_wait.py NAME [NAME ...]"""
import subprocess, sys, time, urllib.error, urllib.request
for name in sys.argv[1:]:
    for n in range(12):
        q = urllib.request.Request(f"https://www.kaggle.com/api/v1/kernels/output?userName=moritzpaal&kernelSlug=santa26-{name}", headers={"Authorization": "Bearer KGAT_dummy"})
        try: body = urllib.request.urlopen(q, timeout=120).read(); break
        except urllib.error.HTTPError as e:
            w = e.headers.get("Retry-After") or "60"; print(time.strftime("%H:%M:%S"), name, e.code, "wait", w, flush=True)
            if e.code != 429: sys.exit(1)
            time.sleep(min(900, int(w) if w.isdigit() else 60) + .5)
    else: sys.exit("gave up on " + name)
    open(f"runs/kaggle/{name}/output.json", "wb").write(body); print(time.strftime("%H:%M:%S"), name, "saved", len(body), flush=True)
    print(subprocess.run([sys.executable, "tools/kaggle_run.py", "fetch", name], capture_output=True, text=True).stdout[-1500:], flush=True)

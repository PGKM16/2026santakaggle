# several engine runs on one puzzle; keep sets
import sys,subprocess,json,os,tempfile
sys.path[:0]=['.','experiments']
from exam import puzzle,parse
from santa.core import *
from concurrent.futures import ThreadPoolExecutor
def run(k,seed,secs,opts=()):
    p=puzzle(k)
    with tempfile.TemporaryDirectory() as d:
        f=d+'/p.txt'; open(f,'w').write(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str,p.starts))}\n{len(p.targets)} {" ".join(map(str,p.targets))}\n')
        o=subprocess.run([sys.executable,os.path.abspath('methods/ref_gcg.py'),f,str(seed),str(secs),'rest=1',*opts],cwd=d,capture_output=True,text=True).stdout
    pr=parse(o)
    return dict(k=k,seed=seed,secs=secs,opts=list(opts),n=len(pr[-1]) if pr else None,vals=sorted(set(values_of(p,pr[-1]))) if pr else None)
if __name__=='__main__':
    secs=float(sys.argv[1]); a,b=map(int,sys.argv[2].split('-')); K=sys.argv[3].split(','); out=sys.argv[4]; opts=sys.argv[5:]
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda j:run(j[0],j[1],secs,opts),[(k,s) for s in range(a,b+1) for k in K]):
            open(out,'a').write(json.dumps(r)+'\n')

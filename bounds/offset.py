"""optimum = threshold + delta. Fit delta(thr) on instances with a (nearly) verified optimum:
random instances where >= 2 engine seeds agree (runs/mid.log) and small scored puzzles where the from-scratch engine ties the public best."""
import re,ast,csv,numpy as np
pts=[]
for l in open('runs/mid.log'):
    for L,t,c in ast.literal_eval(re.search(r'agreeing\): (\[.*\]) ratio',l)[1]):
        if c>=2: pts.append((t,L-t,'random'))
b={}
for l in open('runs/small_opt.log'):
    m=re.match(r'(\S+) (\d+) (\S+) \[([^]]*)\]',l)
    if m and m[4][0]!='N' and min(int(x) for x in m[4].split(','))==int(m[2]): pts.append((float(m[3]),int(m[2])-float(m[3]),'scored'))
x=np.array([p[0] for p in pts]);y=np.array([p[1] for p in pts])
if __name__=='__main__':
    for p in pts: print('%.1f -> +%.1f %s'%p)
    A=np.c_[np.ones(len(x)),x];c,_,_,_=np.linalg.lstsq(A,y,rcond=None);s=(y-A@c).std(ddof=2);cov=s*s*np.linalg.inv(A.T@A)
    print('delta = %.2f + %.3f*thr  (se slope %.3f), resid sd %.2f, n=%d'%(c[0],c[1],cov[1,1]**.5,s,len(x)))
    for t in (140,170,205): print(t,'delta %.1f'%(c@[1,t]),'+- %.1f (1 se, extrapolated)'%(np.array([1,t])@cov@np.array([1,t]))**.5,'ratio %.3f'%(1+(c@[1,t])/t))

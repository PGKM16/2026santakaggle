// Collapsed annealing: the state holds only core values (and all targets); a value may cost 1 (one operation from others), 2 (with a private helper that is
// computed, not stored) or a penalty (open). Open values are allowed, so values can be proposed backwards from what is needed.
#include "common.h"
const int MX=256; const int HB=15,HN=1<<HB;
static ll V[MX]; static bool used[MX],tgt[MX],st_[MX]; static int act[MX],apos[MX],na; static vector<int> freeS;
static inline unsigned hs(ll v){ return (unsigned)(((ull)v*0x9e3779b97f4a7c15ull)>>(64-HB)); }
// value -> slot
static ll hk[1024]; static int hv[1024]; static inline unsigned h2(ll v){ return ((ull)v*0xbf58476d1ce4e5b9ull)>>54; }
static int slot(ll v){ unsigned i=h2(v); while(hk[i]){ if(hk[i]==v) return hv[i]; i=(i+1)&1023; } return -1; }
static void hins(ll v,int s){ unsigned i=h2(v); while(hk[i]) i=(i+1)&1023; hk[i]=v; hv[i]=s; }
static void hdel(ll v){ unsigned i=h2(v); while(hk[i]!=v) i=(i+1)&1023; unsigned j=i; while(true){ hk[i]=0; while(true){ j=(j+1)&1023; if(!hk[j]) return; unsigned k=h2(hk[j]); if(i<=j?(i<k&&k<=j):(i<k||k<=j)) continue; break; } hk[i]=hk[j]; hv[i]=hv[j]; i=j; } }
// pair results
struct Nd{ ll v; int nx,pv; }; static Nd P[MX*MX*2]; static int hd[HN]; static unsigned short cnt[1<<18]; static inline unsigned hc(ll v){ return ((ull)v*0x9e3779b97f4a7c15ull)>>46; }
static inline void pin(int id,ll v){ unsigned h=hs(v); P[id].v=v; P[id].pv=-1; P[id].nx=hd[h]; if(hd[h]>=0) P[hd[h]].pv=id; hd[h]=id; cnt[hc(v)]++; }
static inline void pout(int id){ if(P[id].v==0) return; auto&n=P[id]; if(n.pv>=0) P[n.pv].nx=n.nx; else hd[hs(n.v)]=n.nx; if(n.nx>=0) P[n.nx].pv=n.pv; cnt[hc(n.v)]--; n.v=0; }
// ids: pair (a<b slots): (a,b,0)=sum (b,a,0)=diff (a,b,1)=product (b,a,1)=quotient
#define ID(a,b,o) (((a)*MX+(b))*2+(o))
struct Tr{ int y,z; }; static Tr adj[MX][400]; static int nad[MX];
static void tadd(int a,int b,int c){ auto p=[](int x,int y,int z){ if(nad[x]<400) adj[x][nad[x]++]={y,z}; }; p(a,b,c); if(a!=b) p(b,a,c); p(c,a,b); }
static void trem(int x,int u){ int k=0; for(int i=0;i<nad[x];i++) if(adj[x][i].y!=u&&adj[x][i].z!=u) adj[x][k++]=adj[x][i]; nad[x]=k; }
static ll one=1;
static int addv(ll v){ int s=freeS.back(); freeS.pop_back(); V[s]=v; used[s]=1; nad[s]=0; for(int i=0;i<na;i++){ int x=act[i]; ll w=V[x]; int a=min(x,s),b=max(x,s); 
    ll S=v+w; if(S<=LIM){ pin(ID(a,b,0),S); int c=slot(S); if(c>=0) tadd(s,x,c); } ll D=v>w?v-w:w-v; pin(ID(b,a,0),D); if(v>w&&D>=w){ int c=slot(D); if(c>=0) tadd(x,c,s); }
    if(v<=LIM/w){ ll M=v*w; if(v!=1&&w!=1){ pin(ID(a,b,1),M); int c=slot(M); if(c>=0) tadd(s,x,c); } } ll q=v>w?v/w:w/v; if(w!=1&&v!=1&&q*min(v,w)==max(v,w)){ pin(ID(b,a,1),q); if(v>w&&q>=w){ int c=slot(q); if(c>=0) tadd(x,c,s); } } }
  // self
  if(2*v<=LIM){ pin(ID(s,s,0),2*v); int c=slot(2*v); if(c>=0) tadd(s,s,c); } if(v>1&&v<=LIM/v){ pin(ID(s,s,1),v*v); int c=slot(v*v); if(c>=0) tadd(s,s,c); }
  if(v%2==0){ int c=slot(v/2); if(c>=0&&0) tadd(c,c,s); }
  hins(v,s); act[na]=s; apos[s]=na++; return s; }
static void delv(int s){ hdel(V[s]); int i=apos[s]; act[i]=act[--na]; apos[act[i]]=i; for(int j=0;j<nad[s];j++){ int y=adj[s][j].y,z=adj[s][j].z; if(y!=s) trem(y,s); if(z!=s&&z!=y) trem(z,s); }
  for(int j=0;j<na;j++){ int x=act[j],a=min(x,s),b=max(x,s); pout(ID(a,b,0)); pout(ID(b,a,0)); pout(ID(a,b,1)); pout(ID(b,a,1)); } pout(ID(s,s,0)); pout(ID(s,s,1)); used[s]=0; freeS.push_back(s); }
struct Rc{ int c,a,b; ll h; bool ok; ll vc,va,vb; }; static Rc rc[MX],rcs[MX]; static bool av[MX]; static int cst[MX]; static float lam[MX]; static double LK; static ll nsearch,nprobe;
static float lamf(ll v){ double b=log2((double)v); return max(3.0,1+(b-6)/LK); }
static bool find2(int v){ nsearch++; ll x=V[v]; for(int i=0;i<na;i++){ int c=act[i]; if(c==v||!av[c]) continue; ll w=V[c]; ll h[5]; int k=0; if(x+w<=LIM) h[k++]=x+w; if(x>w) h[k++]=x-w; else h[k++]=w-x; if(w>1){ if(x<=LIM/w) h[k++]=x*w; if(x>w){ if(x%w==0) h[k++]=x/w; } else if(w%x==0) h[k++]=w/x; }
    for(int j=0;j<k;j++) if(cnt[hc(h[j])]) for(int n=hd[hs(h[j])];n>=0;n=P[n].nx) if(P[n].v==h[j]){ int a=(n>>1)/MX,b=(n>>1)%MX; if(a!=v&&b!=v&&av[a]&&av[b]){ rc[v]={c,a,b,h[j],true,V[c],V[a],V[b]}; return true; } } } return false; }
static double E; static int nopen; static vector<int> ordq;
static double evalS(){ // closure; returns energy
  static int q[MX]; int h=0,t=0; memset(av,0,MX); for(int i=0;i<na;i++) if(st_[act[i]]) av[act[i]]=1,cst[act[i]]=0,q[t++]=act[i]; double e=0; nopen=0;
  static int rest[MX]; int nr=-1; static bool failed[MX]; memset(failed,0,MX); int o=slot(1); if(o>=0&&!st_[o]){ av[o]=1; cst[o]=1; e+=1; q[t++]=o; }
  while(true){ while(h<t){ int x=q[h++]; for(int i=0;i<nad[x];i++){ int y=adj[x][i].y,z=adj[x][i].z; if(av[y]){ if(!av[z]){ av[z]=1; cst[z]=1; e+=1; q[t++]=z; } } else if(av[z]){ av[y]=1; cst[y]=1; e+=1; q[t++]=y; } } }
    if(t==na) break; if(nr<0){ nr=0; for(int i=0;i<na;i++) if(!av[act[i]]) rest[nr++]=act[i]; sort(rest,rest+nr,[&](int a,int b){ bool p=nad[a]>0,s=nad[b]>0; return p!=s?p<s:V[a]<V[b]; }); }
    int k=0; for(int i=0;i<nr;i++) if(!av[rest[i]]) rest[k++]=rest[i]; nr=k; int got=-1;
    for(int i=0;i<nr&&got<0;i++){ int x=rest[i]; auto&r=rc[x]; if(r.ok&&V[r.a]==r.va&&V[r.b]==r.vb&&V[r.c]==r.vc&&used[r.a]&&used[r.b]&&used[r.c]&&av[r.a]&&av[r.b]&&av[r.c]) got=x; }
    for(int i=0;i<nr&&got<0;i++){ int x=rest[i]; if(!failed[x]){ if(find2(x)) got=x; else failed[x]=1; } }
    if(got>=0){ av[got]=1; cst[got]=2; e+=2; q[t++]=got; continue; }
    int x=rest[0]; for(int i=1;i<nr;i++) if(lam[rest[i]]<lam[x]) x=rest[i]; av[x]=1; cst[x]=3; e+=lam[x]; nopen++; q[t++]=x; memset(failed,0,MX); }
  return e; }
static vector<ll> full(){ vector<ll> s; for(int i=0;i<na;i++){ int x=act[i]; if(!st_[x]) s.push_back(V[x]); if(cst[x]==2) s.push_back(rc[x].h); } sort(s.begin(),s.end()); s.erase(unique(s.begin(),s.end()),s.end()); return s; }
int main(int c,char**v){ init(c,v); Rng r(SEED); memset(hd,-1,sizeof hd); for(int i=MX-1;i>=0;i--) freeS.push_back(i); LK=opt("lk",7); int capn=opt("cap",200);
  for(ll x:ST){ int s=addv(x); st_[s]=1; } for(ll x:TG){ int s=addv(x); tgt[s]=1; lam[s]=lamf(x); } E=evalS(); double hi=opt("hi",1.0),lo=opt("lo",0.12); double pf=opt("pf",0.3),pb=opt("pb",0.2),pc=opt("pc",0.1); int cyc=opt("cyc",1); double tl=TL-opt("tail",4)-0.5; double bestE=1e9; vector<ll> best; ll it=0,acc=0; double T=hi; double cb=1e9; double next=0; map<int,vector<ll>> pool;
  while(true){ if(!(it&255)){ double t=now(); if(t>tl) break; double f=t/tl*cyc; f-=floor(f); T=hi*pow(lo/hi,f); if(t>=next){ next+=tl/6; int c2=0,c1=0; for(int i=0;i<na;i++) c2+=cst[act[i]]==2; fprintf(stderr,"%.0fs T %.3f E %.1f n %d two %d open %d best %.0f it %.2fM acc %.3f srch %.1fM\n",t,T,E,na,c2,nopen,bestE,it/1e6,acc/(double)max(1ll,it),nsearch/1e6); } }
    it++; double p=r.u(); ll u=0; int rem=-1; auto un=[&](){ return act[r(na)]; };
    auto inv=[&](ll x,ll w)->ll{ switch(r(5)){ case 0: return x+w; case 1: return x>w?x-w:w-x; case 2: return w<=LIM/x?x*w:0; default: { ll a=max(x,w),b=min(x,w); return a%b?0:a/b; } } };
    if(p<pf+pb+pc){ if(p<pf){ ll a=V[un()],b=V[un()]; switch(r(4)){ case 0: u=a+b; break; case 1: u=a>b?a-b:b-a; break; default: u=a<=LIM/b?a*b:0; } } else if(p<pf+pb){ int s=un(); if(cst[s]<2) s=un(); if(st_[s]) continue; ll b=V[un()]; u=r(4)?inv(V[s],b):(b>1&&V[s]>b?V[s]/b:0); } else { int s=un(); if(cst[s]<2) s=un(); if(st_[s]) continue; ll b=V[un()],d=V[un()]; // u = (x -+ d)/b or neighbour of quotient
          ll x=V[s]; if(b<2) continue; ll y=r(2)?x+d:x-d; if(y<=0) continue; if(y%b==0) u=y/b; else { if(x<=b) continue; u=x/b+r(2); } }
      if(u<=0||u>LIM||slot(u)>=0||na>=capn) continue; if(r(100)<opt("sw",30)){ rem=un(); if(st_[rem]||tgt[rem]) rem=-1; } }
    else { rem=un(); if(cst[rem]==2&&!tgt[rem]&&r(4)==0){ // promote helper
        } if(st_[rem]) continue; if(cst[rem]==2&&r(3)==0){ u=rc[rem].h; if(slot(u)>=0||na>=capn) continue; rem=-1; } else if(tgt[rem]) continue; }
    memcpy(rcs,rc,sizeof rc); ll rv=0; float rl; if(rem>=0){ rv=V[rem]; delv(rem); } int s=-1; if(u){ s=addv(u); rc[s].ok=false; tgt[s]=st_[s]=0; lam[s]=lamf(u); } int on=nopen; static int cs[MX]; memcpy(cs,cst,sizeof cst); double e=evalS();
    if(e<=E||r.u()<exp((E-e)/T)){ acc++; E=e; if(!nopen&&E<cb-1e-9){ if(E<bestE-1e-9){ bestE=E; best=full(); pool.clear(); pool[(int)best.size()]=best; if(T<0.35) emit(best,r,0.3); } } }
    else { if(s>=0) delv(s); memcpy(rc,rcs,sizeof rc); if(rem>=0){ int z=addv(rv); if(z!=rem){ rc[z]=rc[rem]; } tgt[z]=st_[z]=0; lam[z]=lamf(rv); if(z!=rem){ cs[z]=cs[rem]; for(int i=0;i<na;i++){ auto&q=rc[act[i]]; if(q.a==rem) q.a=z; if(q.b==rem) q.b=z; if(q.c==rem) q.c=z; } } } nopen=on; memcpy(cst,cs,sizeof cst); } }
  fprintf(stderr,"best E %.1f set %zu\n",bestE,best.size()); if(best.size()) emit(best,r,TL-now()-0.5); }

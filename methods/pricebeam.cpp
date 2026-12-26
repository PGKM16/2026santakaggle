// Iterated pricing around the backward beam: values of the current program are cheaper, a random part of them loses the discount, everything is rebuilt.
// Backward beam: state = set of values still needed. The largest one is always resolved: v = a+b, a*b, k*x+-r with parts taken from the needed set or new.
// States with the same number of instructions compete; rank = estimated remaining cost, where every needed value is priced by its best relation to the others.
#include "common.h"
static double A,C0,SM; static inline double lg(ll v){ return log2((double)v); } static inline double G(ll v){ return C0+A*lg(v); } static vector<ll> SS;
static inline bool isst(ll v){ for(ll x:SS) if(x==v) return true; return false; }
struct S{ vector<ll> R; double h; int par; ll v; array<ll,4> nw; int nn; };           // R sorted ascending, nw = values made in this step (for the trace)
struct Cd{ float f; int par; ll v; ll n[3]; int k; ll mid; ull hash; };
static unordered_set<ll> DS; static ull DB[64]; static double DISC=99; static ull BL[64]; static double SMALL; static inline unsigned hb(ll v){ return ((ull)v*0x9e3779b97f4a7c15ull)>>52; }
static void setBL(const vector<ll>&R){ memset(BL,0,sizeof BL); for(ll x:R){ unsigned h=hb(x); BL[h>>6]|=1ull<<(h&63);} for(ll x:SS){ unsigned h=hb(x); BL[h>>6]|=1ull<<(h&63);} }
static double ev(ll n,const vector<ll>&R,int upto){ if(isst(n)) return 0; auto P=[&](ll y)->double{ unsigned h=hb(y); if(BL[h>>6]>>(h&63)&1){ if(isst(y)||(y<n&&binary_search(R.begin(),R.begin()+upto,y))) return 0; } if(DISC<9&&(DB[h>>6]>>(h&63)&1)&&DS.count(y)) return min(G(y),DISC); return G(y); };
  double b=P(n); if(DISC<9&&DS.count(n)) b=min(b,DISC); auto one=[&](ll x){ if(x>=n||x<2) return; ll k=n/x; ll r=n-k*x; double c= k==1? 1+(r?P(r):0) : (r? 2+P(k)+P(r):1+P(k)); if(c<b) b=c; if(k>1&&r*2>x){ c=2+P(k+1)+P(x-r); if(c<b) b=c; } else if(k>1&&r) { c=1+P(n-x); if(c<b) b=c; } }; for(int i=0;i<upto;i++) one(R[i]); for(ll x:SS) one(x); return b; }
static ull H(ll v){ ull y=v*0x9e3779b97f4a7c15ull; y=(y^(y>>30))*0xbf58476d1ce4e5b9ull; return y^(y>>29); }
int main(int c,char**v){ init(c,v); Rng r(SEED); A=opt("a",0.2); C0=opt("c0",0); double noise=opt("noise",0.15); int W=opt("w",10); int RR=opt("rr",3); SS=ST; double tl=TL-2; int bestN=1e9; vector<ll> cur; int curN=1e9; long iter=0; double T0_=opt("T",1.0),drop=opt("drop",0.3),dd=opt("disc",1); auto setD=[&](){ DS.clear(); memset(DB,0,sizeof DB); double q=drop*2*r.u(); ll lo=0,hi=0; bool band=r.u()<opt("band",0.5); if(band&&cur.size()){ int i=r(cur.size()); lo=cur[i]; hi=cur[min<int>(cur.size()-1,i+cur.size()*q)]; } for(ll x:cur) if(band?(x<lo||x>hi):r.u()>q){ DS.insert(x); unsigned h=((ull)x*0x9e3779b97f4a7c15ull)>>52; DB[h>>6]|=1ull<<(h&63);} DISC=dd; };
 while(now()<tl){ double tb=now(); vector<vector<S>> L(420); vector<vector<Cd>> B(420); { S s; s.R=TG; sort(s.R.begin(),s.R.end()); setBL(s.R); s.h=0; for(int i=0;i<(int)s.R.size();i++) s.h+=ev(s.R[i],s.R,i); s.par=-1; s.nn=0; L[0].push_back(s); }
  int fin=-1; vector<vector<pair<int,int>>> from(420); bool stop=false; vector<vector<array<int,2>>> pr(420);
  for(int g=0;g<400&&fin<0&&!stop;g++){ auto&Q=B[g]; if(g){ // choose
        sort(Q.begin(),Q.end(),[](const Cd&a,const Cd&b){ return a.f<b.f; }); unordered_set<ull> seen; for(auto&q:Q){ if((int)L[g].size()>=W*RR) break; if(!seen.insert(q.hash).second) continue; int pg=q.par>>20,pi=q.par&((1<<20)-1); S s; s.R=L[pg][pi].R; s.R.pop_back(); for(int i=0;i<q.k;i++){ auto it=lower_bound(s.R.begin(),s.R.end(),q.n[i]); if(it==s.R.end()||*it!=q.n[i]) s.R.insert(it,q.n[i]); }
          s.h=0; setBL(s.R); for(int i=0;i<(int)s.R.size();i++) s.h+=ev(s.R[i],s.R,i); s.par=q.par; s.v=q.v; s.nn=0; s.nw[s.nn++]=q.v; if(q.mid) s.nw[s.nn++]=q.mid; if(s.R.empty()){ fin=g; } L[g].push_back(move(s)); if(fin>=0) break; } vector<Cd>().swap(Q); if(fin<0&&RR>1&&(int)L[g].size()>W){ nth_element(L[g].begin(),L[g].begin()+W,L[g].end(),[](const S&a,const S&b){ return a.h<b.h; }); L[g].resize(W); } if(fin>=0) break; }
    if(now()>TL-1.0) stop=true;
    for(int si=0;si<(int)L[g].size();si++){ const S&s=L[g][si]; const auto&R=s.R; setBL(R); ll x=R.back(); int n=R.size()-1; double base=s.h-ev(x,R,n); static vector<Cd> loc; loc.clear(); ull hbase=0; for(int i=0;i<n;i++) hbase+=H(R[i]);
       auto in=[&](ll y){ return isst(y)||binary_search(R.begin(),R.begin()+n,y); };
       auto add=[&](int cost,ll a,ll b,ll d,ll mid){ Cd q; q.par=(g<<20)|si; q.v=x; q.k=0; q.mid=mid; double f=0; for(ll y:{a,b,d}) if(y>0&&!in(y)){ bool dup=false; for(int i=0;i<q.k;i++) dup|=q.n[i]==y; if(dup) continue; q.n[q.k++]=y; f+=(DISC<9&&(DB[hb(y)>>6]>>(hb(y)&63)&1)&&DS.count(y))?min(G(y),DISC):G(y); } q.f=f+cost; loc.push_back(q); };
       if(x==1) add(1,0,0,0,0); for(ll a:SS) for(ll b:SS) if(a-b==x) add(1,0,0,0,0); vector<ll> K(R.begin(),R.begin()+n); for(ll y:SS) if(y<x) K.push_back(y); int nr=K.size(); for(ll y=1;y<=16;y++) K.push_back(y);
       auto cost1=[&](ll y,bool isK){ return 0; };
       for(ll a:K){ if(a<x) add(1,a,x-a,0,0); if(a>1&&a<x&&x%a==0) add(1,a,x/a,0,0); }
       for(int i=0;i<(int)K.size();i++){ ll k=K[i]; if(k<2||k>=x) continue; { ll q=(x+k/2)/k; ll rr=x-q*k; if(q>1&&rr){ add(2,k,q,llabs(rr),q*k); } ll q2=rr>0?q+1:q-1; if(q2>1&&r(4)==0){ ll r2=llabs(x-q2*k); add(2,k,q2,r2,q2*k);} }
         ll m=x%k; for(int j=0;j<nr;j++){ ll e=K[j]; if(e%k==m&&x>e){ ll y=(x-e)/k; if(y>1) add(2,k,e,y,y*k); } if((x+e)%k==0&&x+e<=LIM){ ll y=(x+e)/k; if(y>1) add(2,k,e,y,y*k); } if(j<i&&x>k+e&&r(3)==0) add(2,k,e,x-k-e,k+e); } }
       int keep=min<int>(loc.size(),opt("br",60)); nth_element(loc.begin(),loc.begin()+max(0,keep-1),loc.end(),[](const Cd&a,const Cd&b){ return a.f<b.f; });
       for(int i=0;i<keep;i++){ Cd q=loc[i]; int cost=q.mid?2:1; if(q.mid&&binary_search(TG.begin(),TG.end(),q.mid)&&0) cost=1; double f=base+cost; q.hash=hbase; for(int j=0;j<q.k;j++){ f+=ev(q.n[j],R,n); q.hash+=H(q.n[j]); if(q.n[j]<=x/2) for(int z=max(0,n-0);z<n;z++); }
          q.f=f-cost+noise*r.u(); int g2=g+cost; auto&T=B[g2]; T.push_back(q); if((int)T.size()>W*12){ nth_element(T.begin(),T.begin()+W*6,T.end(),[](const Cd&a,const Cd&b){ return a.f<b.f; }); T.resize(W*6); } } }
  }
  if(fin>=0){ vector<ll> vals; int gi=fin,i=L[fin].size()-1; while(gi>0){ S&s=L[gi][i]; for(int j=0;j<s.nn;j++) vals.push_back(s.nw[j]); int p=s.par; gi=p>>20; i=p&((1<<20)-1); } sort(vals.begin(),vals.end()); vals.erase(unique(vals.begin(),vals.end()),vals.end()); int n=vals.size(); iter++; double T=T0_*(1-now()/tl)+0.05; if(n<=curN||r.u()<exp((curN-n)/T)){ curN=n; cur=vals; } if(n<bestN){ bestN=n; fprintf(stderr,"%.1fs it %ld ops %d\n",now(),iter,n); emit(vals,r,0.3); } }
  setD(); } fprintf(stderr,"iters %ld cur %d\n",iter,curN); }

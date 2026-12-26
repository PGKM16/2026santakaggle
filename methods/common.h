// Shared by all examined methods: puzzle input, clock, set -> 48-register program, output. A method prints programs; the last valid one counts.
#pragma once
#include <bits/stdc++.h>
#include <immintrin.h>
using namespace std; typedef long long ll; typedef unsigned long long ull;
struct Rng{ ull s[2]; Rng(ull z=1){ for(auto&x:s){ z+=0x9e3779b97f4a7c15ull; ull y=z; y=(y^(y>>30))*0xbf58476d1ce4e5b9ull; y=(y^(y>>27))*0x94d049bb133111ebull; x=y^(y>>31);} }
  ull next(){ ull a=s[0],b=s[1]; s[0]=b; a^=a<<23; s[1]=a^b^(a>>17)^(b>>26); return s[1]+b; }
  unsigned operator()(unsigned n){ return (unsigned)(((next()>>32)*n)>>32); } double u(){ return (next()>>11)*0x1.0p-53; } };
static ll LIM; static int REGS; static vector<ll> ST,TG; static double TL; static ull SEED; static chrono::steady_clock::time_point T0;
static double now(){ return chrono::duration<double>(chrono::steady_clock::now()-T0).count(); }
// file: limit registers / k starts... / n targets...   argv: file seed seconds [key=value ...]
static map<string,double> OPT; static double opt(const char*k,double d){ auto i=OPT.find(k); return i==OPT.end()?d:i->second; }
static void init(int c,char**v){ T0=chrono::steady_clock::now(); ifstream f(v[1]); int k; f>>LIM>>REGS>>k; ST.resize(k); for(auto&x:ST)f>>x; f>>k; TG.resize(k); for(auto&x:TG)f>>x; SEED=atoll(v[2]); TL=atof(v[3]);
  for(int i=4;i<c;i++){ string s=v[i]; auto p=s.find('='); if(p!=string::npos) OPT[s.substr(0,p)]=atof(s.c_str()+p+1); }
  set<ll> S(ST.begin(),ST.end()); vector<ll> t; for(ll x:TG) if(!S.count(x)) t.push_back(x); sort(t.begin(),t.end()); t.erase(unique(t.begin(),t.end()),t.end()); TG=t; }
struct Prog{ vector<array<int,4>> ins; int peak=999; bool ok=false; };
// Order and recipes for a closed set of values (starts are added here). Local search on the order; values that nobody needs are dropped.
static Prog schedule(vector<ll> S,Rng&r,double secs){
  Prog best; set<ll> z(S.begin(),S.end()); for(ll x:ST) z.erase(x); for(ll x:TG) z.insert(x); vector<ll> V(ST.begin(),ST.end()); int k=V.size(); V.insert(V.end(),z.begin(),z.end()); int n=V.size();
  unordered_map<ll,int> id; for(int i=n-1;i>=0;i--) id[V[i]]=i; struct Rc{int op,a,b;}; vector<vector<Rc>> R(n); vector<char> isT(n,0); for(ll t:TG) isT[id[t]]=1;
  for(int a=0;a<n;a++) for(int b=0;b<n;b++){ auto put=[&](int op,ll v){ auto i=id.find(v); if(i!=id.end()&&i->second>=k&&i->second!=a&&i->second!=b) R[i->second].push_back({op,a,b}); };
    if(a<=b){ put(0,V[a]+V[b]); if(V[a]<=LIM/V[b]) put(2,V[a]*V[b]); } if(V[a]>V[b]) put(1,V[a]-V[b]); if(V[a]%V[b]==0) put(3,V[a]/V[b]); }
  vector<int> ord; vector<char> av(n,0); for(int i=0;i<k;i++) av[i]=1; vector<int> left; for(int i=k;i<n;i++) left.push_back(i);
  while(left.size()){ vector<int> c; for(int x:left) for(auto&q:R[x]) if(av[q.a]&&av[q.b]){ c.push_back(x); break; } if(c.empty()) return best; int x=c[r(c.size())]; av[x]=1; ord.push_back(x); left.erase(find(left.begin(),left.end(),x)); }
  int m=ord.size(); vector<int> pos(n,-1),pick(n,-1); vector<char> live(n); long len=0; int peak=0;
  auto eval=[&](vector<int>&o,bool rec)->double{ for(int i=0;i<k;i++) pos[i]=-1; for(int i=0;i<m;i++) pos[o[i]]=i; fill(live.begin(),live.end(),0); int L=0; double e=0; len=0; peak=0;
    for(int i=m-1;i>=0;i--){ int x=o[i]; if(!live[x]&&!isT[x]){ if(rec) pick[x]=-1; continue; } len++; if(live[x]){ live[x]=0; L--; } int occ=L+1,b=9,bi=-1; auto&q=R[x]; for(int j=0;j<(int)q.size();j++) if(pos[q[j].a]<i&&pos[q[j].b]<i){ int c=(!live[q[j].a])+(q[j].a!=q[j].b&&!live[q[j].b]); if(c<b){ b=c; bi=j; if(!c) break; } }
      if(bi<0) return 1e18; if(rec) pick[x]=bi; auto&w=q[bi]; if(!live[w.a]) live[w.a]=1,L++; if(!live[w.b]) live[w.b]=1,L++; peak=max(peak,occ); peak=max(peak,L); int ex=max(0,max(occ,L)-(REGS-0)); e+=ex*20.0+L*0.01; }
    return e+len*30.0; };
  double cur=eval(ord,false),bc=1e18; vector<int> bo=ord; auto keep=[&]{ bc=cur; bo=ord; }; keep(); double t0=now(); long it=0; double T=3;
  while(true){ if(!(++it&63)){ double f=(now()-t0)/secs; if(f>1) break; T=3*pow(0.01,f); if(peak<=REGS&&f>0.3) break; } int i=r(m),j=r(3)?max(0,min(m-1,i+(int)r(25)-12)):r(m); if(i==j) continue; int x=ord[i]; ord.erase(ord.begin()+i); ord.insert(ord.begin()+j,x); double e=eval(ord,false);
    if(e<=cur||r.u()<exp((cur-e)/T)){ cur=e; if(cur<bc-1e-9) keep(); } else { ord.erase(ord.begin()+j); ord.insert(ord.begin()+i,x); } }
  ord=bo; eval(ord,true); best.peak=peak; if(peak>REGS) return best;
  // registers
  vector<int> last(n,-1); for(int i=0;i<m;i++){ int x=ord[i]; if(pick[x]<0) continue; auto&w=R[x][pick[x]]; last[w.a]=i; last[w.b]=i; } vector<int> reg(n,-1); set<int> fr; for(int i=0;i<REGS;i++) fr.insert(i); for(int i=0;i<k;i++){ reg[i]=i; fr.erase(i); } for(int i=0;i<k;i++) if(last[i]<0) fr.insert(i);
  for(int i=0;i<m;i++){ int x=ord[i]; if(pick[x]<0) continue; auto&w=R[x][pick[x]]; int ra=reg[w.a],rb=reg[w.b]; if(last[w.a]==i) fr.insert(ra); if(last[w.b]==i) fr.insert(rb); if(fr.empty()) return best; int d=*fr.begin(); fr.erase(fr.begin()); reg[x]=d; best.ins.push_back({w.op,ra,rb,d}); if(last[x]<0) fr.insert(d); }
  best.ok=true; return best; }
static int OUTBEST=1<<30;
static bool emit(const vector<ll>&S,Rng&r,double secs){ Prog p=schedule(S,r,secs); if(!p.ok){ fprintf(stderr,"no fit, peak %d\n",p.peak); return false; } int n=p.ins.size(); if(n>=OUTBEST) return true; OUTBEST=n; string o="P "+to_string(n)+"\n"; for(auto&q:p.ins){ o+="+-*/"[q[0]]; for(int i=1;i<4;i++) o+=" "+to_string(q[i]); o+="\n"; } o+="E\n"; fputs(o.c_str(),stdout); fflush(stdout); fprintf(stderr,"%.1fs program %d\n",now(),n); return true; }

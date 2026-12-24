// triad: local search on value sets for "The Elf Calculator". See docs/FRESH_DESIGN.md.
// State: set S of numbers. Triads a+b=c, a*b=c inside S give implicit derivations.
#include <immintrin.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;
typedef uint64_t u64; typedef uint32_t u32; typedef uint16_t u16; typedef uint8_t u8;
static const int CAP = 512;
static const u64 MUL = 0x9E3779B97F4A7C15ull;
struct Rng { u64 s; u64 next(){ s^=s<<13; s^=s>>7; s^=s<<17; return s*0x2545F4914F6CDD1Dull; }
  u32 below(u32 n){ return (u32)(((next()>>32)*(u64)n)>>32); } double u(){ return (next()>>11)*0x1p-53; } } rng;
struct Clk { u64 t=0,n=0; }; enum { C_SWAP,C_ADD,C_CONE,C_CLUST,C_HUB,C_PEEL2,C_TWO,C_CH3,C_CH4,C_EXP,C_PROD,C_NEAR,C_EJ,C_COV,C_EU,C_N }; static Clk clk[C_N]; static const char*cname[]={"swap","add","cone","cluster","hub","peel2","two","chain3","chain4","exploit","prod","near","eject","cover","euclid"};
struct Tick { int i; u64 a; Tick(int k):i(k),a(__rdtsc()){ clk[k].n++; } ~Tick(){ clk[i].t+=__rdtsc()-a; } };
static double now(){ return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
static map<string,double> prm;
static double P(const char*k,double d){ auto i=prm.find(k); return i==prm.end()?d:i->second; }

static u64 LIM;
struct Entry { u16 x,y; };
struct Adj { vector<Entry> e; };

// ---------- one-step result table: 32-bit tags, 16 per cache line, counted
#ifndef MFB
#define MFB 16
#endif
#ifndef BBITS
#define BBITS 19
#endif
alignas(64) static u8 mf[(1<<MFB)+8]; // how many values with count>=2 hash here (small, lives in L1/L2)
// presence bitmap over all table values (128 KB) with a byte counter behind each bit
static const int BB=BBITS; alignas(64) static u64 bm[1<<(BB-6)]; static u8 bc[1<<BB];
static inline void bset(u64 h){ u32 i=h>>(64-BB); if(bc[i]==0) bm[i>>6]|=1ull<<(i&63); if(bc[i]<255) bc[i]++; }
static inline bool btest(u64 v){ u32 i=(v*MUL)>>(64-BB); return bm[i>>6]>>(i&63)&1; }
static inline void bclr(u64 h){ u32 i=h>>(64-BB); if(bc[i]<255&&--bc[i]==0) bm[i>>6]&=~(1ull<<(i&63)); }
struct Table { // buckets of 8 entries in one cache line; entry = tag (low 32 bits) | info<<32, info = xor of pair ids <<14 | count
  int lb=0; u32 mask; long used=0; u64* a=nullptr; u16* ovf=nullptr;
  bool full()const{ return used>(9l<<(lb-1)); } bool sparse()const{ return lb>9&&used<(2l<<(lb-1)); }
  void clear(int l){ if(a){ free(a); free(ovf); } used=0; memset(mf,0,sizeof mf); memset(bm,0,sizeof bm); memset(bc,0,sizeof bc); init(l); }
  void init(int l){ lb=l; mask=(1u<<l)-1; a=(u64*)aligned_alloc(64,(size_t)64<<l); ovf=(u16*)aligned_alloc(64,max<size_t>(64,(size_t)2<<l)); memset(a,0,(size_t)64<<l); memset(ovf,0,(size_t)2<<l); }
  inline u32 bk(u64 h)const{ return h>>(64-lb); }
  static inline u32 tg(u64 h){ return (u32)(h>>8)|1u; }
  inline u64* find_(u32&b,__m512i t)const{ for(;;){ u32 m=_mm512_mask_cmpeq_epi32_mask(0x5555,_mm512_load_si512(a+8*(size_t)b),t); if(m) return a+8*(size_t)b+(__builtin_ctz(m)>>1); if(!ovf[b]) return nullptr; b=(b+1)&mask; } }
  inline u32 count(u64 v)const{ return get(v)&16383; }
  inline u32 get(u64 v)const{ u64 h=v*MUL; u32 b=bk(h); u64*p=find_(b,_mm512_set1_epi32(tg(h))); return p?*p>>32:0; }
  inline void inc(u64 v,u32 p){ u64 h=v*MUL; u32 b=bk(h),b0=b,g=tg(h); if(u64*q=find_(b,_mm512_set1_epi32(g))){ u32 c=*q>>32; c=(c^(p<<14))+1; *q=(u64)c<<32|g; if((c&16383)==2) mf[h>>(64-MFB)]++; return; }
    b=b0; for(;;){ u32 m=_mm512_testn_epi64_mask(_mm512_load_si512(a+8*(size_t)b),_mm512_set1_epi64(-1)); if(m){ a[8*(size_t)b+__builtin_ctz(m)]=(u64)((p<<14)|1)<<32|g; used++; bset(h); return; } ovf[b]++; b=(b+1)&mask; } }
  inline void dec(u64 v,u32 p){ u64 h=v*MUL; u32 b=bk(h),b0=b,g=tg(h); u64*q=find_(b,_mm512_set1_epi32(g)); if(!q){ fprintf(stderr,"table corrupt\n"); abort(); }
    u32 c=*q>>32; c=(c^(p<<14))-1; if((c&16383)==1) mf[h>>(64-MFB)]--; if((c&16383)==0){ *q=0; used--; bclr(h); for(u32 k=b0;k!=b;k=(k+1)&mask) ovf[k]--; } else *q=(u64)c<<32|g; }
} T1;

// ---------- the value set
alignas(64) static u64 val[CAP], inv_[CAP], tz_[CAP], qmax[CAP];
static u8 aff[CAP];            // 1 = not reachable (or empty slot)
static u8 kind[CAP];           // 0 empty 1 start 2 target 3 helper
static u16 wa[CAP], wb[CAP];   // witness
static Adj adj[CAP];
static int hi=0, nval=0, nstart=0;
static vector<int> ord_;       // reachable non-start slots in derivation order
static vector<int> helpers; static int hpos[CAP];
static const int SB=11; static u64 skey[1<<SB]; static short sslot[1<<SB];
alignas(64) static u8 filt[(1<<15)+8];
static inline int sfind(u64 v){ u32 i=(v*MUL)>>(64-SB); while(skey[i]){ if(skey[i]==v) return sslot[i]; i=(i+1)&((1<<SB)-1);} return -1; }
static void sput(u64 v,int s){ u32 i=(v*MUL)>>(64-SB); while(skey[i]) i=(i+1)&((1<<SB)-1); skey[i]=v; sslot[i]=s; filt[(v*MUL)>>49]++; }
static void sdel(u64 v){ const u32 M=(1<<SB)-1; u32 i=(v*MUL)>>(64-SB); while(skey[i]!=v) i=(i+1)&M; filt[(v*MUL)>>49]--;
  u32 j=i; for(;;){ j=(j+1)&M; if(!skey[j]) break; u32 k=(skey[j]*MUL)>>(64-SB); if(((j-k)&M)>=((j-i)&M)){ skey[i]=skey[j]; sslot[i]=sslot[j]; i=j; } } skey[i]=0; }
static inline u64 inv64(u64 o){ u64 x=o*3^2; for(int i=0;i<5;i++) x*=2-o*x; return x; }

static u64 nprobe=0,nadd=0,nhit=0,ncov=0,ncl=0,ncs=0; static double tK=0;
// All one-step partners/results of v with slots whose val!=0 (and reachable only, if ro). Returns count.
// If src given, stores the partner slot of each result.
template<bool SRC> static inline int gen(u64 v,bool ro,u64* out,u16* src){
  int n=0; const __m512i V=_mm512_set1_epi64(v), Lm=_mm512_set1_epi64(LIM), one=_mm512_set1_epi64(1), Z=_mm512_setzero_si512();
  int tv=__builtin_ctzll(v); u64 ov=v>>tv; const __m512i VI=_mm512_set1_epi64(inv64(ov)), VQ=_mm512_set1_epi64(~0ull/ov), TV=_mm512_set1_epi64(tv), PL=_mm512_set1_epi64(LIM/v);
  const bool v1=v==1; const __m128i step=_mm_set1_epi16(8); __m128i idx=_mm_setr_epi16(0,1,2,3,4,5,6,7);
  for(int i=0;i<hi;i+=8, idx=_mm_add_epi16(idx,step)){
    __m512i s=_mm512_load_si512(val+i); __mmask8 k=_mm512_test_epi64_mask(s,s);
    if(ro) k&=_mm_cmpeq_epi8_mask(_mm_loadl_epi64((__m128i*)(aff+i)),_mm_setzero_si128());
    #define EM(m,r) { __mmask8 mm=(m); if(mm){ _mm512_storeu_si512(out+n,_mm512_maskz_compress_epi64(mm,r)); if(SRC) _mm_storeu_si128((__m128i*)(src+n),_mm_maskz_compress_epi16(mm,idx)); n+=__builtin_popcount(mm); } }
    __m512i a=_mm512_add_epi64(s,V); EM(_mm512_mask_cmple_epu64_mask(k,a,Lm),a);
    __mmask8 lt=_mm512_mask_cmplt_epu64_mask(k,s,V), gt=_mm512_mask_cmpgt_epu64_mask(k,s,V);
    __m512i d=_mm512_abs_epi64(_mm512_sub_epi64(s,V)); EM(lt|gt,d);
    if(!v1){
      __mmask8 n1=_mm512_mask_cmpneq_epu64_mask(k,s,one);
      __mmask8 mp=_mm512_mask_cmple_epu64_mask(n1,s,PL); if(mp){ __m512i p=_mm512_mullo_epi64(s,V); EM(mp,p); }
      __m512i ts=_mm512_load_si512(tz_+i);
      __mmask8 m1=_mm512_mask_cmple_epu64_mask(lt&n1,ts,TV);
      if(m1){ __m512i q=_mm512_mullo_epi64(_mm512_srlv_epi64(V,ts),_mm512_load_si512(inv_+i)); EM(_mm512_mask_cmple_epu64_mask(m1,q,_mm512_load_si512(qmax+i)),q); }
      __mmask8 m2=_mm512_mask_cmpge_epu64_mask(gt,ts,TV);
      if(m2){ __m512i q=_mm512_mullo_epi64(_mm512_srlv_epi64(s,TV),VI); EM(_mm512_mask_cmple_epu64_mask(m2,q,VQ),q); }
    }
    (void)Z;
  }
  return n; }
static inline u32 pid(u32 a,u32 b){ return a<b?a<<9|b:b<<9|a; }
static u64 gbuf[CAP*5+16]; static u16 gsrc[CAP*5+16];
static void tab_add(u64 v,int sl,bool plus){ // pairs of v with all current members (v itself not in val), plus v with v
  int n=gen<true>(v,false,gbuf,gsrc); if(2*v<=LIM){ gsrc[n]=sl; gbuf[n++]=2*v; } if(v>1&&v<=LIM/v){ gsrc[n]=sl; gbuf[n++]=v*v; }
  nadd++; for(int i=0;i<n;i++){ u32 b=T1.bk(gbuf[i]*MUL); _mm_prefetch((char*)&bc[(gbuf[i]*MUL)>>(64-BB)],_MM_HINT_T0); _mm_prefetch((char*)(T1.a+8*(size_t)b),_MM_HINT_T0); } if(plus) for(int i=0;i<n;i++) T1.inc(gbuf[i],pid(sl,gsrc[i])); else for(int i=0;i<n;i++) T1.dec(gbuf[i],pid(sl,gsrc[i])); }

static void tab_resize(int l){ // rebuild from the members
  static u64 keep[CAP]; int h0=hi; memcpy(keep,val,sizeof keep); memset(val,0,sizeof val); T1.clear(l); T1.inc(1,0);
  for(int i=0;i<h0;i++) if(keep[i]){ if(T1.full()){ memcpy(val,keep,sizeof keep); tab_resize(l+1); return; } tab_add(keep[i],i,true); val[i]=keep[i]; } }
// triads of value h with members; each once. (x,y): h derivable from x,y  ; rel 0: h=x?y  1: y = h?x
struct Tri { u16 x,y; };
static int triads(u64 h,Tri* t){
  static u64 b[CAP*5+16]; static u16 sr[CAP*5+16]; int n=gen<true>(h,false,b,sr), m=0;
  const __m512i MU=_mm512_set1_epi64(MUL); int i=0;
  for(;i<n;i+=8){ __m512i x=_mm512_loadu_si512(b+i); __m512i hh=_mm512_srli_epi64(_mm512_mullo_epi64(x,MU),49);
    __m512i g=_mm512_i64gather_epi64(hh,filt,1); u32 k=_mm512_test_epi64_mask(g,_mm512_set1_epi64(255)); if(n-i<8) k&=(1u<<(n-i))-1;
    while(k){ int j=i+__builtin_ctz(k); k&=k-1; int y=sfind(b[j]); if(y<0) continue; int s=sr[j]; if(b[j]==h) continue;
      // unordered pair {s,y}: appears twice when s!=y; keep s<=y
      if(s<=y) t[m++]={(u16)s,(u16)y}; } }
  // h+h, h*h members: y needs h only
  return m; }
static int selftri(u64 h,int* y){ int m=0; if(2*h<=LIM){ int s=sfind(2*h); if(s>=0) y[m++]=s; } if(h>2&&h<=LIM/h){ int s=sfind(h*h); if(s>=0) y[m++]=s; } return m; }

// ---- size bands: attraction between members of similar magnitude (sum over pairs of a triangular kernel in log2)
static const int BPB=4; static float fld[64*BPB+64]; static double BW=3; // field in quarter bits
static inline int qb(u64 v){ int l=63-__builtin_clzll(v); int f=l>=2?(v>>(l-2))&3:(v<<(2-l))&3; return l*4+f+16; }
static void field(u64 v,float sg){ int c=qb(v),w=(int)(BW*BPB); for(int d=-w;d<=w;d++) if(c+d>=0) fld[c+d]+=sg*(1-fabsf((float)d)/(w+1)); }
static inline double F(u64 v){ return fld[qb(v)]; }
static int freeslot(){ for(int i=0;i<hi;i++) if(!val[i]) return i; if(hi>=CAP-8) return -1; return hi++; }
static int insert_(u64 v,int kd){ // physical insert, starts unreachable
  static Tri t[CAP*5]; int m=triads(v,t), ys[2], q=selftri(v,ys);
  if(T1.used+5l*nval>(11l<<(T1.lb-1))) tab_resize(T1.lb+1); int s=freeslot(); if(s<0){ fprintf(stderr,"capacity\n"); abort(); }
  tab_add(v,s,true); val[s]=v; int z=__builtin_ctzll(v); tz_[s]=z; u64 o=v>>z; inv_[s]=inv64(o); qmax[s]=~0ull/o; aff[s]=1; kind[s]=kd; nval++; sput(v,s); field(v,1);
  auto&a=adj[s].e; a.clear(); for(int i=0;i<m;i++){ u16 x=t[i].x,y=t[i].y; a.push_back({x,y}); adj[x].e.push_back({(u16)s,y}); if(y!=x) adj[y].e.push_back({(u16)s,x}); }
  for(int i=0;i<q;i++){ adj[ys[i]].e.push_back({(u16)s,(u16)s}); a.push_back({(u16)s,(u16)ys[i]}); }
  if(v==1) a.push_back({0,0});
  if(kd==3){ hpos[s]=helpers.size(); helpers.push_back(s); }
  return s; }
static void erase_(int s){ // physical removal; caller handles ord_/reachability
  for(auto&e:adj[s].e) for(int w:{(int)e.x,(int)e.y}) if(w!=s){ auto&b=adj[w].e; for(size_t i=0;i<b.size();) if(b[i].x==s||b[i].y==s){ b[i]=b.back(); b.pop_back(); } else i++; }
  adj[s].e.clear(); u64 v=val[s]; sdel(v); field(v,-1); val[s]=0; aff[s]=1; if(kind[s]==3){ int p=hpos[s]; helpers[p]=helpers.back(); hpos[helpers[p]]=p; helpers.pop_back(); } kind[s]=0; nval--; 
  tab_add(v,s,false); while(hi>0&&!val[hi-1]) hi--; }

// ---- reachability
static vector<int> U; // unreachable members
static bool rederive(){ // tries to reach members of U; appends to ord_. true if U empty
  bool ch=true; while(ch&&!U.empty()){ ch=false; for(size_t i=0;i<U.size();){ int s=U[i]; bool ok=false; auto&a=adj[s].e; for(auto&e:a) if(!aff[e.x]&&!aff[e.y]){ wa[s]=e.x; wb[s]=e.y; ok=true; break; }
      if(ok){ aff[s]=0; ord_.push_back(s); U[i]=U.back(); U.pop_back(); ch=true; } else i++; } } return U.empty(); }
static void detach(){ // slots with aff already set to 1 (removed) -> push all dependents to U, compact ord_
  size_t j=0; for(size_t i=0;i<ord_.size();i++){ int s=ord_[i]; if(aff[s]) continue; if(aff[wa[s]]|aff[wb[s]]){ aff[s]=1; U.push_back(s); } else ord_[j++]=s; } ord_.resize(j); }

struct Snap; static void undo_order(const Snap&z);
struct Snap { vector<int> ord; vector<u16> a,b; };
static void save(Snap&z){ z.ord=ord_; z.a.resize(ord_.size()); z.b.resize(ord_.size()); for(size_t i=0;i<ord_.size();i++){ z.a[i]=wa[ord_[i]]; z.b[i]=wb[ord_[i]]; } }

// does adding h (not in S) make everything in U reachable? simulated, no change of state
static bool cover(u64 h,int*left=nullptr){
  static Tri t[CAP*5]; int m=triads(h,t); bool hr=false; for(int i=0;i<m&&!hr;i++) hr=!aff[t[i].x]&&!aff[t[i].y];
  if(!hr&&h!=1){ return false; }
  int got[CAP+8],g=0; int ys[2],q=selftri(h,ys);
  for(int i=0;i<m;i++){ int x=t[i].x,y=t[i].y; if(!aff[x]&&aff[y]==1){ aff[y]=0; got[g++]=y; } else if(aff[x]==1&&!aff[y]){ aff[x]=0; got[g++]=x; } }
  for(int i=0;i<q;i++) if(aff[ys[i]]==1){ aff[ys[i]]=0; got[g++]=ys[i]; }
  if(g){ bool ch=true; while(ch&&g<(int)U.size()){ ch=false; for(int s:U) if(aff[s]){ bool ok=false; for(auto&e:adj[s].e) if(!aff[e.x]&&!aff[e.y]){ ok=true; break; }
        if(!ok) for(int i=0;i<m;i++) if((t[i].x==s&&!aff[t[i].y])||(t[i].y==s&&!aff[t[i].x])){ ok=true; break; }
        if(ok){ aff[s]=0; got[g++]=s; ch=true; } } } }
  bool all=g==(int)U.size(); if(left) *left=(int)U.size()-g; for(int i=0;i<g;i++) aff[got[i]]=1; return all; }
static bool covers_all(int d){ // if d were reachable, would all of U be?
  if(U.size()==1) return true; int got[CAP+8],g=0; got[g++]=d; aff[d]=0; bool ch=true; while(ch&&g<(int)U.size()){ ch=false; for(int s:U) if(aff[s]) for(auto&e:adj[s].e) if(!aff[e.x]&&!aff[e.y]){ aff[s]=0; got[g++]=s; ch=true; break; } }
  bool all=g==(int)U.size(); for(int i=0;i<g;i++) aff[got[i]]=1; return all; }

static int NG; // results at index<NG come from a member pair (d,s); d/2 and sqrt(d) follow
static u16 psrc[CAP*5+16]; // partner slots of the last partners() call
static int partners(u64 d,u64*out){ int n=gen<true>(d,true,out,psrc); NG=n; if(!(d&1)) out[n++]=d/2; u64 r=(u64)llround(sqrt((double)d)); if(r>1&&r*r==d) out[n++]=r; return n; }

static int multi(const u64*b,int n,u16*o){ // indices whose value may have count>=2
  int c=0; const __m512i MU=_mm512_set1_epi64(MUL),FF=_mm512_set1_epi64(255); __m128i idx=_mm_setr_epi16(0,1,2,3,4,5,6,7); const __m128i st=_mm_set1_epi16(8);
  for(int i=0;i<n;i+=8,idx=_mm_add_epi16(idx,st)){ __m512i g=_mm512_i64gather_epi64(_mm512_srli_epi64(_mm512_mullo_epi64(_mm512_loadu_si512(b+i),MU),64-MFB),mf,1);
    __mmask8 k=_mm512_test_epi64_mask(g,FF); if(n-i<8) k&=(1u<<(n-i))-1; if(k){ _mm_storeu_si128((__m128i*)(o+c),_mm_maskz_compress_epi16(k,idx)); c+=__builtin_popcount(k); } } return c; }
static int maybe(const u64*b,int n,u16*o){ // indices whose value may be in the table
  int c=0; const __m512i MU=_mm512_set1_epi64(MUL),one=_mm512_set1_epi64(1),m63=_mm512_set1_epi64(63); __m128i idx=_mm_setr_epi16(0,1,2,3,4,5,6,7); const __m128i st=_mm_set1_epi16(8);
  for(int i=0;i<n;i+=8,idx=_mm_add_epi16(idx,st)){ __m512i h=_mm512_srli_epi64(_mm512_mullo_epi64(_mm512_loadu_si512(b+i),MU),64-BB);
    __m512i g=_mm512_i64gather_epi64(_mm512_srli_epi64(h,6),bm,8); __mmask8 k=_mm512_test_epi64_mask(_mm512_srlv_epi64(g,_mm512_and_si512(h,m63)),one); if(n-i<8) k&=(1u<<(n-i))-1;
    if(k){ _mm_storeu_si128((__m128i*)(o+c),_mm_maskz_compress_epi16(k,idx)); c+=__builtin_popcount(k); } } return c; }
static double Kt[8]; static u64 Kn[8][5]; static u64 ban[16]; static int nban=0; static bool banned(u64 h){ for(int i=0;i<nban;i++) if(ban[i]==h) return true; return false; }
static int UM=40,NROOT=40,MAXHIT=24,MAXSEEN=1;
static u64 nins=0,ndist=0; static u8 vis[1<<20]; static double NOV=0; static inline u8&vz(u64 v){ return vis[(v*MUL)>>44]; }
// one new number that closes everything; random among found
static u64 close1(){
  static u64 b[CAP*5+16]; static u64 hit[CAP*5*4]; int nh=0; int tried=0;
  static vector<int> rs; rs.clear(); if(U.size()<=2) rs=U; else { for(int s:U) if(covers_all(s)) rs.push_back(s); if(rs.empty()) for(int s:U){ bool top=true; (void)top; rs.push_back(s); } }
  int off=rng.below(rs.size()); for(size_t q=0;q<rs.size()&&tried<NROOT;q++){ int d=rs[(q+off)%rs.size()]; tried++; int n=partners(val[d],b); nprobe+=n; static u16 cd[CAP*5+16]; int nc=multi(b,NG,cd); for(int i=NG;i<n;i++) cd[nc++]=i; for(int q=0;q<nc;q++) { int i=cd[q]; u32 e=T1.get(b[i]); if(!e) continue; if(i<NG) e=(e^(pid(d,psrc[i])<<14))-1; u32 c=e&16383; if(c==0) continue; if(c==1){ u32 p=e>>14; if(aff[p>>9]|aff[p&511]) continue; } hit[nh++]=b[i]; } if(nh>6000) break; }
  nhit+=nh; ncl++;  if(NOV>0&&nh>1){ // least visited first: compare a few random hits
    for(int k=0;k<min(nh,8);k++) swap(hit[k],hit[k+rng.below(nh-k)]); int c=min(nh,8); stable_sort(hit,hit+c,[](u64 a,u64 b){ return vz(a)<vz(b); }); }
  u64 pick=0; int seen=0; for(int k=0;k<MAXHIT&&nh>0;k++){ int j=NOV>0?0:rng.below(nh); if(NOV>0){ u64 h=hit[0]; for(int q=1;q<nh&&q<8;q++) hit[q-1]=hit[q]; if(nh>8) hit[7]=hit[nh-1]; nh--; if(banned(h)||sfind(h)>=0) continue; u8 c=vz(h); if(c&&rng.u()>=pow(NOV,min<int>(c,20))) continue; ncov++; if(cover(h)){ ncs++; pick=h; break; } continue; } u64 h=hit[j]; hit[j]=hit[--nh]; if(h==pick||banned(h)||sfind(h)>=0) continue; ncov++; if(cover(h)){ ncs++; seen++; if(rng.below(seen)==0) pick=h; if(seen>=MAXSEEN) break; } }
  return pick; }
// is y derivable from two reachable members, given its table entry (with `own` pair removed)?
static bool reach1(u64 h);
static inline bool reachE(u32 e,u64 y){ u32 c=e&16383; if(c==1){ u32 p=e>>14; if(aff[p>>9]|aff[p&511]) return false; u64 a=val[p>>9],b=val[p&511]; if(a<b) swap(a,b); // tags can collide: check the numbers
    return y==1||a+b==y||a-b==y||a*b==y||(b&&a%b==0&&a/b==y); } return c>1&&reach1(y); }
static bool reach1(u64 h){ static Tri t[CAP*5]; int m=triads(h,t); for(int i=0;i<m;i++) if(!aff[t[i].x]&&!aff[t[i].y]) return true; return false; }

static double cprobe=60000,nsol[8],ntry[8]; static int FWD=8; static double PCL=0.05;
// ---- peel: d = p +- r with p = product of two members close to d, r small
struct Peel { u64 p,r; };
static int NP=0,TPROBE=60000; static vector<Peel> peels; static vector<u64> sortedS;
static void sort_reach(){ sortedS.clear(); for(int i=0;i<hi;i++) if(val[i]&&!aff[i]&&val[i]>1) sortedS.push_back(val[i]); sort(sortedS.begin(),sortedS.end()); }
static void find_peels(u64 d,int each){ // products near d, `each` on both sides per member; smallest remainders first
  peels.clear(); int n=sortedS.size(); int j=n; for(int i=0;i<n;i++){ u64 s=sortedS[i],q=d/s; while(j>0&&sortedS[j-1]>q) j--;
    if(j+each<=i) break;
    for(int k=max(i,j-each);k<min(n,j+each);k++){ if(sortedS[k]>LIM/s) break; u64 p=s*sortedS[k]; if(p==d) continue; peels.push_back({p,p>d?p-d:d-p}); } }
  auto lt=[](const Peel&a,const Peel&b){ return a.r<b.r; }; if(NP>0&&(int)peels.size()>NP) nth_element(peels.begin(),peels.begin()+NP,peels.end(),lt); }
// a non-member h, reachable, with r = h?s
static bool closeV(u64 r,u64&h){ static u64 b[CAP*5+16]; int n=partners(r,b); nprobe+=n; static u16 cd[CAP*5+16]; n=maybe(b,n,cd); if(!n) return false; int c0=rng.below(n);
  for(int q=0;q<n;q++){ int i=cd[q+c0<n?q+c0:q+c0-n]; if(u32 e=T1.get(b[i])){ if(b[i]==r||banned(b[i])||!reachE(e,b[i])||sfind(b[i])>=0) continue; h=b[i]; return true; } } return false; }
static int PE=2,N4=3,D3B=0,D3P=3000; static u64 Tn[5];
static inline bool fresh(u64 v){ return !banned(v)&&sfind(v)<0; }
// ---- grid: all one-step results sorted by magnitude (rebuilt now and then; entries may be stale, users verify)
static const int GB=8; static u32 gst[(60<<GB)+2]; static vector<u64> gv; static u64 gridAge=1<<30; static int GRIDEV=40;
static inline u32 gb(u64 v){ int l=63-__builtin_clzll(v); return l>=GB?((l-GB+1)<<GB)+((v>>(l-GB))&((1<<GB)-1)):v; }
static void grid_build(){ static u64 b[CAP*5+16]; static vector<u64> tmp; tmp.clear(); static u64 keep[CAP]; memcpy(keep,val,sizeof keep); int h0=hi;
  for(int i=0;i<h0;i++) if(keep[i]){ int n=0; val[i]=0; /* pairs with later members only */ n=gen<false>(keep[i],false,b,nullptr); if(2*keep[i]<=LIM) b[n++]=2*keep[i]; if(keep[i]>1&&keep[i]<=LIM/keep[i]) b[n++]=keep[i]*keep[i]; tmp.insert(tmp.end(),b,b+n); }
  memcpy(val,keep,sizeof keep); memset(gst,0,sizeof gst); for(u64 v:tmp) gst[gb(v)+1]++; const int NB=60<<GB; for(int i=0;i<NB;i++) gst[i+1]+=gst[i]; static vector<u32> at; at.assign(gst,gst+NB+1); gv.resize(tmp.size()); for(u64 v:tmp) gv[at[gb(v)]++]=v; gridAge=0; }
// two new numbers for a single root d
static bool two(u64 d,u64&h1,u64&h2){
  static u64 a[CAP*5+16],b[CAP*5+16]; int n=partners(d,a); double left=cprobe; 
  // forward/forward: d = x?y, both one-step results: a random stretch of the list of all one-step results
  if(FWD>0){ if(++gridAge>(u64)GRIDEV) grid_build(); static u64 g[4100]; static u16 gx[4100],cd[4100]; const __m512i D=_mm512_set1_epi64(d),Lm=_mm512_set1_epi64(LIM); size_t N=gv.size(),pos=N?rng.below(N):0,todo=min<size_t>(N,(size_t)FWD);
    while(todo>0){ size_t m=min<size_t>({todo,N-pos,(size_t)2000}); const u64*b=gv.data()+pos; int c=0; todo-=m; pos+=m; if(pos>=N) pos=0; nprobe+=2*m; __m128i idx=_mm_setr_epi16(0,1,2,3,4,5,6,7);
      for(size_t q=0;q<m;q+=8,idx=_mm_add_epi16(idx,_mm_set1_epi16(8))){ __mmask8 all=m-q<8?(1u<<(m-q))-1:255; __m512i x=_mm512_maskz_loadu_epi64(all,b+q),e=_mm512_abs_epi64(_mm512_sub_epi64(D,x)),f=_mm512_add_epi64(D,x);
        __mmask8 k1=_mm512_mask_test_epi64_mask(all,e,e),k2=_mm512_mask_cmple_epu64_mask(all,f,Lm);
        _mm512_storeu_si512(g+c,_mm512_maskz_compress_epi64(k1,e)); _mm_storeu_si128((__m128i*)(gx+c),_mm_maskz_compress_epi16(k1,idx)); c+=__builtin_popcount(k1);
        _mm512_storeu_si512(g+c,_mm512_maskz_compress_epi64(k2,f)); _mm_storeu_si128((__m128i*)(gx+c),_mm_maskz_compress_epi16(k2,idx)); c+=__builtin_popcount(k2); }
      int mc=maybe(g,c,cd); for(int w=0;w<mc;w++){ u64 y=g[cd[w]],x=b[gx[cd[w]]]; u32 e=T1.get(y); if(!e||x==y||x==d||y==d||!reachE(e,y)||banned(x)||banned(y)||sfind(x)>=0||sfind(y)>=0||!reach1(x)) continue; h1=x; h2=y; nsol[6]++; return true; } } }
  while(n>0&&left>0){ int j=rng.below(n); u64 h=a[j]; a[j]=a[--n]; if(banned(h)||sfind(h)>=0) continue; int m=gen<false>(h,true,b,nullptr); left-=m; nprobe+=m;
    static u16 cd[CAP*5+16]; int mc=maybe(b,m,cd); for(int w=0;w<mc;w++) if(int i=cd[w]; u32 e=T1.get(b[i])){ u64 y=b[i]; if((e&16383)==1&&!reachE(e,y)) continue; if(y==h||y==d||banned(y)||sfind(y)>=0) continue; if(reach1(y)){ h1=h; h2=y; return true; } } }
  return false; }

// d = p1 +- (p2 +- r2), all three one-step results or members. At most b new numbers.
static int triple(u64 d,int b,u64*o){
  if(++gridAge>(u64)GRIDEV) grid_build();
  u32 lo=gst[gb(d/2+1)],hi2=gst[min<u32>(gb(min<u64>(LIM,d<LIM/2?2*d:LIM))+1,60<<GB)]; if(lo>=hi2) return 0; u32 n=hi2-lo,c0=rng.below(n);
  auto isnew=[&](u64 v){ int k=sfind(v); return k<0?1:aff[k]?9:0; };
  int left=TPROBE;
  for(u32 q=0;q<n&&left>0;q++){ u64 p1=gv[lo+(q+c0<n?q+c0:q+c0-n)]; if(p1==d) continue; u64 r1=p1>d?p1-d:d-p1; u32 g=gb(r1); int c1=-1;
    left-=gst[g+1]-gst[g]+1;
    for(u32 k=gst[g];k<gst[g+1];k++){ u64 p2=gv[k]; if(p2==r1) continue; u64 r2=p2>r1?p2-r1:r1-p2; nprobe++; if(!btest(r2)) continue;
      if(c1<0) c1=1+isnew(p1); int c=c1+isnew(p2); if(c>b) continue; c+=isnew(r2); if(c>b) continue; u32 e=T1.get(r2); if(!e) continue;
      if(banned(p1)||banned(p2)||banned(r1)||banned(r2)||isnew(r1)!=1) continue;
      if(isnew(r2)&&!reachE(e,r2)) continue; if(isnew(p1)){ u32 e1=T1.get(p1); if(!e1||!reachE(e1,p1)){ c1=99; break; } } if(isnew(p2)){ u32 e2=T1.get(p2); if(!e2||!reachE(e2,p2)) continue; }
      int m=0; for(u64 v:{p1,p2,r2,r1}) if(isnew(v)&&find(o,o+m,v)==o+m) o[m++]=v; return m; } }
  return 0; }
// ---- factorisations: d = a*b with both factors cheap (cached divisor lists)
static inline u64 mulm(u64 a,u64 b,u64 m){ return (unsigned __int128)a*b%m; }
static u64 powm(u64 a,u64 e,u64 m){ u64 r=1; a%=m; for(;e;e>>=1){ if(e&1) r=mulm(r,a,m); a=mulm(a,a,m); } return r; }
static bool prime(u64 n){ if(n<2) return false; for(u64 p:{2,3,5,7,11,13,17,19,23,29,31,37}){ if(n%p==0) return n==p; } u64 d=n-1; int k=__builtin_ctzll(d); d>>=k; for(u64 a:{2,3,5,7,11,13,17,19,23,29,31,37}){ u64 x=powm(a,d,n); if(x==1||x==n-1) continue; bool c=true; for(int i=1;i<k&&c;i++){ x=mulm(x,x,n); if(x==n-1) c=false; } if(c) return false; } return true; }
static void factor(u64 n,vector<u64>&f){ if(n==1) return; if(n<65536ull*4||prime(n)){ if(n>=65536ull*4){ f.push_back(n); return; } for(u64 p=2;p*p<=n;p++) while(n%p==0){ f.push_back(p); n/=p; } if(n>1) f.push_back(n); return; }
  for(u64 c=1;;c++){ u64 x=c+1,y=x,g=1; auto st=[&](u64 z){ return (u64)(((unsigned __int128)z*z+c)%n); }; while(g==1){ u64 q=1,sx=x,sy=y; int i=0; for(;i<64;i++){ x=st(x); y=st(st(y)); u64 z=x>y?x-y:y-x; if(!z) break; q=mulm(q,z,n); } g=std::__gcd(q,n); if(g==n||i<64){ x=sx; y=sy; g=1; while(g==1){ x=st(x); y=st(st(y)); g=std::__gcd(x>y?x-y:y-x,n); } break; } } if(g!=n){ factor(g,f); factor(n/g,f); return; } } }
static unordered_map<u64,vector<u64>> divc; static u64 nfac=0;
static const vector<u64>& divs(u64 n){ // divisors a with 1<a<=sqrt(n)
  auto it=divc.find(n); if(it!=divc.end()) return it->second; if(divc.size()>300000) divc.clear(); nfac++;
  static vector<u64> f; f.clear(); u64 m=n; for(u64 p:{2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97}) while(m%p==0){ f.push_back(p); m/=p; } factor(m,f); sort(f.begin(),f.end());
  vector<u64> d{1}; for(size_t i=0;i<f.size()&&d.size()<4000;){ size_t j=i; while(j<f.size()&&f[j]==f[i]) j++; size_t k=d.size(); u64 q=1; for(size_t e=i;e<j;e++){ q*=f[i]; for(size_t w=0;w<k;w++) if((unsigned __int128)d[w]*q<=n) d.push_back(d[w]*q); } i=j; }
  vector<u64> o; for(u64 a:d) if(a>1&&a<=n/a) o.push_back(a); return divc[n]=o; }
static inline int cost1(u64 v){ int k=sfind(v); if(k>=0) return aff[k]?9:0; if(banned(v)||!btest(v)) return 9; u32 e=T1.get(v); return e&&reachE(e,v)?1:9; }
static double PNEAR=16,PDEEP=8; static u64 npr[4]={};
static int prodsplit(u64 d,int b,u64*o){ // d reachable through a product; o in dependency order, d itself not included
  const auto&D=divs(d); int n=D.size(); if(!n) return 0; int c0=rng.below(n); nprobe+=n;
  for(int q=0;q<n;q++){ u64 a=D[q+c0<n?q+c0:q+c0-n],y=d/a; if(cost1(a)>1) swap(a,y); int ca=cost1(a); if(ca>1) continue; int cy=cost1(y); if(ca+cy==0) continue;
    if(cy<=1){ if(ca+cy>b) continue; int m=0; if(ca) o[m++]=a; if(cy&&y!=a) o[m++]=y; npr[0]++; return m; }
    if(ca==1&&fresh(y)&&!(y==d)){ bool ok=(!(a+y>LIM)&&cost1(a+y)==0)||cost1(y>a?y-a:a-y)==0||(y%a==0&&cost1(y/a)==0)||(y<=LIM/a&&a*y!=d&&cost1(a*y)==0); if(ok){ o[0]=a; o[1]=y; npr[1]++; return 2; } } }
  if(b>=3) for(int k=0,q=0;q<n&&k<PDEEP;q++){ u64 a=D[q+c0<n?q+c0:q+c0-n],y=d/a; if(cost1(a)>1) swap(a,y); if(cost1(a)!=1||!fresh(y)||cost1(y)<=1) continue; k++; u64 h; if(closeV(y,h)&&h!=a&&h!=d){ o[0]=a; o[1]=h; o[2]=y; npr[2]++; return 3; } }
  return 0; }
static int nearprod(u64 d,int b,u64*o){ if(b<3||ord_.empty()) return 0; for(int k=0;k<PNEAR;k++){ u64 s=val[ord_[rng.below(ord_.size())]]; u64 p=rng.below(2)?d+s:d>s?d-s:s-d; if(p<4||p>LIM||!fresh(p)||p==s) continue; const auto&D=divs(p); int n=D.size(); if(!n) continue; int c0=rng.below(n); nprobe+=n;
    for(int q=0;q<n;q++){ u64 a=D[q+c0<n?q+c0:q+c0-n],y=p/a; int ca=cost1(a); if(ca>1) continue; int cy=cost1(y); if(cy>1||ca+cy+1>b||a==d||y==d) continue; int m=0; if(ca) o[m++]=a; if(cy&&y!=a) o[m++]=y; o[m++]=p; npr[3]++; return m; } } return 0; }
// ---- quotient and remainder: d = s*k +- r, or s = d*k +- r, for a member s; and d = k*(s+-e) +- f
static double PEU=1,PEU2=1; static u64 neu[6]={};
struct Pl { u64 v[5]; int m; };
static bool plan(std::initializer_list<u64> need,std::initializer_list<u64> made,u64 d,int b,Pl&P){ // `need` values must be members or one-step results, `made` follow from them in order
  P.m=0; auto has=[&](u64 v){ for(int i=0;i<P.m;i++) if(P.v[i]==v) return true; return false; };
  for(u64 v:need){ if(v==d) return false; if(v==0||has(v)) continue; int c=cost1(v); if(c>1) return false; if(c){ if(P.m>=b||P.m>=5) return false; P.v[P.m++]=v; } }
  for(u64 v:made){ if(v==d||v==0||v>LIM) return false; if(has(v)) continue; int k=sfind(v); if(k>=0&&!aff[k]) continue; if(k>=0||banned(v)||P.m>=b||P.m>=5) return false; P.v[P.m++]=v; } return P.m>0; }
static int euclid(u64 d,int b,u64*o){ if(b<2||ord_.empty()) return 0; int n=ord_.size(),c0=rng.below(n); Pl P; nprobe+=2*n;
  for(int q=0;q<n;q++){ u64 s=val[ord_[q+c0<n?q+c0:q+c0-n]]; if(s==d||s<2) continue; const bool inv=s>d; u64 A=inv?s:d,B=inv?d:s,k0=A/B; if(k0<1||B<2) continue;
    for(u64 k:{k0,k0+1}){ if(k<2||k>LIM/B) continue; u64 p=B*k,r=p>A?p-A:A-p; if(r&&!btest(r)&&sfind(r)<0) continue; if(!btest(k)&&sfind(k)<0) continue; // p = A +- r
      if(plan({k,r},{p},d,b,P)){ for(int i=0;i<P.m;i++) o[i]=P.v[i]; neu[inv]++; return P.m; } } }
  return 0; }
static int euclid2(u64 d,int b,u64*o){ if(b<3||ord_.empty()) return 0; Pl P; // d = k*q +- f with q = s +- e, k a small one-step result or member
  for(int t=0;t<PEU2;t++){ u64 s=val[ord_[rng.below(ord_.size())]]; if(rng.below(2)){ u64 z=val[ord_[rng.below(ord_.size())]]; if(z>s) s=z; } if(s>=d||s<16) continue; u64 k0=d/s; if(k0<2) continue; u32 g=gb(k0); u32 lo=gst[g>1?g-1:0],hi2=gst[min<u32>(g+2,60<<GB)]; int N=hi2-lo; if(N<=0) continue; int c0=rng.below(N); if(N>64) N=64;
    for(int i=0;i<N;i++){ u32 at=lo+c0+i; if(at>=hi2) at-=hi2-lo; u64 k=gv[at]; if(k<2) continue; nprobe++; u64 q0=d/k; for(u64 q:{q0,q0+1}){ u64 e=q>s?q-s:s-q; if(e&&!btest(e)&&sfind(e)<0) continue; if(q>LIM/k) continue; u64 p=q*k,f=p>d?p-d:d-p; if(f&&!btest(f)&&sfind(f)<0) continue; if(e==0) continue;
        bool ok=f?plan({k,e,f},{q,p},d,b,P):plan({k,e},{q},d,b,P); if(ok){ for(int j=0;j<P.m;j++) o[j]=P.v[j]; neu[2]++; return P.m; } } } }
  return 0; }
static double PPR=1;
// new numbers (dependency order) that make root d reachable; at most b of them. 0 = none
static int chain(u64 d,int b,u64*o){
  if(b<2) return 0;
  if(rng.u()<PEU){ Tick tk(C_EU); int c=euclid(d,b,o); if(!c&&PEU2>0) c=euclid2(d,b,o); if(c) return c; }
  if(rng.u()<PPR){ Tick tk(C_PROD); int c=prodsplit(d,b,o); if(c) return c; }
  ntry[2]++; { Tick tk(C_PEEL2); sort_reach(); find_peels(d,PE);
  for(auto&q:peels) if(!btest(q.r)) continue; else if(u32 e=T1.get(q.r)) if(reachE(e,q.r)&&fresh(q.r)&&fresh(q.p)&&q.r!=q.p){ o[0]=q.p; o[1]=q.r; nsol[2]++; return 2; } }
  u64 x,y; bool w2; { Tick tk(C_TWO); w2=two(d,x,y); } if(w2){ o[0]=y; o[1]=x; nsol[3]++; return 2; }
  if(b<3) return 0;
  if(PNEAR>0){ Tick tk(C_NEAR); int c=nearprod(d,b,o); if(c) return c; }
  { Tick tk(C_CH3); ntry[7]++; int c=triple(d,b,o); if(c){ nsol[7]++; Tn[min(c,4)]++; return c; } }
  if(D3B>0){ static u64 q[CAP*5+16]; int n=partners(d,q); double c0=cprobe; int f0=FWD; cprobe=D3P; FWD=D3P; bool ok=false; u64 h=0,x,y; for(int k=0;k<D3B&&n>0&&!ok;k++){ int j=rng.below(n); h=q[j]; q[j]=q[--n]; if(!fresh(h)) continue; ok=two(h,x,y)&&x!=d&&y!=d; } cprobe=c0; FWD=f0; if(ok){ o[0]=y; o[1]=x; o[2]=h; nsol[4]++; return 3; } }
  if(NP>0){ ntry[4]++; int lim=min<int>(peels.size(),NP), c0=rng.below(8);
  for(int i=0;i<lim;i++){ auto q=peels[min<int>(lim-1,i^c0)]; if(!fresh(q.r)||!fresh(q.p)) continue; u64 h; if(closeV(q.r,h)&&h!=q.p){ o[0]=q.p; o[1]=h; o[2]=q.r; nsol[4]++; return 3; } } }
  int lim=min<int>(peels.size(),NP); if(b<4||!lim) return 0;
  Tick tk(C_CH4); ntry[5]++; vector<Peel> z(peels.begin(),peels.begin()+lim);
  for(int k=0;k<N4;k++){ auto q=z[rng.below(lim)]; if(!fresh(q.r)||!fresh(q.p)) continue; u64 w[12]; int c=chain(q.r,b-2,w); if(!c) continue;
    bool dup=false; for(int i=0;i<c;i++) dup|=w[i]==q.p||w[i]==d; if(dup) continue; o[0]=q.p; for(int i=0;i<c;i++) o[i+1]=w[i]; o[c+1]=q.r; nsol[5]++; return c+2; }
  return 0; }
static vector<int> newslots; static double PSEQ=0.7;
static void put(u64 h){ { u8&c=vz(h); nins++; if(!c) ndist++; if(c<255) c++; } int s=insert_(h,3); newslots.push_back(s); U.push_back(s); rederive(); }
static bool solve(int b){
  if(U.empty()) return true; if(b<=0||U.size()>60) return false;
  u64 h=close1(); if(h){ put(h); return U.empty(); }
  if(b==1) return false;
  vector<int> roots; for(int s:U) if(covers_all(s)) roots.push_back(s);
  if(!roots.empty()){ int d=roots[rng.below(roots.size())];
    { u64 o[12]; int c=chain(val[d],b,o); for(int i=0;i<c;i++) if(sfind(o[i])<0) put(o[i]); return U.empty(); }
  }
  // several roots: rebuild them one after the other, or merge two, or close one
  if(rng.u()<PSEQ){ int need=0; int d=U[rng.below(U.size())]; for(int k=0;k<3;k++){ int e=U[rng.below(U.size())]; if(val[e]<val[d]) d=e; } u64 o[12]; int c=0; u64 h1; if(closeV(val[d],h1)){ o[0]=h1; c=1; } else c=chain(val[d],b-need,o); if(!c) return false; for(int i=0;i<c;i++) if(sfind(o[i])<0) put(o[i]); return solve(b-c); }
  if(rng.below(2)){ static u64 p[2][CAP*5+16]; int i=rng.below(U.size()),j=rng.below(U.size()-1); if(j>=i) j++; int n0=partners(val[U[i]],p[0]),n1=partners(val[U[j]],p[1]);
    static u16 stamp[1<<14]; static u16 st=0; if(++st==0){ memset(stamp,0,sizeof stamp); st=1; } for(int k=0;k<n0;k++) stamp[(p[0][k]*MUL)>>50]=st; int m=0; for(int k=0;k<n1;k++) if(stamp[(p[1][k]*MUL)>>50]==st) p[1][m++]=p[1][k];
    if(m){ sort(p[0],p[0]+n0); int w=0; for(int k=0;k<m;k++) if(binary_search(p[0],p[0]+n0,p[1][k])&&!banned(p[1][k])&&sfind(p[1][k])<0) p[1][w++]=p[1][k]; if(w){ put(p[1][rng.below(w)]); return solve(b-1); } } }
  // close one root with a hit that shrinks U most
  { static u64 q[CAP*5+16]; int d=U[rng.below(U.size())]; int n=partners(val[d],q),m=0; for(int i=0;i<n;i++) if(T1.count(q[i])>(i<NG)&&reach1(q[i])) q[m++]=q[i]; u64 best=0; int bl=1<<20; for(int k=0;k<8&&m;k++){ int j=rng.below(m); u64 z=q[j]; q[j]=q[--m]; if(banned(z)||sfind(z)>=0) continue; int l=1<<20; cover(z,&l); if(l<bl){ bl=l; best=z; } }
    if(best&&bl<(int)U.size()){ put(best); return solve(b-1); } }
  return false; }

// ---- hub moves: one new number h that shortens the private chains of several members at once
static int cs[CAP]; // helpers private to a member (subtree size in the dominator tree of the use graph)
static int dom[CAP],dep[CAP];
static inline bool inside(int t,int p){ while(dep[p]>dep[t]) p=dom[p]; return p==t; } // is p equal to t or private to t
alignas(64) static u64 anc[CAP][8]; static inline bool needs(int p,int t){ return anc[p][t>>6]>>(t&63)&1; } // p is or was derived from t
static void cones(){ for(int i=0;i<hi;i++) if(val[i]&&kind[i]==1){ memset(anc[i],0,64); } for(int s:ord_){ _mm512_store_si512(anc[s],_mm512_or_si512(_mm512_load_si512(anc[wa[s]]),_mm512_load_si512(anc[wb[s]]))); anc[s][s>>6]|=1ull<<(s&63); }
  for(int i=0;i<hi;i++){ dom[i]=-2; cs[i]=0; dep[i]=0; } // -2 unused, -1 root
  for(int k=(int)ord_.size()-1;k>=0;k--){ int s=ord_[k]; int d=dom[s]; if(kind[s]==2||d==-2) d=dom[s]=-1; dep[s]=d<0?1:dep[d]+1;
    for(int w:{(int)wa[s],(int)wb[s]}){ if(kind[w]!=3) continue; if(dom[w]==-2) dom[w]=s; else { int a=dom[w],b=s; while(a!=b){ if(a<0||b<0){ a=b=-1; break; } if(dep[a]>=dep[b]) a=dom[a]; else b=dom[b]; } dom[w]=a; } } }
  for(int s:ord_) if(dom[s]>=0) cs[dom[s]]+=cs[s]+1; }
struct Snap2 { vector<u64> v,a,b; vector<u8> k; };
static void save2(Snap2&z){ z.v.clear(); z.a.clear(); z.b.clear(); z.k.clear(); for(int s:ord_){ z.v.push_back(val[s]); z.a.push_back(val[wa[s]]); z.b.push_back(val[wb[s]]); z.k.push_back(kind[s]); } }
static void restore2(const Snap2&z){ static vector<u64> s; s=z.v; sort(s.begin(),s.end()); static vector<int> del; del.clear(); for(int h:helpers) if(!binary_search(s.begin(),s.end(),val[h])) del.push_back(h); for(int h:del) erase_(h);
  for(size_t i=0;i<z.v.size();i++) if(sfind(z.v[i])<0) insert_(z.v[i],z.k[i]); ord_.clear(); U.clear(); for(size_t i=0;i<z.v.size();i++){ int q=sfind(z.v[i]); aff[q]=0; wa[q]=sfind(z.a[i]); wb[q]=sfind(z.b[i]); ord_.push_back(q); } }
// ---- hidden bases: numbers x for which unusually many targets are close to a multiple of x
static vector<u64> pool; static vector<double> poolw; static u64 pstat[4]={};
static void find_bases(const vector<u64>&tg,int per,int lo,int hi2){ // `per` best numbers of every octave 2^lo..2^hi2
  vector<pair<float,u64>> v; for(int o=lo;o<hi2;o++){ v.clear(); for(u64 x=1ull<<o;x<(2ull<<o);x++){ float s=0; for(u64 t:tg){ if(t<=20*x) continue; u64 r=t%x,e=min(r,x-r); if(8*e+4<=x) s+=log2f((float)x/(2*e+1))-2; } if(s>0) v.push_back({-s,x}); }
    size_t k=min<size_t>(per,v.size()); partial_sort(v.begin(),v.begin()+k,v.end()); for(size_t i=0;i<k;i++){ pool.push_back(v[i].second); poolw.push_back((poolw.empty()?0:poolw.back())+1.0/(i+2)); } } }
static void rank_pairs(const vector<u64>&tg,int per,double wp){ // products of two bases fit targets far more tightly: rank the candidates again by their best pairs
  int n=pool.size(); if(n<2||per<1) return; vector<float> sc(n,0.f); vector<float> best(n); const float base=log2f(n)+1;
  for(u64 t:tg){ fill(best.begin(),best.end(),0.f); for(int i=0;i<n;i++) for(int j=i;j<n;j++){ u64 X=pool[i]*pool[j]; if(X>t+t/2) continue; u64 r=t%X,e=min(r,X-r); if(e>X>>9) continue; float b=log2f((float)X/(2.f*e+1))-.5f*log2f((float)max<u64>(1,(t+e)/X)); best[i]=max(best[i],b); best[j]=max(best[j],b); } for(int i=0;i<n;i++) sc[i]+=max(0.f,best[i]-base); }
  vector<int> o(n); for(int i=0;i<n;i++) o[i]=i; sort(o.begin(),o.end(),[&](int a,int b){ return sc[a]>sc[b]; }); vector<double> w(n); double sa=0,sb=0; for(int i=0;i<n;i++){ w[i]=1.0/(i%per+2); sa+=w[i]; sb+=1.0/(i+5); }
  for(int i=0;i<n;i++) w[i]*=(1-wp)/sa; for(int q=0;q<n;q++) if(sc[o[q]]>0) w[o[q]]+=wp/sb/(q+5); double a=0; for(int i=0;i<n;i++) poolw[i]=a+=w[i]; }
static u64 pick_base(){ double u=rng.u()*poolw.back(); return pool[lower_bound(poolw.begin(),poolw.end(),u)-poolw.begin()]; }
struct Use { int t,g; };
static vector<Use> huse;
static int HQ=1,HQM=1; static u64 hqn[4]={};
static int hub_score(u64 h,u32 eh,int self=-1){ int hp=self,hq=self; if((eh&16383)==1){ hp=eh>>23; hq=(eh>>14)&511; } // expected change in size if h (reachable, new) is added; fills huse
  static Tri tr[CAP*5]; huse.clear(); int m=triads(h,tr),g=0; static int best[CAP]; static vector<int> tch; tch.clear();
  static int px[64],py[64]; int np=0; for(int i=0;i<m&&np<64;i++) if(!aff[tr[i].x]&&!aff[tr[i].y]&&tr[i].x!=self&&tr[i].y!=self){ px[np]=tr[i].x; py[np++]=tr[i].y; }
  auto free_of=[&](int t){ if(!np) return true; for(int i=0;i<np;i++) if(!needs(px[i],t)&&!needs(py[i],t)&&!inside(t,px[i])&&!inside(t,py[i])) return true; return false; }; // h can be made without t and its private chain
  for(int i=0;i<m;i++){ int x=tr[i].x,y=tr[i].y; if(x==self||y==self) continue; if((x==hp&&y==hq)||(x==hq&&y==hp)) continue; if(cs[y]>cs[x]) swap(x,y); int t=x,o=y; if(cs[t]<1) continue; if(inside(t,o)||(hp>=0&&(inside(t,hp)||inside(t,hq)))){ t=y; o=x; if(cs[t]<1||inside(t,o)||(hp>=0&&(inside(t,hp)||inside(t,hq)))) continue; } if(needs(o,t)||!free_of(t)){ swap(t,o); if(cs[t]<1||inside(t,o)||needs(o,t)||!free_of(t)) continue; } if(!best[t]) tch.push_back(t); best[t]=max(best[t],cs[t]); }
  static u64 y[CAP*5+16]; static u16 sr[CAP*5+16],cd[CAP*5+16]; int n=gen<true>(h,true,y,sr),c=0; for(int i=0;i<n;i++){ y[c]=y[i]; sr[c]=sr[i]; c+=cs[sr[i]]>=2; } nprobe+=c; int k=self>=0?multi(y,c,cd):maybe(y,c,cd);
  for(int w=0;w<k;w++){ int i=cd[w],t=sr[i]; if(best[t]>=cs[t]-1&&best[t]) continue; u32 e=T1.get(y[i]); if(!e) continue; if(self>=0) e=(e^(pid(self,t)<<14))-1; if((e&16383)==0||y[i]==val[t]||y[i]==h||!reachE(e,y[i])||sfind(y[i])>=0) continue; if(hp>=0&&(inside(t,hp)||inside(t,hq))) continue; if((e&16383)==1&&(inside(t,e>>23)||inside(t,(e>>14)&511)||needs(e>>23,t)||needs((e>>14)&511,t))) continue; if(!free_of(t)) continue; if(!best[t]) tch.push_back(t); best[t]=cs[t]-1; }
  if(HQ&&h>3) for(int t:ord_){ if(cs[t]<2||best[t]>=cs[t]-1) continue; u64 d=val[t]; if(d==h) continue; if((hp>=0&&(inside(t,hp)||inside(t,hq)))||!free_of(t)) continue; u64 A=max(d,h),B=min(d,h); if(B<2) continue; u64 k0=A/B,r0=A-k0*B; int bc=99; nprobe++; // d = h*k +- r (or h = d*k +- r)
    for(int z=0;z<2;z++){ u64 k=k0+z,r=z?B-r0:r0; if(k<2||k>LIM/B) continue; if(!btest(k)&&sfind(k)<0) continue; if(r&&!btest(r)&&sfind(r)<0) continue; int c=1+cost1(k)+(r&&r!=k?cost1(r):0); bc=min(bc,c); } int g1=cs[t]-bc; if(g1>best[t]){ if(!best[t]) tch.push_back(t); best[t]=g1; hqn[0]++; } }
  for(int t:tch){ bool sub=false; for(int q=dom[t];q>=0&&!sub;q=dom[q]) sub=best[q]>=best[t]; if(!sub) g+=best[t]; huse.push_back({t,best[t]}); } for(int t:tch) best[t]=0; return 1-g; }
// logical removal of t's private chain; true if t can be reached again with h (and maybe one more number)
static int rebuild_with(int t,u64 h){ // returns change in size, 0 if nothing done
  int cur[64],nr=0; static int us[CAP]; memset(us,0,sizeof(int)*hi); for(int s:ord_){ us[wa[s]]++; if(wb[s]!=wa[s]) us[wb[s]]++; }
  static int q[80]; int qn=0; q[qn++]=t; for(int i=0;i<qn&&nr<60;i++){ int s=q[i]; for(int c=0;c<2;c++){ int w=c?wb[s]:wa[s]; if(c&&w==wa[s]) break; if(kind[w]==3&&val[w]!=h&&--us[w]==0){ cur[nr++]=w; q[qn++]=w; } } }
  if(nr==0) return 0; static Snap z; save(z); for(int i=0;i<nr;i++) aff[cur[i]]=1; U.clear(); detach(); rederive();
  { size_t j=0; for(size_t i=0;i<U.size();i++){ bool d=false; for(int k=0;k<nr;k++) d|=U[i]==cur[k]; if(!d) U[j++]=U[i]; } U.resize(j); }
  if(U.empty()){ for(int i=0;i<nr;i++) erase_(cur[i]); return -nr; }
  if(nr>=2&&aff[t]==1){ u64 v=val[t]; u64 c[5]; int m=0; if(v+h<=LIM) c[m++]=v+h; if(v!=h) c[m++]=v>h?v-h:h-v; if(v<=LIM/h) c[m++]=v*h; if(v%h==0) c[m++]=v/h; if(h%v==0) c[m++]=h/v;
    for(int i=0;i<nr;i++) aff[cur[i]]=2; for(int i=0;i<m;i++){ u32 e=T1.get(c[i]); if(!e||c[i]==v||c[i]==h||!reachE(e,c[i])||sfind(c[i])>=0) continue; if(!cover(c[i])) continue; for(int k=0;k<nr;k++) erase_(cur[k]); put(c[i]); return 1-nr; } }
  if(int hs=sfind(h); HQ&&nr>=2&&aff[t]==1&&hs>=0&&!aff[hs]){ for(int i=0;i<nr;i++) aff[cur[i]]=2; u64 d=val[t],A=max(d,h),B=min(d,h),k0=B>1?A/B:0,r0=B>1?A%B:0; Pl P,Q; Q.m=99; for(int z=0;z<2&&B>1;z++){ u64 k=k0+z,r=z?B-r0:r0; if(k<2||k>LIM/B) continue; if(plan({k,r},{k*B},d,nr,P)&&P.m<Q.m) Q=P; }
    if(Q.m<=nr-HQM){ static Snap2 z2; for(int k=0;k<nr;k++) erase_(cur[k]); for(int i=0;i<Q.m;i++) put(Q.v[i]); if(!U.empty()){ fprintf(stderr,"quotient inconsistent\n"); abort(); } hqn[1]++; return Q.m-nr; } }
  for(int i=0;i<nr;i++) aff[cur[i]]=0; undo_order(z); return 0; }
// ---------- registers
// ---- ejection: replace v by x; users that x does not serve are replaced in turn
static u64 ejn[8]={}; static int EJS=8; struct Mv{ u64 t=0,n=0,d=0,c=0,up=0,dn=0; }; static Mv mv[16]; static int mvk=0; static u64 nins0=0;
static u64 best_hit(int&bl){ // reachable non-member that serves most of U
  static u64 b[CAP*5+16]; static u16 cd[CAP*5+16]; static u64 hit[CAP*20]; int nh=0; bl=1<<20; int off=rng.below(U.size());
  static vector<int> rs; rs.clear(); for(int s:U) if(covers_all(s)) rs.push_back(s); if(rs.empty()) rs=U; off%=rs.size(); for(size_t q=0;q<rs.size()&&(int)q<NROOT;q++){ int d=rs[(q+off)%rs.size()]; if(nh>CAP*14) break; int n=partners(val[d],b); nprobe+=n; int nc=multi(b,NG,cd); for(int i=NG;i<n;i++) cd[nc++]=i;
    for(int w=0;w<nc;w++){ int i=cd[w]; u32 e=T1.get(b[i]); if(!e) continue; if(i<NG) e=(e^(pid(d,psrc[i])<<14))-1; u32 c=e&16383; if(c==0) continue; if(c==1){ u32 p=e>>14; if(aff[p>>9]|aff[p&511]) continue; } hit[nh++]=b[i]; } }
  u64 best=0; int seen=0; for(int k=0;k<EJS&&nh>0;k++){ int j=rng.below(nh); u64 h=hit[j]; hit[j]=hit[--nh]; if(banned(h)||sfind(h)>=0) continue; int l=1<<20; cover(h,&l); if(l<bl){ bl=l; best=h; seen=1; if(l==0) break; } else if(l==bl&&l<(1<<20)&&rng.below(++seen)==0) best=h; } return best; }
static void drop(int v){ ban[nban++]=val[v]; if(aff[v]==0){ aff[v]=1; detach(); rederive(); } else { for(size_t i=0;i<U.size();i++) if(U[i]==v){ U[i]=U.back(); U.pop_back(); break; } } erase_(v); }
static bool eject(int v,int depth,int extra){ // true if everything is reachable again
  U.clear(); nban=0; drop(v); int lv=0;
  for(;;){ if(U.empty()){ nban=0; ejn[min(lv,7)]++; return true; } if((int)U.size()>UM||lv>=depth) break; int l; u64 x=best_hit(l); if(!x) break; put(x); lv++; if(U.empty()) continue;
    int u=-1,seen=0; for(int s:U) if(kind[s]==3&&covers_all(s)&&rng.below(++seen)==0) u=s; if(u<0) for(int s:U) if(kind[s]==3&&rng.below(++seen)==0) u=s;
    if(u>=0&&nban<14) drop(u); else if(extra>0) extra--; else break; }
  nban=0; return false; }
// ---- covering move: a connected region of helpers is taken out and replaced by a smallest set of one-step results
static u64 covmask(u64 h,const int*ix){ // which members of U become reachable with h
  static Tri t[CAP*5]; int m=triads(h,t); bool hr=false; for(int i=0;i<m&&!hr;i++) hr=!aff[t[i].x]&&!aff[t[i].y]; if(!hr&&h!=1) return 0;
  int got[CAP+8],g=0,ys[2],q=selftri(h,ys); u64 mk=0; auto G=[&](int y){ aff[y]=0; got[g++]=y; mk|=1ull<<ix[y]; };
  for(int i=0;i<m;i++){ int x=t[i].x,y=t[i].y; if(!aff[x]&&aff[y]==1) G(y); else if(aff[x]==1&&!aff[y]) G(x); } for(int i=0;i<q;i++) if(aff[ys[i]]==1) G(ys[i]);
  if(g){ bool ch=true; while(ch&&g<(int)U.size()){ ch=false; for(int s:U) if(aff[s]){ bool ok=false; for(auto&e:adj[s].e) if(!aff[e.x]&&!aff[e.y]){ ok=true; break; }
        if(!ok) for(int i=0;i<m;i++) if((t[i].x==s&&!aff[t[i].y])||(t[i].y==s&&!aff[t[i].x])){ ok=true; break; }
        if(ok){ G(s); ch=true; } } } }
  for(int i=0;i<g;i++) aff[got[i]]=1; return mk; }
struct Cv { u64 v,m; }; static int CVH=400; static u64 cvn[6]={};
static int cover_set(int b,u64*o){ // U -> at most b new numbers; returns how many (0 = none). U.size()<=60
  int ix[CAP]; int nu=U.size(); for(int i=0;i<nu;i++) ix[U[i]]=i; const u64 full=nu==64?~0ull:(1ull<<nu)-1;
  static u64 pb[CAP*5+16]; static u16 cd[CAP*5+16]; static vector<u64> hv; hv.clear(); int off=rng.below(nu);
  for(int w=0;w<nu;w++){ int d=U[(w+off)%nu]; int n=partners(val[d],pb); nprobe+=n; int nc=multi(pb,NG,cd); for(int i=NG;i<n;i++) cd[nc++]=i;
    for(int q=0;q<nc;q++){ int i=cd[q]; u32 e=T1.get(pb[i]); if(!e) continue; if(i<NG) e=(e^(pid(d,psrc[i])<<14))-1; u32 c=e&16383; if(c==0) continue; if(c==1){ u32 p=e>>14; if(aff[p>>9]|aff[p&511]) continue; } if(banned(pb[i])||sfind(pb[i])>=0) continue; hv.push_back(pb[i]); } }
  sort(hv.begin(),hv.end()); hv.erase(unique(hv.begin(),hv.end()),hv.end()); if(hv.empty()) return 0;
  if((int)hv.size()>CVH){ for(int i=0;i<CVH;i++) swap(hv[i],hv[i+rng.below(hv.size()-i)]); hv.resize(CVH); } else for(size_t i=hv.size();i>1;i--) swap(hv[i-1],hv[rng.below(i)]);
  static vector<Cv> C; C.clear(); u64 un=0; for(u64 h:hv){ u64 m=covmask(h,ix); if(m==full){ o[0]=h; return 1; } if(m){ C.push_back({h,m}); un|=m; } }
  if(b<2||C.size()<2||un!=full) return 0; int n=C.size();
  auto rare=[&](u64 need){ int bu=-1,bc=1<<30; for(u64 z=need;z;z&=z-1){ int u=__builtin_ctzll(z),c=0; for(int i=0;i<n;i++) c+=C[i].m>>u&1; if(c<bc){ bc=c; bu=u; } } return bu; };
  int u0=rare(full); for(int i=0;i<n;i++) if(C[i].m>>u0&1) for(int j=0;j<n;j++) if((C[i].m|C[j].m)==full&&i!=j){ o[0]=C[i].v; o[1]=C[j].v; return 2; }
  if(b<3||n<3) return 0;
  for(int i=0;i<n;i++) if(C[i].m>>u0&1){ int u1=rare(full&~C[i].m); for(int j=0;j<n;j++) if(j!=i&&(C[j].m>>u1&1)){ u64 mm=C[i].m|C[j].m; for(int k=0;k<n;k++) if((mm|C[k].m)==full&&k!=i&&k!=j){ o[0]=C[i].v; o[1]=C[j].v; o[2]=C[k].v; return 3; } } }
  return 0; }
struct Ins { char op; u64 a,b,c; };
static bool opof(u64 a,u64 b,u64 c,Ins&r){ if(a<b) swap(a,b); if(a+b==c){ r={'+',a,b,c}; return true; } if(a-b==c){ r={'-',a,b,c}; return true; } if((unsigned __int128)a*b==c){ r={'*',a,b,c}; return true; } if(b&&a%b==0&&a/b==c){ r={'/',a,b,c}; return true; } return false; }
static int schedule(vector<int>&best,double noise,Rng&g){ // backward greedy on witnesses: returns peak
  int n=ord_.size(); static int uses[CAP]; static u8 live[CAP]; memset(uses,0,sizeof uses); memset(live,0,sizeof live);
  for(int s:ord_){ uses[wa[s]]++; if(wb[s]!=wa[s]) uses[wb[s]]++; }
  vector<int> rdy; for(int s:ord_) if(!uses[s]) rdy.push_back(s); static int age[CAP]; memset(age,0,sizeof age); int cur=0,peak=nstart; best.clear();
  for(int k=0;k<n;k++){ int bi=0; double bs=1e9; for(size_t i=0;i<rdy.size();i++){ int s=rdy[i]; int nw=!live[wa[s]]+(wb[s]!=wa[s]&&!live[wb[s]]); double sc=nw-(live[s]?1:0)-0.002*(age[wa[s]]+age[wb[s]])*0-0.0005*age[s]*(live[s]?1:0)+noise*g.u(); if(sc<bs){ bs=sc; bi=i; } }
    int s=rdy[bi]; rdy[bi]=rdy.back(); rdy.pop_back(); // after computing s, live set = cur (incl. s even if unused)
    int occ=cur+(live[s]?0:1); peak=max(peak,occ); if(live[s]){ live[s]=0; cur--; }
    for(int w:{(int)wa[s],(int)wb[s]}){ if(!live[w]){ live[w]=1; cur++; age[w]=k; } if(w==wb[s]&&wa[s]==wb[s]) break; }
    peak=max(peak,cur); uses[wa[s]]--; if(!uses[wa[s]]&&kind[wa[s]]!=1) rdy.push_back(wa[s]); if(wb[s]!=wa[s]){ uses[wb[s]]--; if(!uses[wb[s]]&&kind[wb[s]]!=1) rdy.push_back(wb[s]); }
    best.push_back(s); }
  reverse(best.begin(),best.end()); return peak; }
static u64 startv[64];
static bool emit(const vector<int>&o,vector<array<int,4>>&out){ // assign registers; checks everything
  int n=o.size(); map<int,int> last; for(int i=0;i<n;i++){ last[wa[o[i]]]=i; last[wb[o[i]]]=i; } map<int,int> reg; vector<int> fr; out.clear();
  for(int r=47;r>=nstart;r--) fr.push_back(r); for(int i=0;i<nstart;i++){ int s=sfind(startv[i]); if(reg.count(s)||!last.count(s)) fr.push_back(i); else reg[s]=i; }
  for(int i=0;i<n;i++){ int s=o[i],a=wa[s],b=wb[s]; if(!reg.count(a)||!reg.count(b)) return false; Ins I; int ra=reg[a],rb=reg[b];
    if(val[s]==1&&a==b) I={'/',val[a],val[b],1}; else if(!opof(val[a],val[b],val[s],I)) return false; if(I.a!=val[a]) swap(ra,rb);
    if(last[a]==i){ fr.push_back(reg[a]); reg.erase(a); } if(b!=a&&last[b]==i){ fr.push_back(reg[b]); reg.erase(b); }
    if(fr.empty()) return false; int d=fr.back(); fr.pop_back(); out.push_back({I.op,ra,rb,d}); if(last.count(s)) reg[s]=d; else fr.push_back(d); }
  return true; }
// local search on the order: cost = total number of live values above 48, moves = shift one instruction
static int relax(vector<int>&o,int iters){
  int n=o.size(); static int id[CAP]; static short A[CAP],B[CAP],pos[CAP],lst[CAP],line[CAP]; static vector<short> us[CAP];
  for(int i=0;i<nstart;i++) id[sfind(startv[i])]=i; for(int i=0;i<n;i++) id[o[i]]=nstart+i; int N=nstart+n; vector<int> sl(o); for(int i=0;i<N;i++) us[i].clear();
  for(int i=0;i<n;i++){ int s=sl[i]; A[nstart+i]=id[wa[s]]; B[nstart+i]=id[wb[s]]; us[A[nstart+i]].push_back(nstart+i); if(A[nstart+i]!=B[nstart+i]) us[B[nstart+i]].push_back(nstart+i); line[i]=nstart+i; pos[nstart+i]=i; }
  for(int i=0;i<nstart;i++) pos[i]=-1;
  auto cost=[&]{ static int d[CAP+2]; memset(d,0,sizeof(int)*(n+2)); for(int i=0;i<n;i++){ int v=line[i]; lst[v]=-1; } for(int i=0;i<nstart;i++) lst[i]=-1;
    for(int i=0;i<n;i++){ int v=line[i]; lst[A[v]]=i; lst[B[v]]=i; } int c=0; for(int i=0;i<nstart;i++) if(lst[i]>0){ d[0]++; d[lst[i]]--; }
    int e=0,cur=0; for(int i=0;i<n;i++){ int v=line[i]; if(lst[v]>i){ d[i]++; d[lst[v]]--; } }
    for(int i=0;i<n;i++){ cur+=d[i]; int occ=cur+(lst[line[i]]<0); if(occ>48) e+=occ-48; } (void)c; return e; };
  int c=cost(); double Tq=0.6;
  for(int it=0;it<iters&&c>0;it++){ int p=rng.below(n),v=line[p]; int lo=max(pos[A[v]],pos[B[v]])+1,h=n-1; for(int u:us[v]) h=min(h,pos[u]-1); if(lo>=h) continue; int q=lo+rng.below(h-lo+1); if(rng.below(3)==0) q=rng.below(2)?lo:h; if(q==p) continue;
    auto shift=[&](int a,int b){ short x=line[a]; if(a<b) for(int i=a;i<b;i++){ line[i]=line[i+1]; pos[line[i]]=i; } else for(int i=a;i>b;i--){ line[i]=line[i-1]; pos[line[i]]=i; } line[b]=x; pos[x]=b; };
    shift(p,q); int nc=cost(); if(nc<=c||rng.u()<exp((c-nc)/(Tq*(1-(double)it/iters)+0.05))) c=nc; else shift(q,p); }
  for(int i=0;i<n;i++) o[i]=sl[line[i]-nstart]; return c; }
static int fit(vector<array<int,4>>&out,int tries){ // returns 48 if placed, else 48+smallest overflow found
  int bp=999; vector<int> o,bo; vector<array<int,4>> pr; for(int k=0;k<tries;k++){ int p=schedule(o,k==0?0:0.2+1.0*rng.u(),rng); if(p<bp){ bp=p; bo=o; } if(p<=48&&emit(o,pr)){ out=pr; return 48; } }
  int c=relax(bo,P("relax",6000)); if(c==0&&emit(bo,pr)){ out=pr; return 48; } return 48+max(c,1); }

static bool erase_reach(int s){ aff[s]=1; U.clear(); detach(); return rederive(); }
static void undo_order(const Snap&z){ ord_=z.ord; for(size_t i=0;i<ord_.size();i++){ int s=ord_[i]; aff[s]=0; wa[s]=z.a[i]; wb[s]=z.b[i]; } U.clear(); }

static vector<string> csvrow(const string&l){ vector<string> r; string c; bool q=false; for(size_t i=0;i<l.size();i++){ char x=l[i]; if(q){ if(x=='"'){ if(i+1<l.size()&&l[i+1]=='"'){ c+='"'; i++; } else q=false; } else c+=x; } else if(x=='"') q=true; else if(x==','){ r.push_back(c); c.clear(); } else if(x!='\r') c+=x; } r.push_back(c); return r; }
static vector<u64> nums(const string&s){ vector<u64> r; u64 x=0; bool in=false; for(char c:s){ if(isdigit(c)){ x=x*10+(c-'0'); in=true; } else if(in){ r.push_back(x); x=0; in=false; } } if(in) r.push_back(x); return r; }

// constructor: make v reachable, only ever adding reachable values
static void addreach(u64 v,const set<u64>&TS){ if(sfind(v)>=0) return; int s=insert_(v,TS.count(v)?2:3); U.clear(); U.push_back(s); if(!rederive()){ fprintf(stderr,"addreach %llu\n",(unsigned long long)v); abort(); } }
static void build(u64 v,const set<u64>&TS){
  if(sfind(v)>=0) return; if(v==1||reach1(v)){ addreach(v,TS); return; }
  { static u64 q[CAP*5+16]; int n=partners(v,q); for(int i=0;i<n;i++) if(T1.count(q[i])&&reach1(q[i])){ u64 h=q[i]; addreach(h,TS); addreach(v,TS); return; } }
  u64 x,y; if(two(v,x,y)){ addreach(y,TS); if(reach1(x)) addreach(x,TS); addreach(v,TS); return; }
  u64 bp=0,br=~0ull; for(int i=0;i<hi;i++) if(val[i]) for(int j=0;j<=i;j++) if(val[j]&&val[i]<=LIM/val[j]){ u64 p=val[i]*val[j],r=p>v?p-v:v-p; if(r&&r<br){ br=r; bp=p; } }
  if(bp&&br<v/4){ build(br,TS); addreach(bp,TS); addreach(v,TS); return; }
  build(v/2,TS); if(v&1){ addreach(1,TS); addreach(v-1,TS); } addreach(v,TS); }

int main(int ac,char**av){
  string puz,id,start,outf,extra; double secs=60; u64 seed=1; bool verbose=false;
  for(int i=1;i<ac;i++){ string k=av[i]; if(k=="-v"){ verbose=true; continue; } if(i+1>=ac) break; string v=av[++i]; if(k=="--puzzles") puz=v; else if(k=="--id") id=v; else if(k=="--start") start=v; else if(k=="--extra") extra=v; else if(k=="--secs") secs=stod(v); else if(k=="--seed") seed=stoull(v); else if(k=="--out") outf=v; else prm[k.substr(2)]=stod(v); }
  rng.s=seed*0x9E3779B97F4A7C15ull+77; for(int i=0;i<5;i++) rng.next();
  vector<u64> st,tg; { ifstream f(puz); string l; while(getline(f,l)){ auto r=csvrow(l); if(r[0]==id){ st=nums(r[1]); tg=nums(r[2]); LIM=stoull(r[3]); break; } } } if(st.empty()){ fprintf(stderr,"no puzzle\n"); return 1; }
  double t0=now(); memset(aff,1,sizeof aff); nstart=st.size(); for(int i=0;i<nstart;i++) startv[i]=st[i];
  vector<u64> init; vector<array<int,4>> startprog; // start program
  if(!start.empty()){ ifstream f(start); string s((istreambuf_iterator<char>(f)),{}); u64 r[48]={}; for(int i=0;i<nstart;i++) r[i]=st[i]; size_t p=0; while((p=s.find('"',p))!=string::npos){ char op=s[p+1]; size_t e=s.find(']',p); auto z=nums(s.substr(p+3,e-p-3)); u64 a=r[z[0]],b=r[z[1]],c=op=='+'?a+b:op=='-'?a-b:op=='*'?a*b:a/b; r[z[2]]=c; init.push_back(c); startprog.push_back({op,(int)z[0],(int)z[1],(int)z[2]}); p=e; } }
  size_t est=max<size_t>(init.size()+st.size(),tg.size()*6); T1.init(est>150?13:est>60?12:10);
  T1.inc(1,0); for(u64 v:st) if(sfind(v)<0){ int s=insert_(v,1); aff[s]=0; }
  set<u64> TS(tg.begin(),tg.end());
  auto addR=[&](u64 v){ int k=sfind(v); if(k>=0) return; int s=insert_(v,TS.count(v)?2:3); U.clear(); U.push_back(s); rederive(); };
  if(!init.empty()) for(u64 v:init) addR(v);
  else { double c0=cprobe; cprobe=2e5; for(u64 t:tg) build(t,TS); cprobe=c0; }
  if(!extra.empty()){ ifstream f(extra); int kd; u64 v,x,y; vector<u64> e; while(f>>kd>>v>>x>>y) e.push_back(v); bool ch=true; while(ch){ ch=false; for(u64&v:e) if(v&&(sfind(v)>=0||reach1(v))){ if(sfind(v)<0) addreach(v,TS); v=0; ch=true; } } }
  for(u64 t:tg){ int s=sfind(t); if(s<0||aff[s]){ fprintf(stderr,"start invalid: target missing\n"); return 1; } }
  // ---- search
  int nst=0; for(int i=0;i<hi;i++) nst+=kind[i]==1; auto size=[&]{ return nval-nst; };
  int startn=size(), bset=1<<20, bprog=1<<20; vector<array<int,4>> bout; vector<u64> bestS; u64 it=0; double T0=P("mu0",15),T1_=P("mu1",0.3),pk=P("pk",0.02),pa=P("pa",0.2); MAXHIT=P("hit",24); UM=P("um",40); NROOT=P("nroot",40); cprobe=P("cprobe",60000);
  PCL=P("pcl",0.05); set<u64> S0; for(int h:helpers) S0.insert(val[h]); auto kept=[&]{ int k=0; for(int h:helpers) k+=S0.count(val[h]); return k; }; PSEQ=P("pseq",.7); int k3=P("k3",30); double pcone=P("pcone",0.8); PE=P("pe",2); FWD=P("fwd",8000); NP=P("np",0); TPROBE=P("tprobe",60000); GRIDEV=P("gridev",40); NOV=P("nov",0); N4=P("n4",3); PPR=P("ppr",1); PEU=P("peu",1); HQ=P("hq",1); HQM=P("hqm",1); PEU2=P("peu2",20); PNEAR=P("pnear",16); D3B=P("d3b",0); D3P=P("d3p",3000); PDEEP=P("pdeep",8); u64 stat[16]={}; const double phub=P("phub",.3),huf=P("huf",10); u64 hubn[5]={}; double deep[5]={0,P("d1",.02),P("d2",.05),P("d3",.3),P("d3",.3)}; double up0=P("up0",0.3),up1=P("up1",0.001),upp=up0; u64 ktry[8]={},kok[8]={}; double lastp=t0,T=T0,bf=0; const double mb0=P("mb",10)+1e-9, mb1=P("mb1",.02); double mb=mb0,paccb=0,pbb=P("pbb",.1); if(mb0>1e-6&&pbb>0) { int per=P("bper",12); find_bases(tg,per,P("blo",8),P("bhi",21)); if(P("wp",.5)>0) rank_pairs(tg,per,P("wp",.5)); } if(pool.empty()) pbb=0; else if(verbose) fprintf(stderr,"cEXBASES %zu found in %.2fs\n",pool.size(),now()-t0); const double qf=P("qf",0)+1e-12, muq=P("muq",.1), pcv=P("pcv",.05), pej=P("pej",.05), phs=P("phs",.1),uph0=P("uph0",.02),uph1=P("uph1",.001); double uph=uph0; u64 hs[8]={}; u64 conesIt=~0ull; auto chg=[&]{ return nadd; }; auto acc=[&]{ return T*(1-pk-pa-phs-pej-pcv)/(pa*max<size_t>(1,helpers.size())); }; double pacc1=acc(); const double pmul=P("pmul",.5),mm0=P("mm0",10),mm1=P("mm1",.05); double mm=mm0,paccm=0; static Tri tt[CAP*5]; u64 fitfail=0; int fitn=1<<20; double tfit=0;
  int lastfit=1<<20; u64 lastfitit=0;
  double melt=P("melt",0); const int meltn=melt*startn;
  auto record=[&]{ if(melt>0) return; int n=size(); if(n<bset) bset=n; if(n<bprog&&(n<lastfit||it-lastfitit>P("fitgap",3000))){ lastfit=n; lastfitit=it; double a=now(); vector<array<int,4>> o; int p=fit(o,P("fit",20)); tfit+=now()-a; if(p<=48){ bprog=n; bout=o; bestS.clear(); for(int s:ord_) bestS.push_back(val[s]); lastfit=1<<20; } else { fitfail++; fitn=p; } } };
  if(prm.count("selftest")){ // recall: remove a private chain, no value banned, so the removed one is a valid repair
    map<int,array<int,6>> R; int reps=P("selftest",5); for(int rep=0;rep<reps;rep++) for(size_t q=0;q<ord_.size();q++){ int t=ord_[q]; static int us[CAP]; memset(us,0,sizeof us); for(int s:ord_){ us[wa[s]]++; if(wb[s]!=wa[s]) us[wb[s]]++; }
      if(kind[t]==3&&us[t]!=1) continue; int cur[16],nr=0,k=0; int qq[20],qn=0; qq[qn++]=t; bool big=false; for(int i=0;i<qn;i++){ int s=qq[i]; for(int c=0;c<2;c++){ int w=c?wb[s]:wa[s]; if(c&&w==wa[s]) break; if(kind[w]==3&&--us[w]==0){ if(nr>=8){ big=true; break; } cur[nr++]=w; qq[qn++]=w; } } } if(big||!nr) continue; (void)k;
      static Snap z; save(z); for(int i=0;i<nr;i++) aff[cur[i]]=1; U.clear(); detach(); rederive(); { size_t j=0; for(size_t i=0;i<U.size();i++){ bool d=false; for(int k=0;k<nr;k++) d|=U[i]==cur[k]; if(!d) U[j++]=U[i]; } U.resize(j); }
      auto&a=R[nr]; a[0]++; if(U.empty()){ a[1]++; undo_order(z); for(int i=0;i<nr;i++) aff[cur[i]]=0; continue; }
      // really take the chain out, so that nothing of it is left in the tables
      static Snap2 z2; for(int i=0;i<nr;i++) aff[cur[i]]=0; undo_order(z); save2(z2); for(int i=0;i<nr;i++) aff[cur[i]]=1; U.clear(); detach(); rederive(); { size_t j=0; for(size_t i=0;i<U.size();i++){ bool d=false; for(int k=0;k<nr;k++) d|=U[i]==cur[k]; if(!d) U[j++]=U[i]; } U.resize(j); } for(int i=0;i<nr;i++) erase_(cur[i]);
      u64 o[12]; gridAge=1<<30; if(close1()) a[2]++; else { int rt=-1,c=0; vector<int> rs; for(int s:U) if(covers_all(s)) rs.push_back(s); for(int s:rs) if(!c){ c=chain(val[s],nr,o); rt=s; } if(rt<0) a[4]++; else if(c) a[c<nr?2:3]++; else if(nr==2&&rep==0){ fprintf(stderr,"missed 2-chain: %llu with",(unsigned long long)val[rt]); for(size_t i=0;i<z2.v.size();i++) if(sfind(z2.v[i])<0) fprintf(stderr," %llu=(%llu,%llu)",(unsigned long long)z2.v[i],(unsigned long long)z2.a[i],(unsigned long long)z2.b[i]); fprintf(stderr,"\n"); } }
      U.clear(); restore2(z2); }
    for(auto&k:R) printf("chain %d: tried %d redundant %d shorter %d same %d noroot %d missed %d\n",k.first,k.second[0],k.second[1],k.second[2],k.second[3],k.second[4],k.second[0]-k.second[1]-k.second[2]-k.second[3]-k.second[4]); return 0; }
  if(melt==0) record();
  if(!startprog.empty()&&(int)startprog.size()<bprog){ bprog=startprog.size(); bout=startprog; }
  BW=P("bw",3); const double pexp=P("pexp",1), pdiv=P("pdiv",.5), pn1=P("pn1",.1), bf0=P("bf",0), bf1=P("bf1",bf0), eju=P("eju",1), tb0=P("tb",0); auto ntri=[&](u64 h){ static Tri t[CAP*5]; return triads(h,t); }; const double phk=P("phk",1); vector<int> tslot; const int EJD=P("ejd",4); EJS=P("ejs",8); u64 ej[8]={},cvs[4][8]={}; const double cv3=P("cv3",.4),cv4=P("cv4",.2),cvu=P("cvu",1); CVH=P("cvh",400); for(int i=0;i<hi;i++) if(kind[i]==2) tslot.push_back(i); u64 ex[4]={}; static u32 seenAt[1<<16]; const u32 age=P("age",500);
  auto exploit=[&](u64 h){ u32&w=seenAt[(h*MUL)>>48]; if(w&&(u32)nadd-w<age) return; w=(u32)nadd|1; Tick tk(C_EXP); int s=sfind(h); if(s<0) return; cones(); hub_score(h,0,s); ex[0]++; if(huse.empty()) return; static vector<pair<int,u64>> c; c.clear(); for(auto&u:huse) c.push_back({-u.g,val[u.t]}); sort(c.begin(),c.end());
    for(auto&u:c){ int t=sfind(u.second); if(t<0||aff[t]) continue; ex[1]++; int d=rebuild_with(t,h); if(d<0){ ex[2]++; ex[3]-=d; } } };
  for(;;it++){
    if((it&255)==0){ if(T1.sparse()) tab_resize(T1.lb-1); double t=now(); double f=(t-t0)/secs; if(f>=1) break; if(melt>0){ if(size()>=meltn){ melt=0; t0=t; f=0; secs=P("qsecs",secs); } else { T=5; upp=0.7; pacc1=acc(); continue; } } { const double g=min(1.0,f/(1-qf)); T=T0*pow(T1_/T0,g); mm=mm0*pow(mm1/mm0,g); if(f>1-qf){ double e=(f-1+qf)/qf; T*=pow(muq/T1_,e); mm*=pow(muq/T1_,e); } f=T1_<T0?log(T0/T)/log(T0/min(muq,T1_)):f; } pacc1=acc()/(1-pmul+1e-9); bf=bf0*pow((bf1+1e-9)/(bf0+1e-9),f); { mb=mb0*pow(mb1/mb0,f); paccb=mb*(1-pk-pa-phs-pej-pcv)/(pa*pbb*max<size_t>(1,helpers.size())+1e-9); pacc1/=1-pbb+1e-9; } paccm=(1/(1-pbb+1e-9))*mm*(1-pk-pa-phs-pej-pcv)/(pa*pmul*max<size_t>(1,helpers.size())+1e-9); upp=up0*pow(up1/up0,f); uph=uph0*pow(uph1/uph0,f); if(verbose&&t-lastp>secs/20){ lastp=t; size_t tr=0; for(int i=0;i<hi;i++) tr+=adj[i].e.size(); fprintf(stderr,"%6.1fs mu%.2f up%.3f kept %d it %llu set %d best %d prog %d | mul %llu rem %llu swap %llu add %llu K %llu/%llu k-1 %llu k+ %llu probes %.0fM adds %.2fM lb %d hit/cl %.1f cov/cl %.2f ok %.3f tK %.1f tri %zu ff %llu(%d) tfit %.1f\n",t-t0,T,upp,kept(),(unsigned long long)it,size(),bset,bprog,(unsigned long long)stat[7],(unsigned long long)stat[0],(unsigned long long)stat[1],(unsigned long long)stat[2],(unsigned long long)stat[4],(unsigned long long)stat[3],(unsigned long long)stat[5],(unsigned long long)stat[6],nprobe/1e6,nadd/1e6,T1.lb,(double)nhit/ncl,(double)ncov/ncl,(double)ncs/ncl,tK,tr/3,(unsigned long long)fitfail,fitn,tfit); } }
    if(verbose){ static u64 l0=0,d0=0; static int s0=0; if(it>0){ u64 a=__rdtsc(); Mv&m=mv[mvk]; m.t+=a-l0; m.n++; m.d+=ndist-d0; int z=size()-s0; if(z<0) m.dn-=z; else m.up+=z; m.c+=nins0!=nins; } l0=__rdtsc(); d0=ndist; s0=size(); nins0=nins; mvk=0; }
    if(helpers.empty()) break; double r=rng.u();
    if(r<pk){ struct Tm{ double a=now(); ~Tm(){ tK+=now()-a; } } tm; // K move
      int R=2+(rng.below(100)<(u32)k3); bool cone=rng.u()<pcone, hub=false; Tick tk(cone?C_CONE:C_CLUST); static Snap z; save(z); u64 rem[8]; int nr=0; int v=helpers[rng.below(helpers.size())]; int cur[8]; if(!cone) cur[nr++]=v; else { // private chain of one member
        if(conesIt!=chg()){ cones(); conesIt=chg(); } int t=ord_[rng.below(ord_.size())]; if(rng.u()>=pn1){ int g=0; while(g<20&&cs[t]+(kind[t]==3&&dom[t]<0)<2){ t=ord_[rng.below(ord_.size())]; g++; } } static int us[CAP]; memset(us,0,sizeof us); for(int s:ord_){ us[wa[s]]++; if(wb[s]!=wa[s]) us[wb[s]]++; }
        if(kind[t]==3&&us[t]!=1){ cur[nr++]=t; hub=us[t]>1; }
        if(!hub&&rng.u()<phub){ for(int k=0;k<20&&!hub;k++){ int h=helpers[rng.below(helpers.size())]; if(us[h]>1){ t=h; nr=0; cur[nr++]=t; hub=true; } } }
        int q[16],qn=0; q[qn++]=t; for(int i=0;i<qn&&nr<6;i++){ int s=q[i]; for(int c=0;c<2;c++){ int w=c?wb[s]:wa[s]; if(c&&w==wa[s]) break; if(kind[w]==3&&--us[w]==0&&nr<6&&qn<15){ cur[nr++]=w; q[qn++]=w; } } }
        if(nr==0||(hub&&rng.u()>=phk)) continue; }
      for(int g=0;!cone&&g<12&&nr<R;g++){ auto&a=adj[cur[rng.below(nr)]].e; if(a.empty()) break; auto e=a[rng.below(a.size())]; int w=rng.below(2)?e.x:e.y; if(kind[w]!=3) continue; bool dup=false; for(int i=0;i<nr;i++) dup|=cur[i]==w; if(!dup) cur[nr++]=w; }
      for(int i=0;i<nr;i++) aff[cur[i]]=1; U.clear(); detach(); rederive(); stat[3]++;
      { size_t j=0; for(size_t i=0;i<U.size();i++){ bool d=false; for(int k=0;k<nr;k++) d|=U[i]==cur[k]; if(!d) U[j++]=U[i]; } U.resize(j); }
      // cur members may have been re-derived by rederive? they are not in U, so no.
      if((int)U.size()>UM){ undo_order(z); continue; }
      for(int i=0;i<nr;i++){ rem[i]=val[cur[i]]; ban[i]=rem[i]; } nban=nr; const double uu=hub?upp*huf:upp; int bud=nr; while(bud<nr+3&&rng.u()<uu) bud++; if(hub) hubn[0]++; ktry[min(nr,7)]++; mvk=hub?8:min(nr,6);
      if(U.empty()){ for(int i=0;i<nr;i++) erase_(cur[i]); nban=0; stat[4]++; stat[5]++; record(); continue; }
      { int rt=-1,seen=0; for(int s:U) if(covers_all(s)&&rng.below(++seen)==0) rt=s;
        if(rt>=0){ struct KT{ int n; u64 a=__rdtsc(); ~KT(){ Kt[n]+=(__rdtsc()-a)/2.1e9; } } kt{nr}; for(int i=0;i<nr;i++) aff[cur[i]]=2; u64 o[12]; int c=0; u64 h=close1(); if(h){ o[0]=h; c=1; } else if(rng.u()<deep[min(nr,4)]) c=chain(val[rt],bud,o);
          if(c&&bf>0){ double d=0; for(int i=0;i<nr;i++) d-=F(val[cur[i]])-1; for(int i=0;i<c&&i<nr;i++) d+=F(o[i]); if(d<0&&rng.u()>=exp(bf*d)) c=0; }
          if(c&&tb0>0){ int d=0; for(int i=0;i<c;i++) d+=ntri(o[i]); for(int i=0;i<nr;i++) d-=adj[cur[i]].e.size(); if(c>1) d+=c-1; if(c>=nr&&d<0&&rng.u()>=exp(tb0*d)) c=0; }
          nban=0; if(!c){ for(int i=0;i<nr;i++) aff[cur[i]]=0; undo_order(z); continue; }
          for(int i=0;i<nr;i++) erase_(cur[i]); newslots.clear(); for(int i=0;i<c;i++) if(sfind(o[i])<0) put(o[i]); if(!U.empty()){ fprintf(stderr,"chain inconsistent\n"); abort(); }
          kok[min(nr,7)]++; stat[4]++; int d=(int)newslots.size()-nr; Kn[nr][max(0,min(4,d+2))]++; if(d<0) stat[5]++; else if(d>0) stat[6]++; record(); continue; } nban=0; } for(int i=0;i<nr;i++) erase_(cur[i]); newslots.clear();
      if(solve(bud)){ kok[min(nr,7)]++; stat[4]++; { int z=(int)newslots.size()-nr; if(hub) hubn[1+max(0,min(3,z+1))]++; if(z<0) stat[5]++; else if(z>0) stat[6]++; } nban=0; record(); }
      else { nban=0; for(int s:newslots) erase_(s); // slots of re-inserted values may differ: remap
        int mp[CAP]; for(int i=0;i<CAP;i++) mp[i]=i; for(int i=nr-1;i>=0;i--){ int s=insert_(rem[i],3); mp[cur[i]]=s; }
        ord_.clear(); for(size_t i=0;i<z.ord.size();i++){ int s=mp[z.ord[i]]; ord_.push_back(s); wa[s]=mp[z.a[i]]; wb[s]=mp[z.b[i]]; aff[s]=0; } U.clear(); }
      continue; }
    if(r<pk+phs){ Tick tk(C_HUB); mvk=9; if(++gridAge>(u64)GRIDEV*20) grid_build(); if(conesIt!=chg()){ cones(); conesIt=chg(); }
      u64 h=0; u32 eh=0; const bool dv=rng.u()<pdiv; for(int t=0;t<4&&!h;t++){ u64 x; if(dv){ u64 m=val[rng.below(3)?tslot[rng.below(tslot.size())]:ord_[rng.below(ord_.size())]]; if(rng.below(3)==0&&!ord_.empty()){ u64 q=val[ord_[rng.below(ord_.size())]]; m=rng.below(2)?m+q:m>q?m-q:q-m; if(m<4||m>LIM) continue; } const auto&D=divs(m); if(D.empty()) continue; x=D[rng.below(D.size())]; if(rng.below(2)) x=m/x; } else x=gv[rng.below(gv.size())]; if(sfind(x)>=0) continue; u32 e=T1.get(x); if(e&&reachE(e,x)){ h=x; eh=e; } } if(!h) continue; hs[0]++;
      int sc=hub_score(h,eh); int lim=rng.u()<uph?1:0; if(sc>=1||sc>lim) continue; hs[1]++; static Snap2 z2; save2(z2); static vector<Use> hu; hu=huse; for(auto&u:hu) u.t=u.t; static vector<u64> tv; tv.clear(); sort(hu.begin(),hu.end(),[](const Use&a,const Use&b){ return a.g>b.g; }); for(auto&u:hu) tv.push_back(val[u.t]);
      int n0=size(); newslots.clear(); put(h); for(u64 v:tv){ int t=sfind(v); if(t>=0&&!aff[t]) rebuild_with(t,h); } int d=size()-n0; if(d>lim){ restore2(z2); hs[2]++; } else { hs[4+max(-1,min(1,d))]++; if(d<0) record(); } continue; }
    if(r<pk+phs+pa+pcv&&r>=pk+phs+pa){ Tick tk(C_COV); mvk=7; static Snap z; int R=2+(rng.u()<cv3)+(rng.u()<cv4), cur[6],nr=0; cur[nr++]=helpers[rng.below(helpers.size())];
      for(int g=0;g<12&&nr<R;g++){ int c=cur[rng.below(nr)], w=-1; int kd=rng.below(3); if(kd==0) w=rng.below(2)?wa[c]:wb[c]; else if(kd==1){ int seen=0; for(int s:ord_) if((wa[s]==c||wb[s]==c)&&kind[s]==3&&rng.below(++seen)==0) w=s; } else { int seen=0; for(int s:ord_) if(wa[s]==c||wb[s]==c){ int o=wa[s]==c?wb[s]:wa[s]; if(kind[o]==3&&rng.below(++seen)==0) w=o; } }
        if(w<0||kind[w]!=3) continue; bool dup=false; for(int i=0;i<nr;i++) dup|=cur[i]==w; if(!dup) cur[nr++]=w; }
      save(z); for(int i=0;i<nr;i++) aff[cur[i]]=1; U.clear(); detach(); rederive(); { size_t j=0; for(size_t i=0;i<U.size();i++){ bool d=false; for(int k=0;k<nr;k++) d|=U[i]==cur[k]; if(!d) U[j++]=U[i]; } U.resize(j); } for(int i=0;i<nr;i++) aff[cur[i]]=2;
      if((int)U.size()>UM||(int)U.size()>60){ for(int i=0;i<nr;i++) aff[cur[i]]=0; undo_order(z); continue; }
      cvs[0][nr]++; if(U.empty()){ for(int i=0;i<nr;i++) erase_(cur[i]); record(); cvs[1][nr]++; continue; }
      for(int i=0;i<nr;i++) ban[i]=val[cur[i]]; nban=nr; int b=min(3,nr+(rng.u()<upp*cvu)); u64 o[4]; int c=cover_set(b,o); nban=0;
      if(!c){ for(int i=0;i<nr;i++) aff[cur[i]]=0; undo_order(z); continue; }
      for(int i=0;i<nr;i++) erase_(cur[i]); newslots.clear(); for(int i=0;i<c;i++) put(o[i]); if(!U.empty()){ fprintf(stderr,"cover inconsistent\n"); abort(); } cvs[c<nr?1:c==nr?2:3][nr]++; if(c<nr) record(); continue; }
    if(r<pk+phs+pa+pcv+pej){ Tick tk(C_EJ); if(r<pk+phs+pa) goto add; mvk=11; ej[0]++; static Snap2 z3; save2(z3); int n0=size(); newslots.clear(); int lim=rng.u()<upp*eju?1:0; int v=helpers[rng.below(helpers.size())]; auto ef=[&]{ double e=0; if(bf>0) for(int i=0;i<hi;i++) if(val[i]) e+=fld[qb(val[i])]-1; return e/2; }; const double e0=ef(); bool ok=eject(v,EJD,lim); int d=size()-n0; if(ok&&d>=0&&d<=lim&&bf>0){ double q=ef()-e0; if(q<0&&rng.u()>=exp(bf*q)) ok=false; } if(!ok||d>lim){ U.clear(); restore2(z3); } else { ej[2+max(-1,min(1,d))]++; if(d<0) record(); } continue; }
    if(0){ add: Tick tk(C_ADD); mvk=10; if(!pool.empty()&&rng.u()<pbb){ // a likely hidden base as a spare, with one helper if needed
        if(rng.u()<paccb&&nval<CAP-20){ u64 x=pick_base(); if(sfind(x)>=0) continue; pstat[0]++; u64 h=0; if(!reach1(x)&&!closeV(x,h)) continue; if(h&&h==x) continue; if(h) put(h); put(x); if(!U.empty()){ fprintf(stderr,"base inconsistent\n"); abort(); } pstat[1]++; if(rng.u()<pexp) exploit(x); if(size()<bprog) record(); } continue; } if(rng.u()<pmul){ // useful spare: a second derivation for a random member
        if(rng.u()<paccm&&nval<CAP-20){ int a=ord_[rng.below(ord_.size())]; static u64 b[CAP*5+16]; static u16 cd[CAP*5+16]; int n=partners(val[a],b); nprobe+=n; int c=multi(b,NG,cd); for(int i=NG;i<n;i++) cd[c++]=i;
          for(int t=0;t<12&&c>0;t++){ int j=rng.below(c),i=cd[j]; cd[j]=cd[--c]; u32 e=T1.get(b[i]); if(!e) continue; if(i<NG) e=(e^(pid(a,psrc[i])<<14))-1; if((e&16383)==0||sfind(b[i])>=0) continue; if((e&16383)==1&&!reachE(e,b[i])) continue;
            int s=insert_(b[i],3); U.clear(); U.push_back(s); if(!rederive()){ erase_(s); U.clear(); } else stat[7]++; break; } } continue; }
      if(rng.u()<pacc1&&nval<CAP-20){ int a=ord_[rng.below(ord_.size())]; static u64 b[CAP*5+16]; int n=partners(val[a],b); u64 h=b[rng.below(n)]; if(sfind(h)<0){ int s=insert_(h,3); U.clear(); U.push_back(s); rederive(); if(!U.empty()) { erase_(s); U.clear(); } else { stat[2]++; nins++; u8&c=vz(h); if(!c) ndist++; if(c<255) c++; } } } continue; }
    // remove one helper, close with at most one
    Tick tk(C_SWAP);
    int v=helpers[rng.below(helpers.size())]; aff[v]=2; static vector<int> old; static vector<u16> oa,ob; old=ord_; oa.resize(old.size()); ob.resize(old.size());
    U.clear(); // cheap dependents pass
    size_t j=0,no=old.size(); int first=-1; for(size_t i=0;i<no;i++){ int s=old[i]; if(s==v){ if(first<0) first=i; continue; } if(aff[wa[s]]|aff[wb[s]]){ aff[s]=1; oa[U.size()]=wa[s]; ob[U.size()]=wb[s]; U.push_back(s); } else ord_[j++]=s; } ord_.resize(j);
    static vector<int> dep; dep=U; bool ok=rederive(); u64 h=0; if(!ok&&(int)U.size()<=UM){ ban[0]=val[v]; nban=1; h=close1(); nban=0; if(h&&bf>0){ double d=F(h)-F(val[v])+1; if(abs(qb(h)-qb(val[v]))<BW*BPB) d-=1-abs(qb(h)-qb(val[v]))/(BW*BPB+1); if(d<0&&rng.u()>=exp(bf*d)) h=0; } if(h&&tb0>0){ int d=ntri(h)-(int)adj[v].e.size(); if(d<0&&rng.u()>=exp(tb0*d)) h=0; } }
    if(ok){ erase_(v); stat[0]++; record(); }
    else if(h){ erase_(v); put(h); if(!U.empty()){ fprintf(stderr,"close1 inconsistent\n"); abort(); } stat[1]++; if(rng.u()<pexp) exploit(h); if(size()<bprog) record(); }
    else { ord_=old; aff[v]=0; for(size_t i=0;i<dep.size();i++){ int s=dep[i]; aff[s]=0; wa[s]=oa[i]; wb[s]=ob[i]; } U.clear(); }
  }
  if(verbose){ fprintf(stderr,"cEXEUCLID forward %llu inverse %llu two-level %llu\n",(unsigned long long)neu[0],(unsigned long long)neu[1],(unsigned long long)neu[2]); fprintf(stderr,"cEXHUBQ credited %llu used %llu\n",(unsigned long long)hqn[0],(unsigned long long)hqn[1]); fprintf(stderr,"cEXBASES tried %llu added %llu\n",(unsigned long long)pstat[0],(unsigned long long)pstat[1]); fprintf(stderr,"cEXPROD both1 %llu tied %llu deep %llu near %llu factored %llu\n",(unsigned long long)npr[0],(unsigned long long)npr[1],(unsigned long long)npr[2],(unsigned long long)npr[3],(unsigned long long)nfac); { const char*nm[]={"swap","n1","n2","n3","n4","n5","n6+","cover","multi-user","hub-score","spare","eject"}; for(int i=0;i<12;i++) if(mv[i].n) fprintf(stderr,"mv %-10s time %5.1f%% n %8llu ok %7llu | distinct %6llu = %6.2f/ms | up %5llu down %5llu\n",nm[i],mv[i].t/2.1e9/secs*100,(unsigned long long)mv[i].n,(unsigned long long)mv[i].c,(unsigned long long)mv[i].d,mv[i].d/(mv[i].t/2.1e6),(unsigned long long)mv[i].up,(unsigned long long)mv[i].dn); } for(int i=2;i<=4;i++) fprintf(stderr,"cEXCOVER %d out: tries %llu less %llu same %llu more %llu\n",i,(unsigned long long)cvs[0][i],(unsigned long long)cvs[1][i],(unsigned long long)cvs[2][i],(unsigned long long)cvs[3][i]); fprintf(stderr,"cEXEJECT tries %llu -1:%llu 0:%llu +1:%llu | by length %llu %llu %llu %llu %llu %llu\n",(unsigned long long)ej[0],(unsigned long long)ej[1],(unsigned long long)ej[2],(unsigned long long)ej[3],(unsigned long long)ejn[0],(unsigned long long)ejn[1],(unsigned long long)ejn[2],(unsigned long long)ejn[3],(unsigned long long)ejn[4],(unsigned long long)ejn[5]); fprintf(stderr,"cEXPLOIT scored %llu tries %llu ok %llu saved %llu\n",(unsigned long long)ex[0],(unsigned long long)ex[1],(unsigned long long)ex[2],(unsigned long long)ex[3]); fprintf(stderr,"cone size try/ok:"); for(int i=1;i<8;i++) fprintf(stderr," %d:%llu/%llu",i,(unsigned long long)ktry[i],(unsigned long long)kok[i]); fprintf(stderr,"\n"); double tot=0; for(int i=0;i<5;i++) tot+=clk[i].t; for(int i=0;i<C_N;i++) fprintf(stderr,"cone-time %-8s %5.1f%% n %9llu  %7.2f us\n",cname[i],100*clk[i].t/tot,(unsigned long long)clk[i].n,clk[i].t/2100.0/max<u64>(1,clk[i].n)); for(int i=1;i<8;i++) if(Kt[i]>0) fprintf(stderr,"cone n=%d time %6.2fs  -2:%llu -1:%llu 0:%llu +1:%llu +2:%llu\n",i,Kt[i],(unsigned long long)Kn[i][0],(unsigned long long)Kn[i][1],(unsigned long long)Kn[i][2],(unsigned long long)Kn[i][3],(unsigned long long)Kn[i][4]); fprintf(stderr,"cINSERTED %llu distinct %llu\n",(unsigned long long)nins,(unsigned long long)ndist); fprintf(stderr,"cHUB score %llu promising %llu failed %llu | -1:%llu 0:%llu +1:%llu\n",(unsigned long long)hs[0],(unsigned long long)hs[1],(unsigned long long)hs[2],(unsigned long long)hs[3],(unsigned long long)hs[4],(unsigned long long)hs[5]); fprintf(stderr,"cHUB multi-root tries %llu  <0:%llu 0:%llu +1:%llu +2:%llu\n",(unsigned long long)hubn[0],(unsigned long long)hubn[1],(unsigned long long)hubn[2],(unsigned long long)hubn[3],(unsigned long long)hubn[4]); fprintf(stderr,"chain2 %.0f peel %.0f two %.0f(fwd %.0f) | triple %.0f ok %.0f (n1 %llu n2 %llu n3 %llu n4 %llu) | chain3 %.0f ok %.0f | chain4+ %.0f ok %.0f\n",ntry[2],nsol[2],nsol[3],nsol[6],ntry[7],nsol[7],(unsigned long long)Tn[1],(unsigned long long)Tn[2],(unsigned long long)Tn[3],(unsigned long long)Tn[4],ntry[4],nsol[4],ntry[5],nsol[5]); }
  if(prm.count("dump")){ FILE*f=fopen((outf+".set").c_str(),"w"); for(int s:ord_) fprintf(f,"%d %llu %llu %llu\n",kind[s],(unsigned long long)val[s],(unsigned long long)val[wa[s]],(unsigned long long)val[wb[s]]); fclose(f); }
  if(bout.empty()){ printf("{\"id\":\"%s\",\"len\":null,\"set\":%d,\"start\":%d,\"adds\":%llu}\n",id.c_str(),bset,startn,(unsigned long long)nadd); if(!outf.empty()){ ofstream f(outf); f<<"null"; } return 0; }
  ostringstream os; os<<"["; for(size_t i=0;i<bout.size();i++){ auto&a=bout[i]; if(i) os<<","; os<<"[\""<<(char)a[0]<<"\","<<a[1]<<","<<a[2]<<","<<a[3]<<"]"; } os<<"]"; if(!outf.empty()){ ofstream f(outf); f<<os.str(); }
  printf("{\"id\":\"%s\",\"len\":%d,\"set\":%d,\"start\":%d,\"it\":%llu,\"adds\":%llu,\"probes\":%.0f,\"T\":%.1f}\n",id.c_str(),bprog,bset,startn,(unsigned long long)it,(unsigned long long)nadd,(double)nprobe,now()-t0);
}

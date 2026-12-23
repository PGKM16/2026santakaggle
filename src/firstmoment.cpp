// First-moment estimator: expected number of non-redundant programs of length L that hit n i.i.d. uniform targets.
//
// Counts value-DAGs (not instruction orders) by sequential Monte Carlo over instruction sequences:
//  * a DAG is counted through its lexicographically smallest register-valid order under random node keys. We only require
//    that no single instruction can be moved earlier (register-valid) to a smaller-key slot, so with a register cap this is
//    an UPPER bound on the number of DAGs (exact without cap) -> thresholds are lower bounds.
//  * proposals are twisted by an exact DP over (steps left, live values, targets left); the estimate of Z is unbiased.
//  * real = 1: true integer arithmetic with value limit, exact division, target range. real = 0: every op valid (compare
//    with bounds/counting.py).
//  * assoc = 1: the re-associations of a private a+-b+-c or a*b*c chain are counted once (weight 1/3 per link).
// usage: firstmoment L n s R real assoc N seed limit lo hi start...   prints log2 E[#programs]
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
typedef long double ld; typedef long long ll; typedef __int128 LL;
#ifndef ML
#define ML 330   // max live values; build with -DML=52 for the 48-register case (smaller particles)
#endif
static const int MT=330;
struct Live{ ll v; short born,last,id; char kind,uses,aux; };   // kind 0 start,1 additive,2 multiplicative,3 other
struct Part{ int m,r; unsigned used; ll tv[34]; Live a[ML]; float key[MT]; short occ[MT]; ll hist[MT];
#ifdef DUMPDAG
 short px[MT],py[MT]; char tg[MT],opc[MT];
#endif
};
static thread_local uint64_t rs[4];
static inline uint64_t rotl(uint64_t x,int k){return x<<k|x>>(64-k);}
static inline uint64_t rn(){uint64_t r=rotl(rs[1]*5,7)*9,t=rs[1]<<17;rs[2]^=rs[0];rs[3]^=rs[1];rs[1]^=rs[2];rs[0]^=rs[3];rs[2]^=t;rs[3]=rotl(rs[3],45);return r;}
static inline double U(){return (rn()>>11)*0x1p-53;}
static inline int ri(int n){return (int)(((unsigned __int128)rn()*n)>>64);}
int L,n,s,R,realA,assoc; int STRAT=0; ll binw=1; vector<ld> H; int Mx;
static inline ld& h(int k,int m,int r){return H[((size_t)k*(Mx+2)+m)*(n+1)+r];}
static double Bx=1; static vector<ld> ph; static vector<double> rho; // pilot-tuned proposal: phi(m)=(m+2)^-Bx, rho[t]=P(value in target range)
static inline ld phi(int m){return ph[m];}
int main(int c,char**v){
  L=atoi(v[1]);n=atoi(v[2]);s=atoi(v[3]);R=atoi(v[4]);realA=atoi(v[5]);assoc=atoi(v[6]);int N=atoi(v[7]);uint64_t sd=atoll(v[8]);
  ll limit=atoll(v[9]),lo=atoll(v[10]),hi=atoll(v[11]);vector<ll> S;for(int i=12;i<c;i++)S.push_back(atoll(v[i]));
  if(realA&&(int)S.size()!=s){fprintf(stderr,"starts\n");return 1;} if(!realA)S.assign(s,1);
  uint64_t sd0=sd;
  #pragma omp parallel
  { uint64_t sd=sd0*1000003+omp_get_thread_num();
  for(int i=0;i<4;i++){sd+=0x9e3779b97f4a7c15ull;uint64_t z=sd;z=(z^z>>30)*0xbf58476d1ce4e5b9ull;z=(z^z>>27)*0x94d049bb133111ebull;rs[i]=z^z>>31;} }
  STRAT=getenv("STRAT")?atoi(getenv("STRAT")):0; Mx=min(R,L+s); ph.resize(Mx+3); rho.assign(L+2,1.0); if(getenv("BX"))Bx=atof(getenv("BX")); int Nmain=N,pilots=realA?3:1; if(getenv("PILOTS"))pilots=atoi(getenv("PILOTS"));
  for(int pass=0;pass<=pilots;pass++){ bool pilot=pass<pilots; N=pilot?min(Nmain,4000):Nmain;
  for(int m=0;m<Mx+3;m++)ph[m]=powl(m+2,-Bx);
  H.assign((size_t)(L+1)*(Mx+2)*(n+1),0); h(0,0,0)=1; int kt=0; vector<double> rn1(L+2,0),rn2(L+2,0); bool dead=false;
  // N(k,m1,r): completions after operands died (m1 live), adding the new node
  auto nn=[&](int k,int m1,int r,ld*o){ // aux, target live, target dead
    o[0]=o[1]=o[2]=0; if(m1+1>Mx)return (ld)0; o[0]=h(k-1,m1+1,r); if(r>0){ld fr=rho[L-k+1]*(STRAT==1?(ld)r/n:1); o[1]=fr*h(k-1,m1+1,r-1);o[2]=fr*h(k-1,m1,r-1);} return o[0]+o[1]+o[2];};
  ld o[3];
  for(int k=1;k<=L;k++)for(int m=0;m<=Mx;m++)for(int r=0;r<=n;r++){
    ld a0=nn(k,m,r,o),a1=m>=1?nn(k,m-1,r,o):0,a2=m>=2?nn(k,m-2,r,o):0;
    ld t=2.0L*m*(m-1)*(a0+2*a1+a2)+2.0L*m*(a0+a1)+a0; h(k,m,r)=t*phi(m);
  }
  ld init=0;vector<ld> w0; for(int mask=0;mask<1<<s;mask++){int m=__builtin_popcount(mask);ld x=m<=Mx?h(L,m,n):0;init+=x;w0.push_back(init);}
  if(init==0){printf("-inf\n");return 0;}
  vector<Part> A(N),B(N); vector<double> w(N,1.0); ld logZ=log2l(init);
  binw=(hi-lo)/n; if(STRAT&&n>32){fprintf(stderr,"n>32\n");return 1;}
  for(auto&p:A){p.used=0;ld u=U()*init;int mask=lower_bound(w0.begin(),w0.end(),u)-w0.begin();p.m=0;p.r=n;for(int i=0;i<s;i++)if(mask>>i&1)p.a[p.m++]={S[i],0,0,(short)(-1-i),0,0,0};p.occ[0]=s;}
  double lx=0; 
  for(int t=1;t<=L;t++){
    int k=L-t+1; double sw=0,sw2=0;
    double r1=0,r2=0;
    #pragma omp parallel for schedule(static) reduction(+:sw,sw2,r1,r2) private(o)
    for(int q=0;q<N;q++){ if(w[q]==0)continue; Part&p=A[q]; int m=p.m;
      ld a0=nn(k,m,p.r,o),a1=m>=1?nn(k,m-1,p.r,o):0,a2=m>=2?nn(k,m-2,p.r,o):0;
      ld P2=2.0L*m*(m-1)*(a0+2*a1+a2),P1=2.0L*m*(a0+a1),P0=a0,T=P2+P1+P0;
      if(T==0){w[q]=0;continue;}
      const int J=4; int ok=0; int x=-1,y=-1,dx=0,dy=0,op=0; ll val=0;
      for(int j=0;j<J;j++){ ld u=U()*T; int X=-1,Y=-1,DX=0,DY=0,O; ll V=0; bool good=true;
        if(u<P2){X=ri(m);Y=ri(m-1);if(Y>=X)Y++;O=ri(4); ld z=U()*(a0+2*a1+a2); if(z<a0){} else if(z<a0+a1)DX=1; else if(z<a0+2*a1)DY=1; else DX=DY=1;
          if(realA){ll a=p.a[X].v,b=p.a[Y].v; if(O==0){V=a+b;good=V<=limit;} else if(O==1){V=llabs(a-b);good=V>0;} else if(O==2){LL z2=(LL)a*b;good=z2<=limit;V=(ll)z2;} else {if(a<b)swap(a,b);good=a%b==0;V=good?a/b:0;}}
        } else if(u<P2+P1){X=ri(m);O=4+ri(2);DX=U()*(a0+a1)>=a0; if(realA){ll a=p.a[X].v; if(O==4){V=2*a;good=V<=limit;} else {LL z2=(LL)a*a;good=z2<=limit;V=(ll)z2;}}}
        else {O=6;V=1;}
        if(realA&&good){for(int i=0;i<m&&good;i++)if(p.a[i].v==V)good=false; for(int i=1;i<t&&good;i++)if(p.hist[i]==V)good=false;}
        if(good){ok++; if(ri(ok)==0){x=X;y=Y;dx=DX;dy=DY;op=O;val=V;}}
      }
      if(!ok){w[q]=0;continue;}
      double inc=(double)ok/J/(double)phi(m);
      int kind=op==0||op==1||op==4?1:op==2||op==5?2:3;
      if(assoc){ if(x>=0&&y>=0&&kind<3){ if(dx&&p.a[x].uses==0&&p.a[x].aux&&p.a[x].kind==kind)inc/=3; if(dy&&p.a[y].uses==0&&p.a[y].aux&&p.a[y].kind==kind)inc/=3; } }
      // new node type
      int d=dx+dy,m1=m-d; ld tot=nn(k,m1,p.r,o); bool inr=!realA||(val>=lo&&val<hi); bool inr0=inr; int bin=-1; if(STRAT==2&&inr){ ll g=(hi-lo)/((ll)n*n); for(int j=0;j<n-p.r;j++) if(llabs(p.tv[j]-val)<g){inr=false;break;} }
      if(STRAT==1&&inr){bin=(int)min((ll)n-1,(val-lo)/binw); if(p.used>>bin&1)inr=false;} int ty; r1+=w[q]; if(STRAT==2?inr:inr0)r2+=w[q];
      ld rr=rho[t]*(STRAT==1?(ld)p.r/n:1); if(inr){ tot=o[0]+(o[1]+o[2])/rr; ld u=U()*tot; ld full=nn(k,m1,p.r,o); inc*=(double)(tot/full); o[1]/=rr;o[2]/=rr; ty=u<o[0]?0:u<o[0]+o[1]?1:2;} else {ty=0;inc*=(double)(o[0]/tot);}
      if(o[ty]==0){w[q]=0;continue;}
      // canonical-order condition: window of slots the instruction could have been moved to
      int tau=0; if(x>=0)tau=max(tau,(int)p.a[x].born); if(y>=0)tau=max(tau,(int)p.a[y].born);
      float M=0; for(int i=t-1;i>tau;i--){ // live after step i once the new instruction sits before i
        int lv=p.occ[i]; int add=(ty!=2)-(dx&&p.a[x].last<i)-(dy&&p.a[y].last<i);
        // moved instruction's own write slot: live before i (occ[i-1] without dead-on-arrival) approximated from above
        int own=p.occ[i-1]+1-(dx&&p.a[x].last<i)-(dy&&p.a[y].last<i);
        if(lv+add>R||own>R)break; M=max(M,p.key[i]); }
      inc*=1-M; if(inc<=0){w[q]=0;continue;}
      p.key[t]=M+(1-M)*(float)U(); p.hist[t]=val;
      #ifdef DUMPDAG
      p.px[t]=x>=0?p.a[x].id:0;p.py[t]=y>=0?p.a[y].id:p.px[t];p.tg[t]=ty>0;p.opc[t]=op;
      #endif
      if(x>=0){p.a[x].uses=1;p.a[x].last=t;} if(y>=0){p.a[y].uses=1;p.a[y].last=t;}
      if(dx&&dy){int a=max(x,y),b=min(x,y);p.a[a]=p.a[--p.m];p.a[b]=p.a[--p.m];} else if(dx)p.a[x]=p.a[--p.m]; else if(dy)p.a[y]=p.a[--p.m];
      p.occ[t]=p.m+1; if(ty!=2)p.a[p.m++]={val,(short)t,(short)t,(short)t,(char)kind,0,(char)(ty==0)}; if(ty){p.tv[n-p.r]=val; p.r--; if(bin>=0)p.used|=1u<<bin;}
      w[q]*=inc; sw+=w[q]; sw2+=w[q]*w[q];
    }
    rn1[t]=r1;rn2[t]=r2;
    if(sw==0){ if(pilot){dead=true;break;} printf("-inf dead at %d\n",t);return 0;}
    if(sw*sw/sw2<N*0.5||t==L){ logZ+=log2l(sw/N); vector<int> src(N); double u=U()*sw/N,cum=0;int j=0; for(int q=0;q<N;q++){cum+=w[q];while(j<N&&u<cum){src[j++]=q;u+=sw/N;}} while(j<N){src[j]=src[j-1];j++;}
      #pragma omp parallel for schedule(static)
      for(int j=0;j<N;j++){Part&d=B[j];Part&z=A[src[j]];d.m=z.m;d.r=z.r;d.used=z.used;memcpy(d.tv,z.tv,sizeof(z.tv));memcpy(d.a,z.a,sizeof(Live)*z.m);memcpy(d.key,z.key,4*(t+1));memcpy(d.occ,z.occ,2*(t+1));memcpy(d.hist,z.hist,8*(t+1));
        #ifdef DUMPDAG
        memcpy(d.px,z.px,2*(t+1));memcpy(d.py,z.py,2*(t+1));memcpy(d.tg,z.tg,t+1);memcpy(d.opc,z.opc,t+1);
        #endif
      } swap(A,B); fill(w.begin(),w.end(),1.0);}
    else { /* keep weights, normalise lazily */ double f=sw/N; logZ+=log2l(f); for(auto&z:w)z/=f; }
  }
  if(pilot){ (void)dead;(void)kt; for(int t=1;t<=L;t++){double x=0,y=0;for(int i=max(1,t-4);i<=min(L,t+4);i++){x+=rn1[i];y+=rn2[i];} if(x>0)rho[t]=min(1.0,max(1e-3,y/x));}
    if(getenv("VERB")){fprintf(stderr,"Bx %.2f rho",Bx);for(int t=1;t<=L;t+=10)fprintf(stderr," %.2f",rho[t]);fprintf(stderr,"\n");} continue; }
  ld lg=STRAT==2?lgammal(n+1)/logl(2)-n*log2l((ld)(hi-lo))+(n-1.0L)/n/logl(2):STRAT==1?-n*log2l((ld)binw):lgammal(n+1)/logl(2)-(realA?n*log2l((ld)(hi-lo)):0);
  (void)lx; 
  // statistics of surviving programs: mean occupancy and first target step are printed for diagnosis
  double mo=0;int mx=0;for(auto&p:A){int z=0;for(int i=1;i<=L;i++){mo+=p.occ[i];z=max(z,(int)p.occ[i]);}mx+=z;}
  printf("%.3Lf  meanlive %.1f peak %.1f\n",logZ+lg,mo/N/L,(double)mx/N);
  #ifdef DUMPDAG
  for(int z=0;z<40;z++){auto&p=A[(long)z*N/40];printf("DAG");for(int t=1;t<=L;t++)printf(" %d,%d,%d,%d,%lld",p.px[t],p.py[t],p.tg[t],(int)p.opc[t],p.hist[t]);printf("\n");}
  #endif
  }
}

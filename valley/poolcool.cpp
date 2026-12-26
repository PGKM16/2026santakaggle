// Annealing inside a finite universe U: the values of many solutions plus one-step values that occur in at least M triads with them.
// State = subset of U that is derivable from the starting values; add/remove with fugacity z, cooled from s=sh to s=sl spares. Registers ignored.
// stdin: limit | nS starts | nT targets | nP pool values.   args: M CAP SECS_PER_COOL COOLS SEED SH SL    out: "S len v v v ..." per cooling, stderr: info
#include <bits/stdc++.h>
using namespace std; typedef unsigned long long u64; typedef unsigned u32; typedef long long ll;
struct Rng{u64 s;u64 n(){s^=s<<13;s^=s>>7;s^=s<<17;return s;}double u(){return (n()>>11)*0x1p-53;}u32 b(u32 k){return ((n()>>32)*k)>>32;}};
int main(int c,char**v){
  int M=atoi(v[1]);size_t CAP=atol(v[2]);double secs=atof(v[3]);int cools=atoi(v[4]);Rng r{(u64)atol(v[5])*0x9E3779B97F4A7C15ull+1};double SH=atof(v[6]),SL=atof(v[7]);for(int i=0;i<9;i++)r.n();
  u64 L;int nS,nT,nP;cin>>L>>nS;vector<u64>S(nS);for(auto&x:S)cin>>x;cin>>nT;vector<u64>T(nT);for(auto&x:T)cin>>x;cin>>nP;vector<u64>Q(nP);for(auto&x:Q)cin>>x;
  set<u64>b(S.begin(),S.end());vector<u64>U(S);for(auto x:T)if(b.insert(x).second)U.push_back(x);nT=U.size()-nS;for(auto x:Q)if(b.insert(x).second)U.push_back(x);size_t n0=U.size();
  if(M>0){ // enrichment: count triads
    vector<u64>W;W.reserve(n0*n0*2);
    for(size_t i=0;i<n0;i++)for(size_t j=0;j<=i;j++){u64 x=max(U[i],U[j]),y=min(U[i],U[j]);if(x+y<=L)W.push_back(x+y);if(x>y)W.push_back(x-y);if(y>1){if(y<=L/x)W.push_back(x*y);if(x%y==0)W.push_back(x/y);}}
    sort(W.begin(),W.end());vector<pair<int,u64>>C;for(size_t i=0;i<W.size();){size_t j=i;while(j<W.size()&&W[j]==W[i])j++;if((int)(j-i)>=M&&!b.count(W[i]))C.push_back({(int)(j-i),W[i]});i=j;}
    sort(C.rbegin(),C.rend());fprintf(stderr,"one-step values %zu, with %d+ triads %zu\n",W.size(),M,C.size());for(size_t i=0;i<C.size()&&i<CAP;i++)U.push_back(C[i].second);}
  int N=U.size();unordered_map<u64,int>ix;ix.reserve(N*2);for(int i=0;i<N;i++)ix[U[i]]=i;
  // triads a+b=c, a*b=c inside U -> recipes (res; x,y)
  vector<array<int,3>>R;vector<pair<u64,int>>O;for(int i=0;i<N;i++)O.push_back({U[i],i});sort(O.begin(),O.end());
  {unordered_set<u64>seen;auto add=[&](int z,int a,int b2){if(z<nS||z==a||z==b2)return;if(a>b2)swap(a,b2);u64 h=((u64)z<<40)|((u64)a<<20)|b2;if(seen.insert(h).second)R.push_back({z,a,b2});};
   for(int i=0;i<N;i++){u64 y=O[i].first;for(int j=i;j<N;j++){u64 x=O[j].first;if(x+y>L)break;auto it=ix.find(x+y);if(it!=ix.end()){int z=it->second,a=O[i].second,b2=O[j].second;add(z,a,b2);add(a,z,b2);add(b2,z,a);}}
     if(y>1)for(int j=i;j<N;j++){u64 x=O[j].first;if(x>L/y)break;auto it=ix.find(x*y);if(it!=ix.end()){int z=it->second,a=O[i].second,b2=O[j].second;add(z,a,b2);add(a,z,b2);add(b2,z,a);}}
     else for(int j=0;j<N;j++)add(O[i].second,O[j].second,O[j].second);}}
  int m=R.size();fprintf(stderr,"universe %d (pool %zu), recipes %d\n",N,n0,m);
  vector<int>rs(N+1),us(N+1);for(auto&q:R){rs[q[0]+1]++;us[q[1]+1]++;if(q[2]!=q[1])us[q[2]+1]++;}for(int i=0;i<N;i++){rs[i+1]+=rs[i];us[i+1]+=us[i];}
  vector<int>ri(m),ui(us[N]);{auto p=rs,q=us;for(int i=0;i<m;i++){ri[p[R[i][0]]++]=i;ui[q[R[i][1]]++]=i;if(R[i][2]!=R[i][1])ui[q[R[i][2]]++]=i;}}
  vector<char>in(N),af(N);vector<int>en(N),der(N,-1),pos(N,-1),A,al,H;
  auto put=[&](int x){in[x]=1;for(int k=us[x];k<us[x+1];k++){auto&q=R[ui[k]];if(in[q[1]]&&in[q[2]])en[q[0]]++;}};
  auto del=[&](int x){for(int k=us[x];k<us[x+1];k++){auto&q=R[ui[k]];if(in[q[1]]&&in[q[2]])en[q[0]]--;}in[x]=0;};
  auto anyRec=[&](int x,bool a){for(int k=rs[x];k<rs[x+1];k++){auto&q=R[ri[k]];if(in[q[1]]&&in[q[2]]&&!(a&&(af[q[1]]||af[q[2]])))return ri[k];}return -1;};
  vector<int>best0;
  // members list with derived order: dependents found by scanning uses whose der contains x
  vector<pair<int,int>>nd;
  auto tryDel=[&](int x)->bool{A.clear();A.push_back(x);af[x]=1;nd.clear();
    for(size_t h=0;h<A.size();h++){int y=A[h];for(int k=us[y];k<us[y+1];k++){int q=ui[k],z=R[q][0];if(in[z]&&der[z]==q&&!af[z]){if(en[z]==1&&(z<nS+nT||0)){for(int a:A)af[a]=0;return false;}af[z]=1;A.push_back(z);}}}
    int left=A.size()-1;bool ch=true;while(left&&ch){ch=false;for(size_t h=1;h<A.size();h++){int z=A[h];if(!af[z])continue;int q=anyRec(z,true);if(q>=0){af[z]=0;nd.push_back({z,q});left--;ch=true;}}}
    for(int a:A)af[a]=0;if(left)return false;for(auto&p:nd)der[p.first]=p.second;return true;};
  int gb=1e9;
  for(int cc=0;cc<cools;cc++){
    fill(in.begin(),in.end(),0);fill(en.begin(),en.end(),0);fill(der.begin(),der.end(),-1);fill(pos.begin(),pos.end(),-1);H.clear();for(int i=0;i<nS;i++)put(i);
    // start: whole pool closure
    {bool ch=true;while(ch){ch=false;for(int i=nS;i<(int)n0;i++)if(!in[i]&&en[i]>0){der[i]=anyRec(i,false);put(i);if(i>=nS+nT){pos[i]=H.size();H.push_back(i);}ch=true;}}}
    for(int i=nS;i<nS+nT;i++)if(!in[i]){fprintf(stderr,"target not derivable\n");return 1;}
    auto t0=chrono::steady_clock::now();ll it=0,ac=0;double f=0,z=0;int K=N-nS-nT;double lr=log(SL/SH);double enab=2000;int mn=1e9;vector<int>ms;
    for(;;it++){if((it&1023)==0){f=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/secs;if(f>=1)break;
        if((it&65535)==0){ll e=0;for(int i=nS+nT;i<N;i++)e+=!in[i]&&en[i]>0;enab=max<double>(e,1);}z=SH*exp(lr*f)/enab;}
      double w=z*K;
      if(r.n()>>63){int x=nS+nT+r.b(K);if(in[x]||!en[x])continue;if(w<H.size()+1&&r.u()*(H.size()+1)>=w)continue;int cnt=r.b(en[x]);int q=-1;for(int k=rs[x];k<rs[x+1];k++){auto&t=R[ri[k]];if(in[t[1]]&&in[t[2]]&&cnt--==0){q=ri[k];break;}}der[x]=q;put(x);pos[x]=H.size();H.push_back(x);ac++;}
      else{if(H.empty())continue;int x=H[r.b(H.size())];if(w>H.size()&&r.u()*w>=H.size())continue;if(!tryDel(x))continue;del(x);int p=pos[x];H[p]=H.back();pos[H[p]]=p;H.pop_back();pos[x]=-1;ac++;}
      if((int)H.size()<mn){mn=H.size();if(f>.5)ms=H;}}
    // prune
    {bool ch=true;while(ch){ch=false;for(size_t i=0;i<H.size();i++){int x=H[i];if(tryDel(x)){del(x);H[i]=H.back();pos[H[i]]=i;H.pop_back();pos[x]=-1;ch=true;i--;}}}}
    if(H.size()<=ms.size()||ms.empty())ms=H;int len=ms.size()+nT,out=0;for(int x:ms)out+=x>=(int)n0;gb=min(gb,len);
    printf("S %d %d",len,out);for(int i=nS;i<nS+nT;i++)printf(" %llu",U[i]);for(int x:ms)printf(" %llu",U[x]);puts("");fflush(stdout);
    fprintf(stderr,"cool %d len %d (outside pool %d) steps %.1fM acc %.2f\n",cc,len,out,it/1e6,ac/(double)it);
  }
}

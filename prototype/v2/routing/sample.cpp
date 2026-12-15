#include "core_embed.hpp"
#include "runtime.hpp"
#include <random>
struct Case{v2::Goal g;v2::Status expected;};
struct Sample{
 Store s;
 std::vector<Case> cases;
};
Sample graph(unsigned family,unsigned n,std::mt19937& rng){
 Sample data;std::set<Triple> all;
 auto add=[&](U p,U a,U b){all.emplace(p,a,b);};
 // Distinct graph families: sparse random, outgoing hubs, incoming hubs,
 // chains with shortcuts; held-out family 4 is layered.
 for(U i=1;i<=n;++i)for(U j=1;j<=n;++j){
  if(i==j)continue;
  unsigned chance=0;
  switch(family){
   case 0:chance=3;break;
   case 1:chance=i%11==0?25:1;break;
   case 2:chance=j%11==0?25:1;break;
   case 3:chance=j==i+1?85:(j>i?2:0);break;
   default:chance=(i-1)/8+1==(j-1)/8?18:0;break;
  }
  if(rng()%100<chance)add(279,i,j);
 }
 for(U i=1;i<=12;++i){
  U k=1+rng()%5;
  for(U j=0;j<k;++j)add(31,1000+i,1+rng()%n);
 }
 auto src=data.s.mem.source("synthetic:portfolio");
 std::vector<std::vector<bool>> reach(n+1,std::vector<bool>(n+1));
 for(auto t:all){
  auto [p,x,y]=t;data.s.mem.add({{data.s.intern(t),1},src,0,inf,1,inf,true});
  if(p==279)reach[x][y]=true;
 }
 // Independent matrix transitive closure; no search traces or labels reach runtime policy.
 for(U k=1;k<=n;++k)for(U i=1;i<=n;++i)for(U j=1;j<=n;++j)
  if(reach[i][k]&&reach[k][j])reach[i][j]=true;
 for(unsigned i=0;i<120;++i){
  U p=i%2?31:279,x=p==31?1001+rng()%12:1+rng()%n,y=1+rng()%(n+4);
  bool ok=false;
  if(y<=n){
   if(p==279)ok=reach[x][y];
   else for(U k=1;k<=n;++k)if(all.contains({31,x,k})&&(k==y||reach[k][y])){ok=true;break;}
  }
  data.cases.push_back({{{p,x,y},1,0,1,1000000},ok?v2::Status::supported:v2::Status::unknown});
 }
 return data;
}
struct Stats{
 uint64_t units=0,correct=0,budget=0,supported=0,unknown=0,back=0;
 std::vector<long long> ns;
};
int main(int argc,char** argv){
 try{
  req(argc>=2,"mode");std::string mode=argv[1];
  req((mode=="traces"&&argc==2)||(mode=="eval"&&argc==3),"args");
  auto policy=mode=="eval"?hybrid::load(argv[2]):hybrid::Handle(nullptr,ii_policy_free);
  const bool training=mode=="traces";
  std::mt19937 rng(training?2026121501u:2026121502u);
  const unsigned n=training?48:64;
  std::array<std::array<Stats,4>,2> stat{};
  std::array<std::array<Stats,4>,2> novel{};
  uint64_t traces=0,direct=0,queries=0;
  for(unsigned i=0;i<40;++i){
   unsigned family=i%(training?4:5);
   auto s=graph(family,n,rng);v2::Engine e(s.s);
   for(auto c:s.cases){
    auto [p,x,y]=c.g.t;
    auto f=e.edges(e.out,p,x).size(),b=e.edges(e.in,279,y).size();
    ++queries;
    auto a=e.solve(c.g,false),r=e.solve(c.g,false,hybrid::reverse);
    req(a.status==c.expected&&r.status==c.expected,"full oracle mismatch");
    if(a.method=="direct"){++direct;req(r.method=="direct","direct parity");}
    if(training){
     if(a.method!="direct"){
      std::cout<<p<<' '<<f<<' '<<b<<' '<<a.used<<' '<<r.used<<'\n';++traces;
     }
     continue;
    }
    for(unsigned bi=0;bi<2;++bi){
     c.g.budget=bi?64:1000000;
     for(unsigned k=0;k<4;++k){
      auto t=Clock::now();
      auto z=k==0?e.solve(c.g,false):k==1?e.solve(c.g,false,hybrid::reverse):k==2?e.solve(c.g,true):e.solve(c.g,false,hybrid::learned,policy.get());
      auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();
      req(z.used<=c.g.budget&&(z.status==c.expected||(bi&&z.status==v2::Status::budget)),"eval mismatch/budget");
      auto put=[&](Stats& v){
       v.units+=z.used;v.correct+=z.status==c.expected;v.budget+=z.status==v2::Status::budget;
       v.supported+=z.status==v2::Status::supported;v.unknown+=z.status==v2::Status::unknown;
       v.back+=z.method=="backward";v.ns.push_back(ns);
      };
      put(stat[bi][k]);if(family==4)put(novel[bi][k]);
     }
    }
   }
  }
  if(training){std::cerr<<"training_queries="<<queries<<" direct_skipped="<<direct<<" paired_traces="<<traces<<'\n';return 0;}
  auto print=[&](const char* split,auto& stats){
   const char* names[]={"forward","backward","degree","learned"};
   for(unsigned bi=0;bi<2;++bi)for(unsigned k=0;k<4;++k){
    auto& s=stats[bi][k];std::sort(s.ns.begin(),s.ns.end());
    std::cout<<split<<" budget="<<(bi?64:1000000)<<" method="<<names[k]<<" cases="<<s.ns.size()
      <<" correct="<<s.correct<<" supported="<<s.supported<<" unknown="<<s.unknown<<" budget_refusals="<<s.budget
      <<" units="<<s.units<<" backward_completed="<<s.back<<" p50_p95_p99_ns="<<s.ns[s.ns.size()/2]<<'/'<<s.ns[s.ns.size()*95/100]<<'/'<<s.ns[s.ns.size()*99/100]<<'\n';
   }
  };
  print("test",stat);print("unseen_family",novel);
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

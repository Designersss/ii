// R10.5 bounded synthetic capacity test, existing Store and snapshot unchanged.
#include "retention_frozen.hpp"
#include <random>
long long ns(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
Triple fact(U i){return {31,1000000000u+i,2000000000u+i};}
int main(int argc,char** argv){try{
 req(argc==5,"mode count seed snapshot");std::string mode=argv[1];U n=number(argv[2]),seed=number(argv[3]);req(n<=100000,"bounded scale");
 if(mode=="write"){
  Store s;auto t=Clock::now();auto a=s.mem.source("synthetic:scale-A"),b=s.mem.source("synthetic:scale-B");
  for(U i=0;i<n;i++){auto id=s.intern(fact(i));auto r=s.mem.add({{id,1},a,2,8,3,inf,true});s.mem.add({{id,1},b,4,10,5,inf,false});s.mem.retract(r,7);}
  auto build=ns(t);t=Clock::now();savefile(s,argv[4]);std::cout<<"triples="<<n<<" evidence="<<s.mem.records.size()<<" build_ns="<<build<<" write_ns="<<ns(t)<<'\n';
 }else if(mode=="read"){
  auto t=Clock::now();auto s=readfile(argv[4]);auto reload=ns(t);
  req(s.triples.size()==n&&s.mem.records.size()==2ull*n&&s.mem.sources.size()==2,"counts");req(s.mem.sources[0].locator=="synthetic:scale-A"&&s.mem.sources[1].locator=="synthetic:scale-B","source identity");
  for(U i=0;i<n;i++){req(s.triples[i]==fact(i)&&s.ids.at(fact(i))==i+1,"triple identity");auto p=s.mem.records[2*i],q=s.mem.records[2*i+1];req(p.key==Key{i+1,1}&&p.source==0&&p.begin==2&&p.end==8&&p.known==3&&p.withdrawn==7&&p.positive,"positive record");req(q.key==Key{i+1,1}&&q.source==1&&q.begin==4&&q.end==10&&q.known==5&&q.withdrawn==inf&&!q.positive,"negative record");}
  std::mt19937 rng(seed);std::vector<long long> samples;size_t witnesses=0;std::array<size_t,4> count{};
  for(U j=0;j<20000;j++){U i=rng()%n,v=rng()%12,a=rng()%12,sc=1+U(rng()%2);auto t0=Clock::now();auto answer=s.query(fact(i),sc,v,a);samples.push_back(ns(t0));bool p=sc==1&&a>=3&&a<7&&v>=2&&v<8, neg=sc==1&&a>=5&&v>=4&&v<10;req(unsigned(answer.state())==unsigned(p)+2*unsigned(neg),"status");
   req(answer.pos==(p?std::vector<U>{2*i}:std::vector<U>{})&&answer.neg==(neg?std::vector<U>{2*i+1}:std::vector<U>{}),"proof IDs");witnesses+=answer.pos.size()+answer.neg.size();++count[unsigned(answer.state())];
  }
  std::sort(samples.begin(),samples.end());std::cout<<"triples="<<n<<" evidence="<<s.mem.records.size()<<" reload_ns="<<reload<<" identity=PASS queries=20000 witnesses="<<witnesses<<" states="<<count[0]<<'/'<<count[1]<<'/'<<count[2]<<'/'<<count[3]<<" p50_p95_p99_ns="<<samples[10000]<<'/'<<samples[19000]<<'/'<<samples[19800]<<'\n';
 }else throw std::runtime_error("mode");
 return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

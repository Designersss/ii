#include "store_embed.hpp"
#include <queue>
#include <unordered_set>
#include <filesystem>
struct Edge{Triple triple;U witness;};
struct Result{std::string status,method;std::vector<Edge> proof;std::vector<U> negative;};
struct Engine{
 const Store& store;
 std::map<std::pair<U,U>,std::vector<Triple>> adjacency;
 explicit Engine(const Store& s):store(s){
  for(auto t:s.triples){auto [p,x,y]=t;(void)y;adjacency[{p,x}].push_back(t);}
 }
 Result ask(Triple goal,U scope_id,U valid,U asof,size_t budget=10000)const{
  auto direct=store.query(goal,scope_id,valid,asof);
  if(direct.state()==State::Conflict)return {"conflict","direct",{{goal,direct.pos.front()}},direct.neg};
  if(direct.state()==State::Supported)return {"supported","direct",{{goal,direct.pos.front()}},{}};
  auto [p,x,y]=goal;
  if(p!=31&&p!=279)return {"unsupported","none",{},{}};
  using Path=std::vector<Edge>;
  std::queue<std::pair<U,Path>> q;
  std::set<U> seen;
  size_t examined=0;
  auto visit=[&](U pred,U from,const Path& prior)->std::optional<Path>{
   auto it=adjacency.find({pred,from});
   if(it==adjacency.end())return {};
   for(auto t:it->second){
    if(examined>=budget)throw std::length_error("budget");
    ++examined;
    auto a=store.query(t,scope_id,valid,asof);
    if(a.state()!=State::Supported)continue;
    auto target=std::get<2>(t);auto path=prior;path.push_back({t,a.pos.front()});
    if(target==y)return path;
    if(seen.insert(target).second)q.emplace(target,std::move(path));
   }
   return {};
  };
  auto finish=[&](Path path){return Result{direct.state()==State::Refuted?"conflict":"supported","closure",std::move(path),direct.neg};};
  try{
   if(auto r=visit(p,x,{}))return finish(*r);
   while(!q.empty()){
    auto [node,path]=std::move(q.front());q.pop();
    if(auto r=visit(279,node,path))return finish(*r);
   }
  }catch(const std::length_error&){return {"budget","closure",{},direct.neg};}
  if(direct.state()==State::Refuted)return {"refuted","direct",{},direct.neg};
  return {"unknown","closure",{},{}};
 }
 bool verify(Triple goal,U sc,U v,U a,const Result& z)const{
  auto [p,x,y]=goal;
  for(U id:z.negative)if(!store.mem.verifies(store.key(goal,sc),v,a,id,false))return false;
  auto direct=store.query(goal,sc,v,a);
  if(z.status=="refuted")return direct.state()==State::Refuted&&!z.negative.empty()&&z.proof.empty();
  if(z.status=="unknown"||z.status=="budget"||z.status=="unsupported")return z.proof.empty();
  if(z.proof.empty())return false;
  if(z.status=="supported"&&!direct.neg.empty())return false;
  if(z.status=="conflict"&&direct.neg.empty())return false;
  U cur=x;
  for(size_t i=0;i<z.proof.size();++i){
   const auto& e=z.proof[i];auto [r,s,t]=e.triple;
   auto key=store.key(e.triple,sc);
   if(r!=(i?279:p)||s!=cur||!store.mem.verifies(key,v,a,e.witness,true))return false;
   if(z.method=="closure"&&store.mem.query(key,v,a).state()!=State::Supported)return false;
   cur=t;
  }
  return cur==y&&(z.method!="direct"||z.proof.size()==1)
    &&(z.status=="supported"?z.negative.empty():z.status=="conflict"&&!z.negative.empty());
 }
 void print(Triple t,U sc,U v,U a,size_t budget)const{
  auto z=ask(t,sc,v,a,budget);req(verify(t,sc,v,a,z),"proof invalid");
  std::cout<<z.status<<'\t'<<z.method;
  for(auto& e:z.proof){auto [p,x,y]=e.triple;auto& r=store.mem.records.at(e.witness);
   std::cout<<"\t+"<<p<<':'<<x<<':'<<y<<'@'<<e.witness<<'@'<<store.mem.sources.at(r.source).locator;}
  for(auto id:z.negative)std::cout<<"\t-"<<id<<'@'<<store.mem.sources.at(store.mem.records.at(id).source).locator;
  std::cout<<'\n';
 }
};
void prototype_controls(){
 Store s;auto src=s.mem.source("synthetic:control");
 auto add=[&](Triple t,bool positive=true,U scope=1,U known=1){
  return s.mem.add({{s.intern(t),scope},src,0,inf,known,inf,positive});
 };
 add({31,1,2});auto edge=add({279,2,3});add({279,3,4});add({279,4,2});add({31,4,5});
 add({31,1,4},false,1,3);
 Engine e(s);
 auto a=e.ask({31,1,4},1,0,2);req(a.status=="supported"&&a.proof.size()==3&&e.verify({31,1,4},1,0,2,a),"three edges");
 auto b=e.ask({31,1,4},1,0,3);req(b.status=="conflict"&&e.verify({31,1,4},1,0,3,b),"conflict");
 req(e.ask({31,1,5},1,0,2).status=="unknown","no chained P31");
 req(e.ask({279,2,4},1,0,2).status=="supported","subclass");
 req(e.ask({31,1,4},2,0,2).status=="unknown","scope");
 req(e.ask({31,1,4},1,0,0).status=="unknown","asof");
 req(e.ask({31,1,4},1,0,2,1).status=="budget","budget");
 req(e.ask({31,1,2},1,0,2).method=="direct","direct");
 s.mem.retract(edge,4);
 req(!e.verify({31,1,4},1,0,4,a),"stale proof");
 req(e.ask({31,1,4},1,0,4).status=="refuted","negative");
 req(e.verify({31,1,4},1,0,2,a),"historical");
 req(e.ask({31,1,999},1,0,2).status=="unknown","cycles");
 std::cerr<<"controls=12 PASS\n";
}
int main(int argc,char** argv){
 try{
  req(argc>=2,"usage: ii import projection snapshot | ii query snapshot | ii control");
  std::string mode=argv[1];
  if(mode=="control"){prototype_controls();return 0;}
  if(mode=="import"&&argc==4){
   std::ifstream in(argv[2]);req(bool(in),"input");auto s=imported(in);
   std::string tmp=std::string(argv[3])+".stage";savefile(s,tmp.c_str());std::filesystem::rename(tmp,argv[3]);
   std::cout<<"imported "<<s.triples.size()<<" triples "<<s.mem.records.size()<<" evidence\n";return 0;
  }
  req(mode=="query"&&argc==3,"mode");
  auto s=readfile(argv[2]);Engine e(s);
  std::string line;
  while(std::getline(std::cin,line)){
   std::istringstream in(line);std::string op,extra;
   if(!(in>>op))continue;
   if(op=="stats"){std::cout<<"triples="<<s.triples.size()<<" evidence="<<s.mem.records.size()<<" sources="<<s.mem.sources.size()<<'\n';continue;}
   if(op=="exit")break;
   U p,x,y,sc,v,a;size_t budget;
   if(op!="ask"||!(in>>p>>x>>y>>sc>>v>>a>>budget)||in>>extra||!x||!y||!sc||v==inf||a==inf||budget>100000){
    std::cout<<"invalid\n";continue;
   }
   e.print({p,x,y},sc,v,a,budget);
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

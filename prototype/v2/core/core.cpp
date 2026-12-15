#include "store_embed.hpp"
#include <queue>
#include <charconv>
#include <optional>
#include <limits>
#include <filesystem>
namespace v2 {
enum class Status { supported,refuted,conflict,unknown,budget,unsupported,invalid };
const char* name(Status s){
 switch(s){
 case Status::supported:return "supported";case Status::refuted:return "refuted";
 case Status::conflict:return "conflict";case Status::unknown:return "unknown";
 case Status::budget:return "budget";case Status::unsupported:return "unsupported";
 default:return "invalid";
 }
}
struct Limit{};
struct Meter {
 size_t limit,used=0;
 void take(size_t n=1){if(n>limit-used)throw Limit{};used+=n;}
};
struct Goal{Triple t;U sc,v,a;size_t budget;};
struct Edge{Triple t;U id;};
struct Result{Status status;std::string method;std::vector<Edge> path;std::vector<U> neg;size_t used=0;};
using Index=std::map<std::pair<U,U>,std::vector<Triple>>;
struct Engine {
 const Store& store;
 Index out,in;
 explicit Engine(const Store& s):store(s){
  for(auto t:s.triples){auto [p,x,y]=t;out[{p,x}].push_back(t);in[{p,y}].push_back(t);}
 }
 static const std::vector<Triple>& edges(const Index& idx,U p,U x){
  static const std::vector<Triple> empty;
  auto it=idx.find({p,x});return it==idx.end()?empty:it->second;
 }
 Answer lookup(const Goal& g,Triple t,Meter& m)const{
  m.take();auto k=store.key(t,g.sc);
  auto it=store.mem.index.find(k);if(it!=store.mem.index.end())m.take(it->second.size());
  return store.mem.query(k,g.v,g.a);
 }
 // Each expansion and evidence record examined is charged. Index lookup cost,
 // allocation and wall time are not hard-bounded by this logical meter.
 std::optional<std::vector<Edge>> forward(const Goal& g,Meter& m)const{
  auto [p,x,y]=g.t;
  std::queue<U> q;std::map<U,Edge> parent;std::set<U> first;
  auto path=[&](U node){
   std::vector<Edge> r;
   for(;;){m.take();auto e=parent.at(node);r.push_back(e);
    if(first.contains(node))break;
    node=std::get<1>(e.t);}
   std::reverse(r.begin(),r.end());return r;
  };
  m.take();
  for(auto t:edges(out,p,x)){
   m.take();auto a=lookup(g,t,m);if(a.state()!=State::Supported)continue;
   auto z=std::get<2>(t);if(z==y)return std::vector<Edge>{{t,a.pos.front()}};
   if(parent.contains(z))continue;
   parent.emplace(z,Edge{t,a.pos.front()});first.insert(z);q.push(z);
  }
  while(!q.empty()){
   m.take();auto node=q.front();q.pop();m.take();
   for(auto t:edges(out,279,node)){
    m.take();auto a=lookup(g,t,m);if(a.state()!=State::Supported)continue;
    auto z=std::get<2>(t);
    if(parent.contains(z))continue;
    parent.emplace(z,Edge{t,a.pos.front()});
    if(z==y)return path(z);
    q.push(z);
   }
  }return {};
 }
 std::optional<std::vector<Edge>> backward(const Goal& g,Meter& m)const{
  auto [p,x,y]=g.t;
  std::queue<U> q;q.push(y);std::set<U> seen{y};std::map<U,Edge> next;
  while(!q.empty()){
   m.take();U node=q.front();q.pop();
   Triple first{p,x,node};auto a=lookup(g,first,m);
   if(a.state()==State::Supported){
    std::vector<Edge> path{{first,a.pos.front()}};
    while(node!=y){m.take();auto e=next.at(node);path.push_back(e);node=std::get<2>(e.t);}
    return path;
   }
   for(auto t:edges(in,279,node)){
    m.take();auto b=lookup(g,t,m);if(b.state()!=State::Supported)continue;
    auto z=std::get<1>(t);if(seen.insert(z).second){next.emplace(z,Edge{t,b.pos.front()});q.push(z);}
   }
  }return {};
 }
 bool verify(const Goal& g,const Result& z,Meter& m)const{
  // Independent witness check using raw records, not solver parent state.
  auto active=[&](Triple t,U id,bool sign){
   m.take();if(id>=store.mem.records.size())return false;
   auto r=store.mem.records[id];return r.key==store.key(t,g.sc)&&r.positive==sign
    &&r.known<=g.a&&g.a<r.withdrawn&&r.begin<=g.v&&g.v<r.end&&r.source<store.mem.sources.size();
  };
  auto direct=lookup(g,g.t,m);
  for(auto id:z.neg)if(!active(g.t,id,false))return false;
  if(z.status==Status::refuted)return direct.state()==State::Refuted&&z.path.empty()&&!z.neg.empty();
  if(z.status==Status::unknown)return z.path.empty()&&direct.state()==State::Unknown;
  if(z.status!=Status::supported&&z.status!=Status::conflict)return false;
  if(z.path.empty()||(z.status==Status::supported&&!direct.neg.empty())||(z.status==Status::conflict&&(z.neg.empty()||direct.neg.empty())))return false;
  auto [p,x,y]=g.t;U cur=x;
  for(size_t i=0;i<z.path.size();++i){
   const auto& e=z.path[i];auto [r,s,t]=e.t;
   if(r!=(i?279:p)||s!=cur||!active(e.t,e.id,true))return false;
   if(z.method!="direct"&&lookup(g,e.t,m).state()!=State::Supported)return false;
   cur=t;
  }
  return cur==y&&(z.method!="direct"||z.path.size()==1);
 }
 using Router=bool(*)(const void*,U,size_t,size_t);
 Result solve(const Goal& g,bool adaptive,Router router=nullptr,const void* policy=nullptr)const{
  Meter m{g.budget};
  auto [p,x,y]=g.t;Result z{Status::unsupported,"none",{},{},0};
  if((p!=31&&p!=279)||!x||!y||!g.sc||g.v==inf||g.a==inf)return z;
  try{
   auto d=lookup(g,g.t,m);
   if(!d.pos.empty())z={d.neg.empty()?Status::supported:Status::conflict,"direct",{{g.t,d.pos.front()}},d.neg,0};
   else {
    m.take();bool rev=false;
    if(router||adaptive){auto f=edges(out,p,x).size(),b=edges(in,279,y).size();
     rev=router?router(policy,p,f,b):b<f;}
    auto r=rev?backward(g,m):forward(g,m);
    if(r)z={d.neg.empty()?Status::supported:Status::conflict,rev?"backward":"forward",std::move(*r),d.neg,0};
    else z={d.neg.empty()?Status::unknown:Status::refuted,rev?"backward":"forward",{},d.neg,0};
   }
   if(!verify(g,z,m))z={Status::invalid,"verification",{},{},0};
  }catch(const Limit&){z={Status::budget,"none",{},{},0};}
  z.used=m.used;return z;
 }
};
struct Numeric{int64_t a,b;char op;size_t budget;};
Result calculate(const Numeric& n,int64_t& value){
 Meter m{n.budget};Result z{Status::unsupported,"arithmetic",{},{},0};
 if(n.op!='+'&&n.op!='-'&&n.op!='*')return z;
 try{
  m.take();__int128 a=n.a,b=n.b;
  __int128 v=n.op=='+'?a+b:n.op=='-'?a-b:a*b;
  if(v<std::numeric_limits<int64_t>::min()||v>std::numeric_limits<int64_t>::max())z.status=Status::unsupported;
  else {
   m.take();int64_t candidate=static_cast<int64_t>(v);
   bool valid=n.op=='+'?__int128(candidate)-b==a:n.op=='-'?__int128(candidate)+b==a:
    (b==0?candidate==0:__int128(candidate)%b==0&&__int128(candidate)/b==a);
   z.status=valid?Status::supported:Status::invalid;if(valid)value=candidate;
  }
 }catch(const Limit&){z.status=Status::budget;}
 z.used=m.used;return z;
}
void test(){
 Store s;auto src=s.mem.source("synthetic:control");
 auto add=[&](Triple t,bool pos=true,U sc=1,U known=1){
  return s.mem.add({{s.intern(t),sc},src,0,inf,known,inf,pos});};
 add({31,1,2});auto edge=add({279,2,3});add({279,3,4});add({279,4,2});add({31,4,5});
 add({31,1,4},false,1,3);
 Engine e(s);Goal g{{31,1,4},1,0,2,1000};
 auto a=e.solve(g,false);req(a.status==Status::supported&&a.path.size()==3,"chain");
 auto b=e.solve(g,true);req(b.status==Status::supported,"adaptive");
 auto q=g;q.a=3;req(e.solve(q,true).status==Status::conflict,"conflict");
 q=g;q.sc=2;req(e.solve(q,true).status==Status::unknown,"scope");
 q=g;q.a=0;req(e.solve(q,true).status==Status::unknown,"time");
 q=g;q.budget=1;req(e.solve(q,true).status==Status::budget,"budget");
 q=g;q.t={31,1,5};req(e.solve(q,true).status==Status::unknown,"no P31 chain");
 q=g;q.t={279,2,2};req(e.solve(q,false).status==Status::supported&&e.solve(q,true).status==Status::supported,"cycle");
 q=g;q.t={31,1,2};req(e.solve(q,true).method=="direct","direct");
 s.mem.retract(edge,4);q=g;q.a=4;
 Meter m{1000};req(!e.verify(q,a,m),"stale proof");
 req(e.solve(q,true).status==Status::refuted,"revision");
 req(e.solve(g,true).status==Status::supported,"history");
 auto forged=a;forged.path[0].id=99999;Meter m2{1000};req(!e.verify(g,forged,m2),"forged");
 int64_t value=0;req(calculate({128,256,'*',2},value).status==Status::supported&&value==32768,"multiply");
 req(calculate({1,2,'+',1},value).status==Status::budget,"numeric budget");
 req(calculate({INT64_MAX,1,'+',2},value).status==Status::unsupported,"overflow");
 req(calculate({INT64_MIN,-1,'*',2},value).status==Status::unsupported,"overflow multiply");
 Store self;auto ss=self.mem.source("synthetic:self");
 for(auto t:{Triple{31,10,10},Triple{279,10,20}})self.mem.add({{self.intern(t),1},ss,0,inf,1,inf,true});
 Engine se(self);Goal sg{{31,10,20},1,0,1,1000};
 req(se.solve(sg,false).status==Status::supported&&se.solve(sg,true).status==Status::supported,"self instance followed by subclass");
 std::cerr<<"controls=18 PASS\n";
}
void emit(const Result& z,const Store& s){
 std::cout<<name(z.status)<<'\t'<<z.method<<'\t'<<z.used;
 for(auto e:z.path){auto [p,x,y]=e.t;auto& r=s.mem.records.at(e.id);
  std::cout<<"\t+"<<p<<':'<<x<<':'<<y<<'@'<<e.id<<'@'<<s.mem.sources.at(r.source).locator;}
 for(auto id:z.neg)std::cout<<"\t-"<<id;
 std::cout<<'\n';
}
}
int main(int argc,char** argv){
 try{
  req(argc>=2,"mode");std::string mode=argv[1];
  if(mode=="control"){v2::test();return 0;}
  if(mode=="import"&&argc==4){
   std::ifstream in(argv[2]);req(bool(in),"input");auto s=imported(in);
   std::string tmp=std::string(argv[3])+".stage";savefile(s,tmp.c_str());std::filesystem::rename(tmp,argv[3]);return 0;
  }
  req((mode=="adaptive"||mode=="fixed")&&argc==3,"mode");
  auto s=readfile(argv[2]);v2::Engine e(s);
  std::string line;
  while(std::getline(std::cin,line)){
   std::istringstream in(line);std::string op,extra;
   if(!(in>>op))continue;
   if(op=="exit")break;
   if(op=="ask"){
    U p,x,y,sc,v,a;size_t budget;
    if(!(in>>p>>x>>y>>sc>>v>>a>>budget)||in>>extra||budget>1000000){std::cout<<"invalid\n";continue;}
    v2::emit(e.solve({{p,x,y},sc,v,a,budget},mode=="adaptive"),s);
   }else if(op=="calc"){
    v2::Numeric n{};int64_t value=0;
    if(!(in>>n.a>>n.op>>n.b>>n.budget)||in>>extra||n.budget>1000000){std::cout<<"invalid\n";continue;}
    auto z=v2::calculate(n,value);std::cout<<v2::name(z.status)<<'\t'<<z.method<<'\t'<<z.used;
    if(z.status==v2::Status::supported)std::cout<<'\t'<<value;
    std::cout<<'\n';
   }else std::cout<<"unsupported\n";
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

#include "evidence_embed.hpp"
#include <tuple>
#include <set>
#include <sstream>
using Edge=std::tuple<U,U,std::string>;
using Join=std::tuple<U,U,U,std::string,std::string>;
struct Hypotheses{
 Memory evidence;std::map<U,std::string> frames;std::map<Edge,U> edges;
 U scope,n;size_t checked=0;
 explicit Hypotheses(U s,U count):scope(s),n(count){}
 void frame(U p,const std::string& sense){
  req(p<n&&!sense.empty()&&sense.size()<=128&&sense.find(',')==std::string::npos&&frames.emplace(p,sense).second,"frame");
 }
 void add(U p,U i,const std::string& role){
  req(frames.contains(p)&&i<n&&i!=p&&!role.empty()&&role.size()<=128&&role.find(',')==std::string::npos,"edge");
  Edge edge{p,i,role};U key=U(edges.size()+1);
  req(edges.emplace(edge,key).second,"duplicate edge");
  auto src=evidence.source("semantic-hypothesis:"+std::to_string(scope)+":"+std::to_string(p)+":"+std::to_string(i)+":"+role);
  evidence.add({{key,scope},src,0,inf,1,inf,true});
 }
 bool live(const Edge& edge,U s,U asof=1){
  auto it=edges.find(edge);if(it==edges.end())return false;
  Key k{it->second,s};auto a=evidence.query(k,0,asof);
  if(a.state()!=State::Supported||a.pos.size()!=1)return false;
  if(!evidence.verifies(k,0,asof,a.pos[0],true))return false;
  ++checked;return true;
 }
 std::set<Join> compose(){
  std::map<U,std::vector<Edge>> by_head;
  for(auto& [e,id]:edges)if(live(e,scope))by_head[std::get<1>(e)].push_back(e);
  std::set<Join> out;
  for(auto& [i,es]:by_head)for(size_t a=0;a<es.size();++a)for(size_t b=a+1;b<es.size();++b){
   auto [p,h,l]=es[a];auto [q,j,r]=es[b];
   if(p==q)continue;
   if(p>q){std::swap(p,q);std::swap(l,r);}
   req(live(es[a],scope)&&live(es[b],scope),"join witnesses");
   out.emplace(p,q,i,l,r);
  }
  return out;
 }
};
void control(){
 Hypotheses h(1,5);h.frame(1,"buy.01");h.frame(3,"sell.01");
 h.add(1,0,"ARG0");h.add(3,0,"ARG0");h.add(3,2,"ARG1");
 req(h.live({1,0,"ARG0"},1),"live");req(!h.live({1,0,"ARG0"},2),"scope");
 req(!h.live({1,0,"ARG0"},1,0),"future");req(!h.live({1,2,"ARG0"},1),"unknown");
 req(h.compose()==std::set<Join>{{1,3,0,"ARG0","ARG0"}},"join");
 h.evidence.retract(0,2);req(!h.live({1,0,"ARG0"},1,2)&&h.live({1,0,"ARG0"},1,1),"revision history");
 Hypotheses other(2,5);other.frame(1,"buy.01");req(!other.live({1,0,"ARG0"},2),"isolation");
 int rejected=0;auto bad=[&](auto f){try{f();}catch(const std::runtime_error&){++rejected;}};
 bad([&]{h.add(1,0,"ARG0");});bad([&]{h.add(4,0,"ARG0");});bad([&]{h.add(1,5,"ARG0");});bad([&]{h.add(1,1,"ARG0");});bad([&]{h.frame(1,"buy.01");});
 req(rejected==5,"invalid controls");
 std::cout<<"controls=12 PASS\n";
}
int main(int argc,char** argv){
 try{
  if(argc==2&&std::string(argv[1])=="control"){control();return 0;}
  req(argc==1,"mode");
  std::string line;U scope=0;
  while(std::getline(std::cin,line)){
   req(line.size()<=262144,"input length");
   if(line=="exit")break;
   std::istringstream in(line);U n,f,r;
   req(bool(in>>n>>f>>r)&&n<=100&&f<=n&&r<=n*n&&scope<inf-1,"header");
   Hypotheses h(++scope,n);
   for(U j=0;j<f;++j){U p;std::string sense;req(bool(in>>p>>sense),"frame row");h.frame(p,sense);}
   for(U j=0;j<r;++j){U p,i;std::string role;req(bool(in>>p>>i>>role),"role row");h.add(p,i,role);}
   std::string extra;req(!(in>>extra),"trailing");
   // Only locally recorded hypotheses; not support for real-world facts.
   std::cout<<"hypotheses_only";
   for(auto& [p,s]:h.frames)std::cout<<"\tF,"<<p<<','<<s;
   for(auto& [e,id]:h.edges){auto [p,i,l]=e;req(h.live(e,scope),"edge witness");std::cout<<"\tR,"<<p<<','<<i<<','<<l;}
   for(auto [p,q,i,l,r2]:h.compose())std::cout<<"\tJ,"<<p<<','<<q<<','<<i<<','<<l<<','<<r2;
   std::cout<<"\tV,"<<h.checked<<'\n';
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

#include <algorithm>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
void req(bool v,const char* s){if(!v)throw std::runtime_error(s);}
using Node=std::pair<std::string,std::vector<unsigned>>;
struct Schedule{std::vector<unsigned> levels;std::vector<unsigned> reachable;};
Schedule plan(const std::vector<Node>& nodes){
 static const std::set<std::string> ops={"select","project","aggregate","filter","comparison","arithmetic","boolean","intersection","discard","comparative","group","union","superlative","sort"};
 req(!nodes.empty()&&nodes.size()<=32,"size");
 Schedule s;std::vector<bool> live(nodes.size());
 for(unsigned i=0;i<nodes.size();++i){
  auto& [op,refs]=nodes[i];req(ops.contains(op),"operator");unsigned depth=0,previous=0;
  for(unsigned r:refs){
   req(r>previous&&r<=i,"reference");previous=r;depth=std::max(depth,s.levels[r-1]+1);
  }
  s.levels.push_back(depth);
 }
 live.back()=true;
 for(size_t i=nodes.size();i>0;--i)if(live[i-1])for(unsigned r:nodes[i-1].second)live[r-1]=true;
 for(unsigned i=0;i<live.size();++i)if(live[i])s.reachable.push_back(i+1);
 return s;
}
void control(){
 auto p=plan({{"select",{}},{"select",{}},{"comparison",{1,2}}});
 req(p.levels==std::vector<unsigned>{0,0,1}&&p.reachable==std::vector<unsigned>{1,2,3},"parallel");
 p=plan({{"select",{}},{"project",{1}},{"aggregate",{2}}});
 req(p.levels==std::vector<unsigned>{0,1,2},"chain");
 p=plan({{"select",{}},{"select",{}},{"filter",{1}}});
 req(p.reachable==std::vector<unsigned>{1,3},"unused");
 unsigned rejected=0;
 for(auto& n:std::vector<std::vector<Node>>{{},{{"invalid",{}}},{{"select",{1}}},{{"select",{}},{"filter",{0}}},{{"select",{}},{"filter",{1,1}}},{{"select",{}},{"filter",{2}}},{{"select",{}},{"select",{}},{"comparison",{2,1}}}}){
  try{plan(n);}catch(const std::runtime_error&){++rejected;}
 }
 req(rejected==7,"reject");
 std::cout<<"controls=10 PASS\n";
}
int main(int argc,char** argv){
 try{
  if(argc==2&&std::string(argv[1])=="control"){control();return 0;}
  req(argc==1,"mode");std::string line;
  while(std::getline(std::cin,line)){
   if(line=="exit")break;
   req(line.size()<=8192,"line");std::istringstream in(line);unsigned n;
   req(bool(in>>n)&&n>0&&n<=32,"header");std::vector<Node> nodes;
   for(unsigned i=0;i<n;++i){
    std::string op;unsigned count;req(bool(in>>op>>count)&&count<=i,"node");
    std::vector<unsigned> refs(count);for(auto& r:refs)req(bool(in>>r),"ref");nodes.emplace_back(op,refs);
   }
   std::string extra;req(!(in>>extra),"trailing");
   auto s=plan(nodes);
   std::cout<<"unbound_plan";for(auto a:s.levels)std::cout<<'\t'<<a;
   std::cout<<"\tR";for(auto a:s.reachable)std::cout<<','<<a;std::cout<<'\n';
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

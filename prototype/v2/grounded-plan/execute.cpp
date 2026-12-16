#include "core_embed.hpp"
#include <variant>
struct Value {
 enum Kind{integer,boolean} kind;
 int64_t value;
};
struct Run{
 const Store& store;
 v2::Engine engine;
 size_t remaining;
 std::vector<Value> values;
 std::vector<std::string> trace;
 explicit Run(const Store& s,size_t budget):store(s),engine(s),remaining(budget){}
 void charge(size_t n){if(n>remaining)throw v2::Limit{};remaining-=n;}
 Value ref(unsigned i,Value::Kind k){
  req(i>0&&i<=values.size(),"backward reference");auto v=values[i-1];req(v.kind==k,"type");return v;
 }
 std::string execute(std::istringstream& in,unsigned n,U sc,U at,U asof){
  for(unsigned j=0;j<n;++j){
   charge(1);std::string op;req(bool(in>>op),"operation");Value z{};
   std::ostringstream t;
   if(op=="literal"){
    int64_t v;req(bool(in>>v),"literal");z={Value::integer,v};t<<"literal:"<<v;
   }else if(op=="fact"){
    U p,x,y;req(bool(in>>p>>x>>y),"fact");
    auto r=engine.solve({{p,x,y},sc,at,asof,remaining},true);charge(r.used);
    if(r.status==v2::Status::budget)throw v2::Limit{};
    if(r.status!=v2::Status::supported&&r.status!=v2::Status::refuted)return "unresolved";
    z={Value::boolean,r.status==v2::Status::supported};
    t<<"fact:"<<z.value;
    for(auto e:r.path)t<<":+"<<e.id;
    for(auto id:r.neg)t<<":-"<<id;
   }else{
    unsigned a,b;req(bool(in>>a>>b),"arguments");
    if(op=="and"||op=="or"){
     auto x=ref(a,Value::boolean),y=ref(b,Value::boolean);
     z={Value::boolean,op=="and"?(x.value&&y.value):(x.value||y.value)};
    }else{
     auto x=ref(a,Value::integer),y=ref(b,Value::integer);
     if(op=="lt"||op=="gt"||op=="eq"){
      z={Value::boolean,op=="lt"?x.value<y.value:op=="gt"?x.value>y.value:x.value==y.value};
     }else if(op=="add"||op=="sub"||op=="mul"){
      int64_t v=0;char c=op=="add"?'+':op=="sub"?'-':'*';
      auto r=v2::calculate({x.value,y.value,c,remaining},v);charge(r.used);
      if(r.status==v2::Status::budget)throw v2::Limit{};
      if(r.status!=v2::Status::supported)return "unresolved";
      z={Value::integer,v};
     }else req(false,"unknown operation");
    }
    t<<op<<":"<<a<<":"<<b<<":"<<z.value;
   }
   values.push_back(z);trace.push_back(t.str());
  }
  std::string extra;req(!(in>>extra),"trailing");
  auto z=values.back();std::ostringstream out;
  out<<"bound_result\t"<<(z.kind==Value::integer?"integer":"boolean")<<'\t'<<z.value;
  for(auto& t:trace)out<<'\t'<<t;
  return out.str();
 }
};
std::string run(const Store& s,const std::string& line){
 try{
  req(line.size()<=8192,"line");std::istringstream in(line);unsigned n;U sc,v,a;size_t budget;
  req(bool(in>>n>>sc>>v>>a>>budget)&&n>0&&n<=32&&sc>0&&v<inf&&a<inf&&budget<=1000000,"header");
  Run r(s,budget);return r.execute(in,n,sc,v,a);
 }catch(const v2::Limit&){return "budget";}catch(const std::runtime_error&){return "invalid";}
}
void execution_controls(){
 Store s;auto a=s.mem.source("control");auto p=s.intern({31,10,20});
 s.mem.add({{p,1},a,0,inf,1,inf,true});
 auto q=s.intern({31,11,20});s.mem.add({{q,1},a,0,inf,1,inf,false});
 auto r=s.intern({31,12,20});s.mem.add({{r,1},a,0,inf,1,inf,true});s.mem.add({{r,1},a,0,inf,1,inf,false});
 auto check=[&](const std::string& in,const std::string& out){req(run(s,in)==out,"control");};
 check("3 1 0 1 100 literal 2 literal 3 add 1 2","bound_result\tinteger\t5\tliteral:2\tliteral:3\tadd:1:2:5");
 check("3 1 0 1 100 fact 31 10 20 fact 31 11 20 and 1 2","bound_result\tboolean\t0\tfact:1:+0\tfact:0:-1\tand:1:2:0");
 check("1 2 0 1 100 fact 31 10 20","unresolved");
 check("1 1 0 0 100 fact 31 10 20","unresolved");
 check("1 1 0 1 100 fact 31 12 20","unresolved");
 check("1 1 0 1 0 literal 1","budget");
 check("3 1 0 1 100 literal 9223372036854775807 literal 1 add 1 2","unresolved");
 check("2 1 0 1 100 literal 2 add 1 2","invalid");
 check("3 1 0 1 100 literal 2 literal 3 and 1 2","invalid");
 check("1 1 0 1 100 literal 1 extra","invalid");
 check("1 1 0 1 100 select","invalid");
 std::cout<<"controls=11 PASS\n";
}
int main(int argc,char** argv){
 try{
  if(argc==2&&std::string(argv[1])=="control"){execution_controls();return 0;}
  req(argc==2,"projection");std::ifstream in(argv[1]);req(bool(in),"open");const auto store=imported(in);
  std::string line;while(std::getline(std::cin,line)&&line!="exit")std::cout<<run(store,line)<<'\n';
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

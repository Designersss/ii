// R10.4: full logical snapshot and revision; reuse unchanged R10.3.
#include "acquisition_frozen.hpp"
#include <iomanip>
void save(const Store& s,std::ostream& out){
 out<<"II-EVIDENCE-1\n"<<s.mem.sources.size()<<' '<<s.triples.size()<<' '<<s.mem.records.size()<<'\n';
 for(auto& x:s.mem.sources)out<<std::quoted(x.locator)<<'\n';
 for(auto [p,a,b]:s.triples)out<<p<<' '<<a<<' '<<b<<'\n';
 for(auto& r:s.mem.records)out<<r.key.first<<' '<<r.key.second<<' '<<r.source<<' '<<r.begin<<' '<<r.end<<' '<<r.known<<' '<<r.withdrawn<<' '<<r.positive<<'\n';
 req(bool(out),"write snapshot");
}
std::string bytes(const Store& s){std::ostringstream o;save(s,o);return o.str();}
Store load(std::istream& in){
 std::string magic;U ns,nt,nr;req(bool(in>>magic>>ns>>nt>>nr)&&magic=="II-EVIDENCE-1"&&ns<=10000&&nt<=100000&&nr<=1000000,"header");Store s;
 for(U i=0;i<ns;i++){std::string loc;req(bool(in>>std::quoted(loc))&&!loc.empty()&&loc.size()<=4096,"source");req(s.mem.source(loc)==i,"duplicate source");}
 for(U i=0;i<nt;i++){U p,a,b;req(bool(in>>p>>a>>b)&&(p==31||p==279)&&a&&b&&a<inf&&b<inf,"triple");req(s.intern({p,a,b})==i+1,"duplicate triple");}
 for(U i=0;i<nr;i++){Record r{};unsigned sign;req(bool(in>>r.key.first>>r.key.second>>r.source>>r.begin>>r.end>>r.known>>r.withdrawn>>sign)&&r.key.first<=nt&&sign<=1,"record");U w=r.withdrawn;r.withdrawn=inf;r.positive=bool(sign);auto id=s.mem.add(r);if(w!=inf)s.mem.retract(id,w);}
 in>>std::ws;req(in.eof()&&!in.bad(),"trailing data");return s;
}
void savefile(const Store& s,const char* path){std::ofstream f(path);req(bool(f),"open write");save(s,f);f.close();req(bool(f),"close write");}
Store readfile(const char* path){std::ifstream f(path);req(bool(f),"open read");return load(f);}
void check_real(const Store& s,const Store& original){
 for(U i=0;i<original.mem.records.size();i++){auto r=original.mem.records.at(i);auto got=s.mem.records.at(i);req(std::tie(r.key,r.source,r.begin,r.end,r.known,r.withdrawn,r.positive)==std::tie(got.key,got.source,got.begin,got.end,got.known,got.withdrawn,got.positive),"old record lost");}
 for(U i=0;i<original.mem.sources.size();i++)req(s.mem.sources.at(i).locator==original.mem.sources.at(i).locator,"source changed");
 for(U i=0;i<original.triples.size();i++){req(s.triples.at(i)==original.triples.at(i),"triple changed");req(s.query(original.triples[i],1,0,9)==original.query(original.triples[i],1,0,9),"retention");}
}
void extend(Store& s){
 auto a=s.mem.source("synthetic:lesson-A"),b=s.mem.source("synthetic:lesson-B");
 for(U i=0;i<64;i++){auto id=s.intern({31,4000000000u+i,4000001000u+i});auto x=s.mem.add({{id,2},a,2,8,3,inf,true});s.mem.add({{id,2},b,4,10,5,inf,false});s.mem.retract(x,7);}
}
void check_lab(const Store& s){
 size_t n=0,w=0;std::array<size_t,4> count{};
 for(U i=0;i<64;i++)for(U v=0;v<12;v++)for(U a=0;a<12;a++){
  auto t=Triple{31,4000000000u+i,4000001000u+i};auto k=s.key(t,2);auto got=s.query(t,2,v,a);
  bool p=a>=3&&a<7&&v>=2&&v<8, neg=a>=5&&v>=4&&v<10;
  req(unsigned(got.state())==unsigned(p)+2*unsigned(neg),"temporal formula");
  req(got==oracle(s.mem,k,v,a),"scan oracle");
  for(auto id:got.pos){req(s.mem.verifies(k,v,a,id,true),"pos proof");++w;}
  for(auto id:got.neg){req(s.mem.verifies(k,v,a,id,false),"neg proof");++w;}
  ++n;++count[unsigned(got.state())];
 }
 std::cout<<"new_queries="<<n<<" witnesses="<<w<<" states="<<count[0]<<'/'<<count[1]<<'/'<<count[2]<<'/'<<count[3]<<'\n';
}
int main(int argc,char** argv){try{
 req(argc==5,"mode input snapshot output");std::ifstream f(argv[2]);req(bool(f),"projection");auto original=imported(f);
 std::string mode=argv[1];
 if(mode=="write"){
  auto s=original;extend(s);check_real(s,original);check_lab(s);
  auto t=Clock::now();savefile(s,argv[3]);std::cout<<"write_ns="<<std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count()<<'\n';
 }else if(mode=="read"){
  auto t=Clock::now();auto s=readfile(argv[3]);std::cout<<"read_ns="<<std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count()<<'\n';
  check_real(s,original);check_lab(s);req(s.triples.size()==752&&s.mem.records.size()==816&&s.mem.sources.size()==7,"full counts");
  auto expected=original;extend(expected);req(bytes(s)==bytes(expected),"full snapshot differs");savefile(s,argv[4]);
  auto canon=bytes(s);unsigned rejected=0;for(auto broken:{std::string("broken"),canon.substr(0,canon.size()/2),canon+"unexpected",std::string("II-EVIDENCE-1\n10001 0 0\n"),std::string("II-EVIDENCE-1\n1 1 1\n\"x\"\n31 1 2\n2 1 0 0 5 1 4294967295 1\n")}){
   std::istringstream in(broken);bool fail=false;try{auto tmp=load(in);(void)tmp;}catch(const std::runtime_error&){fail=true;}req(fail,"invalid snapshot accepted");req(bytes(s)==canon,"state changed");++rejected;
  }std::cout<<"retained_real="<<original.triples.size()<<" full_state_equal=PASS corrupt_controls="<<rejected<<" PASS\n";
 }else throw std::runtime_error("mode");
 return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

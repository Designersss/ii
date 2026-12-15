// R10.3: controlled structured ingestion into R07.1 evidence memory.
#define main r071_main
#include "../R07-1/evidence.cpp"
#undef main
#include <charconv>
#include <fstream>
#include <set>
#include <sstream>
#include <tuple>
using Triple=std::tuple<U,U,U>;
constexpr U scope=1;
const std::array<std::string,5> files={"bridges","countries","domesticatedanimals","films","incorporatedplaces"};
struct Store {
 Memory mem; std::map<Triple,U> ids; std::vector<Triple> triples;
 U intern(Triple t){auto it=ids.find(t);if(it!=ids.end())return it->second;req(triples.size()<inf-1,"capacity");U id=U(triples.size()+1);ids.emplace(t,id);triples.push_back(t);return id;}
 Key key(Triple t,U s)const{auto it=ids.find(t);return {it==ids.end()?0:it->second,s};}
 Answer query(Triple t,U s,U v,U a)const{return mem.query(key(t,s),v,a);}
};
U number(const std::string& s){U x=0;auto r=std::from_chars(s.data(),s.data()+s.size(),x);req(r.ec==std::errc{}&&r.ptr==s.data()+s.size()&&x>0&&x<inf,"invalid number");return x;}
std::array<U,4> row(const std::string& s){std::array<U,4> a{};std::istringstream in(s);std::string t;for(auto& x:a){req(bool(std::getline(in,t,'\t')),"short row");x=number(t);}req(in.eof(),"extra field");req((a[0]==31||a[0]==279)&&a[3]<=31,"unsupported property/mask");return a;}
Store imported(std::istream& in){
 Store s;for(auto f:files)s.mem.source("wikidatatools@7d61c432ab14f78faad67be10ec2df175c2476f4/examples/example_subsets/"+f+".tsv");
 std::string line;while(std::getline(in,line)){auto a=row(line);Triple t{a[0],a[1],a[2]};req(!s.ids.contains(t),"duplicate triple");auto id=s.intern(t);for(U b=0;b<5;b++)if(a[3]&(1u<<b))s.mem.add({{id,scope},b,0,inf,1,inf,true});}
 req(in.eof()&&!s.triples.empty(),"empty or failed input");return s;
}
void replace(Store& live,std::istream& in){auto candidate=imported(in);live=std::move(candidate);}
void emit(const Store& s,const std::string& path){
 std::ofstream out(path);req(bool(out),"export open");for(auto& [t,id]:s.ids){auto [p,x,y]=t;auto a=s.mem.query({id,scope},0,1);U mask=0;for(U r:a.pos)mask|=1u<<s.mem.records.at(r).source;out<<p<<'\t'<<x<<'\t'<<y<<'\t'<<mask<<'\n';}out.close();req(bool(out),"export write");
}
void test_controls(){
 std::istringstream valid("31\t10\t20\t3\n");Store s=imported(valid);req(s.mem.records.size()==2,"multi source");
 req(s.query({31,10,20},1,0,0).state()==State::Unknown,"before acquisition");
 req(s.query({31,10,20},1,0,1).state()==State::Supported,"after acquisition");
 req(s.query({31,10,20},2,0,1).state()==State::Unknown,"scope isolation");
 req(s.query({31,10,21},1,0,1).state()==State::Unknown,"unseen triple");
 unsigned bad=0;for(auto tail:{"","31\t10\t20\t3\n","31\t10\t0\t1\n","31\t10\t20\t32\n","99\t10\t20\t1\n","31\t10\t21\n","31\t10\t21\t1\t2\n","31\t-1\t21\t1\n","31\t10\t4294967295\t1\n"}){
  std::string input=tail;if(!input.empty())input="31\t10\t20\t3\n"+input;
  std::istringstream in(input);bool rejected=false;try{replace(s,in);}catch(const std::runtime_error&){rejected=true;}req(rejected,"bad import accepted");req(s.triples.size()==1&&s.mem.records.size()==2&&s.query({31,10,20},1,0,1).pos==std::vector<U>{0,1},"partial replace");++bad;
 }
 std::istringstream valid2("279\t30\t40\t4\n");replace(s,valid2);req(s.triples.size()==1&&s.mem.records.size()==1&&s.query({31,10,20},1,0,1).state()==State::Unknown,"replace semantics");
 // Separate artificial world, never edit real evidence or describe synthetic changes as real.
 Store lab;auto id=lab.intern({31,1,2});auto a=lab.mem.source("synthetic-A"),b=lab.mem.source("synthetic-B");
 auto pos=lab.mem.add({{id,2},a,2,8,3,inf,true});auto neg=lab.mem.add({{id,2},b,4,10,5,inf,false});lab.mem.retract(pos,7);
 req(lab.query({31,1,2},2,4,2).state()==State::Unknown,"unknown before known");
 req(lab.query({31,1,2},2,4,3).state()==State::Supported,"supported");
 req(lab.query({31,1,2},2,4,5).state()==State::Conflict,"conflict");
 req(lab.query({31,1,2},2,4,7).state()==State::Refuted,"withdrawn");
 req(lab.query({31,1,2},2,10,7).state()==State::Unknown,"expired");
 req(lab.mem.verifies({id,2},4,6,pos,true)&&!lab.mem.verifies({id,2},4,7,pos,true)&&lab.mem.verifies({id,2},4,7,neg,false),"proof validity");
 std::array<size_t,4> states{};for(U v=0;v<12;v++)for(U k=0;k<12;k++){
  auto got=lab.query({31,1,2},2,v,k);bool p=k>=3&&k<7&&v>=2&&v<8,n=k>=5&&v>=4&&v<10;req(unsigned(got.state())==unsigned(p)+2*unsigned(n),"manual temporal oracle");req(got==oracle(lab.mem,{id,2},v,k),"full partition oracle");++states[unsigned(got.state())];
 }
 std::cout<<"invalid_imports="<<bad<<" atomic_validation_checks="<<bad<<" manual_controls=12 PASS temporal_queries=144 states="<<states[0]<<'/'<<states[1]<<'/'<<states[2]<<'/'<<states[3]<<"\n";
}
int main(int argc,char** argv){try{
 req(argc==3,"usage acquisition input export");test_controls();std::ifstream in(argv[1]);req(bool(in),"input open");auto begin=Clock::now();auto s=imported(in);auto fit=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-begin).count();
 size_t witnesses=0,queries=0;std::array<size_t,4> states{};std::vector<long long> ns;for(auto& [t,id]:s.ids){for(U a:{0u,1u,2u})for(U sc:{1u,2u}){auto start=Clock::now();auto got=s.query(t,sc,0,a);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());req(got==oracle(s.mem,{id,sc},0,a),"scan mismatch");req(got.state()==(a>=1&&sc==1?State::Supported:State::Unknown),"projection status");++queries;++states[unsigned(got.state())];for(auto r:got.pos){req(s.mem.verifies({id,sc},0,a,r,true),"witness");++witnesses;}}}
 emit(s,argv[2]);std::sort(ns.begin(),ns.end());
 std::cout<<"triples="<<s.triples.size()<<" evidence="<<s.mem.records.size()<<" sources="<<s.mem.sources.size()<<" queries="<<queries<<" states="<<states[0]<<'/'<<states[1]<<'/'<<states[2]<<'/'<<states[3]<<" witnesses="<<witnesses<<" import_ns="<<fit<<" query_p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<"\n";
 return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

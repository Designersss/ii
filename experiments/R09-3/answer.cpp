#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>
namespace lang {
#include "../R09-2/compose.cpp"
}
namespace logic {
#include "../R07-3/temporal.cpp"
}
using U=uint32_t;
using Clock=std::chrono::steady_clock;
using logic::req;
enum class Kind { Unsupported, Statement, Unknown, Supported, Refuted, Conflict, Unverified };
struct Reply {Kind kind; std::string text; std::optional<logic::Snapshot> proof; std::optional<logic::Lit> goal;};
U ground(const lang::Frame& f){
 if(f.pred==lang::Pred::Active&&f.subject<=2&&f.object==0)return f.subject;
 if(f.subject==1&&f.object==2){
  if(f.pred==lang::Pred::Supports)return 3;
  if(f.pred==lang::Pred::Contains)return 4;
 }return 0;
}
std::string say(Kind k){
 switch(k){case Kind::Unsupported:return "Unsupported query.";case Kind::Statement:return "Statement not accepted as knowledge.";case Kind::Unknown:return "Insufficient evidence.";case Kind::Supported:return "Requested proposition is supported.";case Kind::Refuted:return "Requested proposition is refuted.";case Kind::Conflict:return "Conflicting evidence.";case Kind::Unverified:return "Evidence could not be verified.";}throw std::runtime_error("kind");
}
Reply refuse(Kind k){return {k,say(k),{}, {}};}
Kind classify(unsigned mask,bool positive){
 if(mask==0)return Kind::Unknown;
 if(mask==3)return Kind::Conflict;
 return mask==(positive?1u:2u)?Kind::Supported:Kind::Refuted;
}
Reply respond(const logic::Model& m,const std::string& text,lang::InputContext ctx,U asof,bool infer){
 if(asof==logic::inf)return refuse(Kind::Unsupported);
 auto d=lang::compose(text,ctx,2);
 if(d.status!=lang::Status::Parsed)return refuse(Kind::Unsupported);
 if(d.frames.size()!=1||!d.frames.front().question)return refuse(Kind::Statement);
 auto f=d.frames.front();U a=ground(f);if(!a||a>m.n)return refuse(Kind::Unsupported);
 auto snap=m.derive(f.scope,f.day,asof);
 unsigned mask=infer?snap.masks[a]:unsigned(m.mem.query({a,f.scope},f.day,asof).state());
 auto k=classify(mask,f.positive);
 if(k==Kind::Unknown||k==Kind::Conflict)return refuse(k);
 logic::Lit goal{a,mask==1};
 // Even direct answers must not be issued as verified if full reasoning contradicts them.
 if(!m.verify(goal,snap,f.scope,f.day,asof))return refuse(Kind::Unverified);
 std::string out=say(k)+" Evidence:";
 std::set<U> seen;
 auto visit=[&](auto&& self,U i)->void{
  if(!seen.insert(i).second)return;
  const auto& n=snap.nodes.at(i);
  out+=" ["+std::to_string(n.evidence)+":"+m.mem.sources.at(m.mem.records.at(n.evidence).source).locator+"]";
  for(U child:n.children)self(self,child);
 };
 visit(visit,snap.proof.at(goal));
 return {k,out,std::move(snap),goal};
}
logic::Model model(){
 logic::Model m(4);m.mem.source("fixture-A");m.mem.source("fixture-B");
 m.rule({3,true},{{1,true},{2,true}});
 m.rule({4,false},{{3,true}});
 return m;
}
U add(logic::Model& m,U atom,bool pos,U scope=1,U begin=0,U end=logic::inf,U known=0,U src=0){
 return m.mem.add({{atom,scope},src,begin,end,known,logic::inf,pos});
}
std::string query(U a,bool pos,U scope,U day){
 const bool unary=a<=2;
 lang::Frame f{unary?lang::Pred::Active:a==3?lang::Pred::Supports:lang::Pred::Contains,
 unary?a:1,unary?0u:2u,scope,day,pos,true};
 return lang::render(f,0,true);
}
void controls(){
 auto m=model();auto id=add(m,1,true);add(m,2,true);add(m,5,true);add(m,6,true);
 const lang::InputContext c{{1,1},{}};
 auto ask=[&](std::string s,U asof=1){return respond(m,s,c,asof,true);};
 auto r=ask("Does alpha support beta?");req(r.kind==Kind::Supported&&r.proof&&r.goal&&r.text.find("fixture-A")!=std::string::npos,"inference");
 req(ask("Does alpha not support beta?").kind==Kind::Refuted,"negative question");
 req(ask("Does alpha contain beta?").kind==Kind::Refuted,"negative conclusion");
 req(ask("Does alpha not contain beta?").kind==Kind::Supported,"negative support");
 req(ask("Is alpha active within field?").kind==Kind::Unknown,"scope");
 req(ask("Is gamma active?").kind==Kind::Unsupported,"grounding");
 req(ask("Alpha is active and beta is active.").kind==Kind::Statement,"no ingest");
 req(ask("Is alpha active and beta is active?").kind==Kind::Unsupported,"unsupported question");
 req(ask("Is it active?").kind==Kind::Unsupported,"pronoun question");
 m.mem.retract(id,2);
 req(!m.verify(*r.goal,*r.proof,1,1,2),"stale proof");
 req(ask("Does alpha support beta?",2).kind==Kind::Unknown,"withdrawal");
 req(ask("Does alpha support beta?",1).kind==Kind::Supported,"history");
 add(m,1,true);add(m,1,false);
 req(ask("Is alpha active?",2).kind==Kind::Conflict,"conflict");
 req(ask("Does alpha support beta?",2).kind==Kind::Unknown,"blocked propagation");
 auto bad=respond(m,"Is alpha active?",{{1,{}},{}},2,true);req(bad.kind==Kind::Unsupported&&!bad.proof,"missing time");
 req(ask("Is alpha active?",logic::inf).kind==Kind::Unsupported,"bad asof");
}
int main(int argc,char** argv){try{
 req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));controls();
 std::array<U,7> counts{},direct{};U exact=0,proofs=0,baseline_exact=0,inferred=0;std::vector<long long> ns;
 for(U w=0;w<100;w++){
  auto m=model();
  for(U j=0;j<28;j++){U begin=rng()%4,known=rng()%4;U id=add(m,1+U(rng()%6),bool(rng()%2),1+U(rng()%2),begin,begin+1+U(rng()%5),known,U(rng()%2));if(rng()%5==0)m.mem.retract(id,known+1+U(rng()%3));}
  for(U j=0;j<60;j++){
   U a=1+U(rng()%4),scope=1+U(rng()%2),day=rng()%8,asof=rng()%8;bool pos=rng()%2;
   auto text=query(a,pos,scope,day);
   auto expected=classify(logic::reference(m,scope,day,asof).at(a),pos);
   auto start=Clock::now();auto r=respond(m,text,{},asof,true);
   ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());
   req(r.kind==expected,"end-to-end status");++exact;++counts[unsigned(r.kind)];
   bool definitive=r.kind==Kind::Supported||r.kind==Kind::Refuted;
   req(bool(r.proof)==definitive&&bool(r.goal)==definitive,"proof presence");
   if(definitive){req(m.verify(*r.goal,*r.proof,scope,day,asof),"proof");++proofs;if(m.mem.query({a,scope},day,asof).state()==logic::State::Unknown)++inferred;}
   auto b=respond(m,text,{},asof,false);++direct[unsigned(b.kind)];if(b.kind==expected)++baseline_exact;
  }
 }
 std::sort(ns.begin(),ns.end());
 std::cout<<"worlds=100 queries=6000 exact="<<exact<<" direct_exact="<<baseline_exact<<" unknown="<<counts[2]<<" supported="<<counts[3]<<" refuted="<<counts[4]<<" conflict="<<counts[5]<<" proofs="<<proofs<<" inferred_without_direct="<<inferred<<" controls=16 PASS\n";
 std::cout<<"direct_unknown="<<direct[2]<<" direct_supported="<<direct[3]<<" direct_refuted="<<direct[4]<<" direct_conflict="<<direct[5]<<" direct_unverified="<<direct[6]<<'\n';
 std::cout<<"p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';
 return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

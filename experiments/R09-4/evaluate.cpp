#include "answer_frozen.hpp"
#include <fstream>
struct EvalRow {std::string text;lang::InputContext ctx;U atom;bool positive;};
Kind gold(unsigned mask,bool sign){
 if(mask==0)return Kind::Unknown;
 if(mask==3)return Kind::Conflict;
 if((mask==1&&sign)||(mask==2&&!sign))return Kind::Supported;
 return Kind::Refuted;
}
void local(U seed){
 std::mt19937 rng(seed);std::array<U,7> counts{};U exact=0,proofs=0,rendered=0,base=0;
 std::vector<long long> ns;
 for(U w=0;w<512;w++){
  auto m=model();std::array<unsigned,7> direct{};
  // Different distribution from R09.3: explicitly exercise every four-valued mask.
  for(U a=1;a<=6;a++){
   direct[a]=rng()%4;
   if(direct[a]&1)add(m,a,true,1,2,6,1,0);
   if(direct[a]&2)add(m,a,false,1,2,6,1,1);
   // Distractors must not affect the current scope/day/asof.
   add(m,a,true,2,0,9,0,0);
   add(m,a,false,1,0,2,0,1);
   add(m,a,true,1,2,6,7,0);
  }
  std::array<unsigned,5> expected{};
  expected[1]=direct[1];expected[2]=direct[2];
  expected[3]=direct[3]|((direct[1]==1&&direct[2]==1&&direct[5]==1)?1u:0u);
  expected[4]=direct[4]|((expected[3]==1&&direct[6]==1)?2u:0u);
  auto size=m.mem.records.size();
  for(U a=1;a<=4;a++)for(bool sign:{false,true})for(bool explicit_ctx:{false,true}){
   // Hand-coded forms, not R09.1 renderer.
   std::string text;
   std::string neg=sign?"":" not";
   if(a<=2)text="Is "+std::string(a==1?"alpha":"beta")+neg+" active";
   else text="Does alpha"+neg+std::string(a==3?" support beta":" contain beta");
   if(explicit_ctx)text+=" within lab on day 3";
   text+="?";
   lang::InputContext c=explicit_ctx?lang::InputContext{}:lang::InputContext{{1,3},{}};
   auto start=Clock::now();auto r=respond(m,text,c,3,true);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());
   auto g=gold(expected[a],sign);req(r.kind==g,"heldout status");++exact;++counts[unsigned(r.kind)];
   auto b=respond(m,text,c,3,false);if(b.kind==g)++base;
   bool definitive=g==Kind::Supported||g==Kind::Refuted;
   req(bool(r.proof)==definitive&&bool(r.goal)==definitive,"proof presence");
   std::string prefix;
   if(g==Kind::Unknown)prefix="Insufficient evidence.";
   else if(g==Kind::Conflict)prefix="Conflicting evidence.";
   else if(g==Kind::Supported)prefix="Requested proposition is supported.";
   else prefix="Requested proposition is refuted.";
   if(definitive){
    req(r.goal->atom==a&&r.goal->pos==(expected[a]==1),"goal binding");
    req(m.verify(*r.goal,*r.proof,1,3,3),"recheck");
    std::set<U> seen;
    std::string exact_text=prefix+" Evidence:";
    std::vector<U> stack{r.proof->proof.at(*r.goal)};
    while(!stack.empty()){
     U i=stack.back();stack.pop_back();if(!seen.insert(i).second)continue;
     auto& n=r.proof->nodes.at(i);auto& record=m.mem.records.at(n.evidence);
     exact_text+=" ["+std::to_string(n.evidence)+":"+m.mem.sources.at(record.source).locator+"]";
     for(auto it=n.children.rbegin();it!=n.children.rend();++it)stack.push_back(*it);
    }
    req(r.text==exact_text,"rendered proof evidence");++proofs;
   }else req(r.text==prefix,"rendered status");
   ++rendered;req(m.mem.records.size()==size,"read-only count");
  }
 }
 std::sort(ns.begin(),ns.end());
 std::cout<<"worlds=512 queries="<<exact<<" exact="<<exact<<" direct_exact="<<base<<" unknown="<<counts[2]<<" supported="<<counts[3]<<" refuted="<<counts[4]<<" conflict="<<counts[5]<<" proofs="<<proofs<<" rendered="<<rendered<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';
 // Separate controls: never interpret a statement as newly acquired evidence.
 auto m=model();auto size=m.mem.records.size();lang::InputContext c{{1,3},{}};
 const std::vector<std::pair<std::string,Kind>> cases={
 {"Alpha supports beta.",Kind::Statement},{"Alpha is active and beta is active.",Kind::Statement},
 {"Is alpha active or beta active?",Kind::Unsupported},{"Does alpha support gamma?",Kind::Unsupported},
 {"Is station active?",Kind::Unsupported},{"Is it active?",Kind::Unsupported},
 {"Is alpha active",Kind::Unsupported},{"Is alpha active within ocean?",Kind::Unsupported},
 {"Is alpha active on day 36501?",Kind::Unsupported},{"Is alpha active and beta is active?",Kind::Unsupported},
 {"Does alpha not support beta?",Kind::Unknown},{"Is alpha active?",Kind::Unknown}};
 for(auto& [s,k]:cases){auto r=respond(m,s,c,3,true);req(r.kind==k&&!r.proof&&!r.goal,"control");req(m.mem.records.size()==size,"mutation");}
 std::cout<<"manual="<<cases.size()<<" PASS\n";
}
void external(const std::string& path){
 std::ifstream in(path);req(bool(in),"external input");
 U premises=0,conclusions=0,parsed_p=0,parsed_c=0,ground_p=0,ground_c=0,complete=0;
 bool group_ok=true;std::string line;
 // Only a coverage gate: no labels or formal annotations are supplied to this binary.
 while(std::getline(in,line)){
  req(line.size()>=2&&line[1]=='\t',"external format");
  auto d=lang::compose(line.substr(2),{{1,0},{}},2);
  bool parsed=d.status==lang::Status::Parsed;
  bool grounded=parsed&&std::all_of(d.frames.begin(),d.frames.end(),[](auto& f){return !f.question&&ground(f)!=0;});
  if(line[0]=='P'){++premises;parsed_p+=parsed;ground_p+=grounded;group_ok=group_ok&&grounded;}
  else if(line[0]=='C'){++conclusions;parsed_c+=parsed;ground_c+=grounded;complete+=group_ok&&grounded;group_ok=true;}
  else throw std::runtime_error("row type");
 }
 req(premises==1088&&conclusions==204,"external size");
 std::cout<<"folio_tasks="<<conclusions<<" premises="<<premises<<" parsed_premises="<<parsed_p<<" parsed_conclusions="<<parsed_c<<" grounded_premises="<<ground_p<<" grounded_conclusions="<<ground_c<<" fully_grounded="<<complete<<" end_to_end=NOT_RUN\n";
}
int main(int argc,char** argv){try{req(argc==3,"seed, external input");local(std::stoul(argv[1]));external(argv[2]);return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

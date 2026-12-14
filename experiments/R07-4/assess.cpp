#include "temporal_model.hpp"
#include <fstream>
#include <sstream>
#include <cstdlib>
using I=int;
Lit literal(I x){req(x!=0&&x>=-128&&x<=128,"literal range");return {U(x<0?-x:x),x>0};}
void add(Model& m,U atom,bool pos,U scope=1,U begin=0,U end=inf,U known=0,U src=0){m.mem.add({{atom,scope},src,begin,end,known,inf,pos});}
unsigned relative(unsigned x,Lit q){return q.pos?x:((x&1)*2+(x&2)/2);}
// Finite Boolean-model enumeration for the unary, universal fragment of the adapter.
unsigned classical(const Model& m,Lit goal){req(m.n<=20,"enumeration budget");bool yes=false,no=false;for(U bits=0;bits<(1u<<m.n);++bits){auto holds=[&](Lit l){return bool(bits&(1u<<(l.atom-1)))==l.pos;};bool ok=true;for(const auto& r:m.mem.records){if(r.key.first<=m.n&&!holds({r.key.first,r.positive})){ok=false;break;}}if(!ok)continue;for(const auto& rule:m.rules)if(std::all_of(rule.need.begin(),rule.need.end(),holds)&&!holds(rule.head)){ok=false;break;}if(!ok)continue;if(holds(goal))yes=true;else no=true;}return yes?(no?0:1):(no?2:3);}
void folio(){std::ifstream f("folio-input.txt");req(bool(f),"input");U id,n,fc,rc;I q,x;while(f>>id>>n>>q>>fc){Model m(n);m.mem.source("FOLIO annotated premises");for(U i=0;i<fc;i++){req(bool(f>>x),"fact");auto l=literal(x);req(l.atom<=n,"atom");add(m,l.atom,l.pos);}req(bool(f>>rc),"rules");for(U i=0;i<rc;i++){U len;req(bool(f>>len>>x)&&len>=2&&len<=9,"rule");auto h=literal(x);std::vector<Lit> need;for(U j=1;j<len;j++){req(bool(f>>x),"premise");need.push_back(literal(x));}auto r=m.rule(h,need);add(m,r,true);}auto l=literal(q);auto s=m.derive(1,0,0);auto mask=s.masks.at(l.atom);bool checked=mask==1||mask==2;bool verified=!checked||m.verify({l.atom,mask==1},s,1,0,0);req(verified,"FOLIO proof");std::cout<<id<<' '<<relative(unsigned(m.mem.query({l.atom,1},0,0).state()),l)<<' '<<relative(mask,l)<<' '<<classical(m,l)<<' '<<checked<<'\n';}req(f.eof(),"input end");}
struct Query{U scope,v,t;};
// Independent proof recheck against scan-derived current states and raw evidence.
bool proof_oracle(const Model& m,Lit goal,const Snapshot& old,Query q,const std::vector<unsigned>& masks){
 if(goal.atom==0||goal.atom>m.n||masks[goal.atom]!=bit(goal)||!old.proof.contains(goal))return false;
 auto live=[&](U id,U atom,bool sign){if(id>=m.mem.records.size())return false;const auto& r=m.mem.records[id];return r.key==Key{atom,q.scope}&&r.positive==sign&&r.begin<=q.v&&q.v<r.end&&r.known<=q.t&&q.t<r.withdrawn;};
 auto check=[&](auto&& self,U idx,Lit need,U parent)->bool{if(idx>=old.nodes.size()||idx>=parent||need.atom==0||need.atom>m.n||masks[need.atom]!=bit(need))return false;const auto& node=old.nodes[idx];if(node.lit!=need)return false;if(node.rule==inf)return node.children.empty()&&live(node.evidence,need.atom,need.pos);if(node.rule>=m.rules.size())return false;const auto& r=m.rules[node.rule];if(r.head!=need||node.children.size()!=r.need.size())return false;U key=m.n+node.rule+1;unsigned gate=0;for(U i=0;i<m.mem.records.size();i++){if(live(i,key,true))gate|=1;if(live(i,key,false))gate|=2;}if(gate!=1||!live(node.evidence,key,true))return false;for(U i=0;i<r.need.size();i++)if(!self(self,node.children[i],r.need[i],idx))return false;return true;};
 return check(check,old.proof.at(goal),goal,inf);
}
void times(const char* label,std::vector<long long>& ns){std::sort(ns.begin(),ns.end());std::cout<<label<<" n="<<ns.size()<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';}
long long since(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
void synthetic(U seed){std::mt19937 rng(seed);std::array<size_t,4> count{};size_t checks=0,directWrong=0,timelessWrong=0,directFalse=0,timelessFalse=0,proofs=0,stale=0,retained=0,skipped=0,unsupported=0;std::vector<long long> deriveTimes,scanTimes,proofTimes;size_t serialized=0,records=0,rules=0,antecedents=0;
 for(U w=0;w<60;w++){Model m(32);for(U i=0;i<4;i++)m.mem.source("s"+std::to_string(i));for(U a=2;a<=32;a++)for(U j=0;j<2;j++){std::vector<Lit> p;for(U i=0,len=1+rng()%3;i<len;i++)p.push_back({1+U(rng()%(a-1)),bool(rng()%2)});m.rule({a,bool(rng()%2)},p);}
 for(U i=0;i<250;i++){U begin=rng()%10,end=begin+1+rng()%6,known=rng()%12;auto id=m.mem.add({{1+U(rng()%(m.n+m.rules.size())),1+U(rng()%2)},U(rng()%4),begin,end,known,inf,bool(rng()%4)});if(rng()%5==0)m.mem.retract(id,known+U(rng()%4));}
 // Every world has a known gate observation for each rule; some overlap or expire.
 for(U j=0;j<m.rules.size();j++)add(m,m.n+j+1,true,1+U(rng()%2),U(rng()%5),8+U(rng()%8),U(rng()%4),U(rng()%4));
 Model timeless=m;for(auto& r:timeless.mem.records){r.begin=0;r.end=inf;r.known=0;r.withdrawn=inf;}
 // Count a specified exact logical wire representation: header n/counts 4x4; source len+bytes;
 // records 7 uint32 fields + sign byte; rules head uint32+sign+count uint32 and signed literals.
 records+=m.mem.records.size();rules+=m.rules.size();serialized+=16;for(const auto& s:m.mem.sources)serialized+=4+s.locator.size();serialized+=m.mem.records.size()*29;for(const auto& r:m.rules){antecedents+=r.need.size();serialized+=9+r.need.size()*5;}
 for(U j=0;j<100;j++){Query q{1+U(rng()%2),U(rng()%16),U(rng()%16)};auto start=Clock::now();auto snap=m.derive(q.scope,q.v,q.t);deriveTimes.push_back(since(start));start=Clock::now();auto ref=reference(m,q.scope,q.v,q.t);scanTimes.push_back(since(start));req(snap.masks==ref,"state mismatch");auto old=timeless.derive(q.scope,0,0);std::vector<Lit> candidates;
 for(U a=1;a<=m.n;a++){unsigned v=ref[a],d=unsigned(m.mem.query({a,q.scope},q.v,q.t).state()),b=old.masks[a];++checks;++count[v];directWrong+=d!=v;timelessWrong+=b!=v;directFalse+=(d==1||d==2)&&d!=v;timelessFalse+=(b==1||b==2)&&b!=v;if(v==1||v==2)candidates.push_back({a,v==1});}
 if(candidates.empty()){++skipped;continue;}auto l=candidates[rng()%candidates.size()];req(proof_oracle(m,l,snap,q,ref),"independent current proof");start=Clock::now();bool ok=m.verify(l,snap,q.scope,q.v,q.t);proofTimes.push_back(since(start));req(ok,"current proof");++proofs;Query later{q.scope,q.v,q.t+1};auto future=reference(m,later.scope,later.v,later.t);bool expected=proof_oracle(m,l,snap,later,future),actual=m.verify(l,snap,later.scope,later.v,later.t);req(expected==actual,"independent stale proof");if(actual)++retained;else ++stale;unsupported+=future[l.atom]!=bit(l);
 }}
 std::cout<<"seed="<<seed<<" worlds=60 snapshots=6000 checks="<<checks<<" states="<<count[0]<<'/'<<count[1]<<'/'<<count[2]<<'/'<<count[3]<<" direct_wrong="<<directWrong<<" timeless_wrong="<<timelessWrong<<" direct_false_assertions="<<directFalse<<" timeless_false_assertions="<<timelessFalse<<" proof_checks="<<proofs<<" skipped_no_proof="<<skipped<<" stale_rejected="<<stale<<" retained="<<retained<<" goal_support_lost="<<unsupported<<" PASS\n";
 times("derive_all_32_with_proofs",deriveTimes);times("scan_all_32_states_only",scanTimes);times("verify_one_proof_including_rederive",proofTimes);std::cout<<"record_count="<<records<<" rule_count="<<rules<<" antecedents="<<antecedents<<" logical_wire_bytes_calculated="<<serialized<<" (not serialized; excludes index, code and runtime)\n";
}
int main(int argc,char** argv){try{req(argc>=2,"mode");if(std::string(argv[1])=="folio")folio();else{req(argc==3&&std::string(argv[1])=="synthetic","mode");auto v=std::stoull(argv[2]);req(v<=inf,"seed");synthetic(U(v));}return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

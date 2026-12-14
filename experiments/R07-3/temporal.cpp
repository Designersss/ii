#define main evidence_experiment_main
#include "evidence.cpp"
#undef main
#include <set>
struct Lit{U atom;bool pos;auto operator<=>(const Lit&)const=default;};
struct Rule{Lit head;std::vector<Lit> need;};
struct Node{Lit lit;U evidence,rule;std::vector<U> children;};
struct Snapshot{std::vector<unsigned> masks;std::vector<Node> nodes;std::map<Lit,U> proof;};
unsigned bit(Lit l){return l.pos?1:2;}
struct Model{
 U n;Memory mem;std::vector<Rule> rules;
 explicit Model(U count):n(count){req(n>0&&n<=128,"atom count");}
 U rule(Lit h,std::vector<Lit> p){req(h.atom&&h.atom<=n&&!p.empty()&&p.size()<=8,"rule head");for(auto l:p)req(l.atom&&l.atom<h.atom,"rule must point upward");req(rules.size()<128,"rule capacity");rules.push_back({h,std::move(p)});return n+U(rules.size());}
 Snapshot derive(U scope,U v,U t)const{
  Snapshot s;s.masks.resize(n+1);auto insert=[&](Node x){s.masks[x.lit.atom]|=bit(x.lit);if(!s.proof.contains(x.lit)){s.proof[x.lit]=U(s.nodes.size());s.nodes.push_back(std::move(x));}};
  for(U a=1;a<=n;a++){
   auto facts=mem.query({a,scope},v,t);if(!facts.pos.empty())insert({{a,true},facts.pos.front(),inf,{}});if(!facts.neg.empty())insert({{a,false},facts.neg.front(),inf,{}});
   for(U i=0;i<rules.size();i++){const auto& r=rules[i];if(r.head.atom!=a)continue;auto gate=mem.query({n+i+1,scope},v,t);if(gate.state()!=State::Supported)continue;
    std::vector<U> ch;bool ok=true;for(auto l:r.need){if(s.masks[l.atom]!=bit(l)){ok=false;break;}ch.push_back(s.proof.at(l));}if(ok)insert({r.head,gate.pos.front(),i,std::move(ch)});
   }
  }return s;
 }
 // Verify a previously issued DAG using current states, not the old snapshot's masks.
 bool verify(Lit goal,const Snapshot& old,U scope,U v,U t)const{
  auto cur=derive(scope,v,t);if(!goal.atom||goal.atom>n||cur.masks[goal.atom]!=bit(goal)||!old.proof.contains(goal))return false;
  std::vector<bool> valid(old.nodes.size());for(U i=0;i<old.nodes.size();i++){const auto& x=old.nodes[i];if(!x.lit.atom||x.lit.atom>n||cur.masks[x.lit.atom]!=bit(x.lit))continue;
   if(x.rule==inf){valid[i]=x.children.empty()&&mem.verifies({x.lit.atom,scope},v,t,x.evidence,x.lit.pos);continue;}
   if(x.rule>=rules.size())continue;
   const auto& r=rules[x.rule];if(r.head!=x.lit||r.need.size()!=x.children.size()||mem.query({n+x.rule+1,scope},v,t).state()!=State::Supported||!mem.verifies({n+x.rule+1,scope},v,t,x.evidence,true))continue;
   bool ok=true;for(U j=0;j<x.children.size();j++){U c=x.children[j];if(c>=i||!valid[c]||old.nodes[c].lit!=r.need[j]){ok=false;break;}}valid[i]=ok;
  }U i=old.proof.at(goal);return i<valid.size()&&valid[i]&&old.nodes[i].lit==goal;
 }
};
// Separate scan oracle: enumerate possible signs atom by atom, using raw records.
std::vector<unsigned> reference(const Model& m,U scope,U v,U t){
 std::vector<unsigned> direct(m.n+m.rules.size()+1),out(m.n+1);for(const auto& r:m.mem.records)if(r.key.second==scope&&r.known<=t&&t<r.withdrawn&&r.begin<=v&&v<r.end)direct.at(r.key.first)|=r.positive?1:2;
 for(U a=1;a<=m.n;a++){out[a]=direct[a];for(bool sign:{false,true})for(U j=0;j<m.rules.size();j++){auto& r=m.rules[j];if(r.head!=Lit{a,sign}||direct[m.n+j+1]!=1)continue;bool pass=std::all_of(r.need.begin(),r.need.end(),[&](Lit l){return out.at(l.atom)==bit(l);});if(pass)out[a]|=sign?1:2;}}
 return out;
}
void manual(){Model m(4);U a=m.mem.source("synthetic-A"),b=m.mem.source("synthetic-B");auto add=[&](U atom,U src,bool sign=true,U end=inf,U scope=1){return m.mem.add({{atom,scope},src,0,end,0,inf,sign});};U r=m.rule({3,true},{{1,true},{2,false}}),s=m.rule({3,true},{{1,true}}),z=m.rule({4,true},{{3,true}});U f=add(1,a);add(1,b);add(2,a,false);add(r,a,true,5);add(s,b);add(z,a);auto old=m.derive(1,1,1);req(m.verify({4,true},old,1,1,1),"original");m.mem.retract(f,2);req(!m.verify({4,true},old,1,1,2),"old source");auto fresh=m.derive(1,1,2);req(m.verify({4,true},fresh,1,1,2),"alternative source");req(!m.verify({4,true},fresh,1,5,2),"expired rule");auto later=m.derive(1,5,2);req(m.verify({4,true},later,1,5,2),"alternative rule");auto forged=later;forged.nodes[forged.proof.at({4,true})].children={999};req(!m.verify({4,true},forged,1,5,2)&&m.verify({4,true},later,1,5,2),"forged proof");add(3,a,false);req(m.derive(1,5,2).masks[3]==3&&m.derive(1,5,2).masks[4]==0,"conflict blocks propagation");req(!m.verify({4,true},later,1,5,2),"conflict invalidates proof");req(m.derive(2,5,2).masks[4]==0,"scope");bool rejected=false;try{m.rule({1,true},{{4,true}});}catch(const std::runtime_error&){rejected=true;}req(rejected,"cycle restriction");Model q(2);auto src=q.mem.source("gate-source");auto gate=q.rule({2,false},{{1,true}});q.mem.add({{1,1},src,0,inf,0,inf,true});q.mem.add({{gate,1},src,0,inf,0,inf,true});auto neg=q.derive(1,1,1);req(neg.masks[2]==2&&q.verify({2,false},neg,1,1,1),"negative derivation");q.mem.add({{gate,1},src,0,inf,2,inf,false});req(q.derive(1,1,2).masks[2]==0&&!q.verify({2,false},neg,1,1,2),"rule conflict");req(q.verify({2,false},neg,1,1,1),"historical proof");}
int main(){try{manual();std::mt19937 rng(70703);std::array<size_t,4> count{};size_t checks=0,proofs=0,oldChecks=0,stale=0,retained=0;auto start=Clock::now();for(U w=0;w<40;w++){Model m(16);for(U i=0;i<4;i++)m.mem.source("synthetic-"+std::to_string(i));for(U a=2;a<=16;a++)for(U j=0;j<2;j++)m.rule({a,bool(rng()%2)},{{1+U(rng()%(a-1)),bool(rng()%2)},{1+U(rng()%(a-1)),bool(rng()%2)}});for(U i=0;i<140;i++){U begin=rng()%5,end=begin+1+rng()%5,known=rng()%6;auto id=m.mem.add({{1+U(rng()%(m.n+m.rules.size())),1+U(rng()%2)},U(rng()%4),begin,end,known,inf,bool(rng()%4)});if(rng()%5==0)m.mem.retract(id,known+U(rng()%3));}
 for(U scope=1;scope<=2;scope++)for(U v=0;v<8;v++)for(U t=0;t<8;t++){auto s=m.derive(scope,v,t);auto ref=reference(m,scope,v,t);req(s.masks==ref,"oracle");for(U a=1;a<=m.n;a++){++checks;++count[s.masks[a]];if(s.masks[a]==1||s.masks[a]==2){Lit l{a,s.masks[a]==1};req(m.verify(l,s,scope,v,t),"proof");++proofs;if(t<7){++oldChecks;if(m.verify(l,s,scope,v,t+1))++retained;else ++stale;}}}}
 }
 std::cout<<"worlds=40 status_checks="<<checks<<" unknown="<<count[0]<<" supported="<<count[1]<<" refuted="<<count[2]<<" conflict="<<count[3]<<" proof_checks="<<proofs<<" next_time_checks="<<oldChecks<<" retained="<<retained<<" rejected="<<stale<<" controls=PASS PASS\n";
 std::cout<<"elapsed_ms="<<std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-start).count()<<'\n';return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

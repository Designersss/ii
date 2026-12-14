#include <algorithm>
#include <chrono>
#include <cstdint>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <tuple>
#include <vector>
using U=uint32_t; using K=std::tuple<U,U,U>; using Clock=std::chrono::steady_clock;
void req(bool v,const char* m){if(!v)throw std::runtime_error(m);}
struct Evidence{U pos=0,neg=0; auto operator<=>(const Evidence&)const=default;};
struct Edit{K k; U bit; bool positive,add;};
struct Edge{K k; U bit;}; using Proof=std::vector<Edge>;
enum State{Unknown,Positive,Negative,Conflict};
struct Result{State state; Proof proof;};
struct Graph{
 std::map<K,Evidence> facts;
 Evidence get(K k)const{auto i=facts.find(k);return i==facts.end()?Evidence{}:i->second;}
 static void validate(Edit e){auto [p,s,o]=e.k;req((p==31||p==279)&&s&&o&&e.bit&&e.bit<=128&&!(e.bit&(e.bit-1)),"edit range");}
 void edit(Edit e){validate(e);auto v=get(e.k);U& m=e.positive?v.pos:v.neg;m=e.add?m|e.bit:m&~e.bit;if(v.pos||v.neg)facts[e.k]=v;else facts.erase(e.k);}
 Proof prove(K target)const{
  auto [p,s,o]=target;std::deque<std::pair<U,Proof>> q;std::set<U> seen;
  auto visit=[&](U prop,U from,const Proof& prior)->Proof{
   auto i=facts.lower_bound({prop,from,0});for(;i!=facts.end();++i){auto [r,a,b]=i->first;if(r!=prop||a!=from)break;auto v=i->second;if(!v.pos||v.neg)continue;
    auto path=prior;path.push_back({i->first,v.pos&(~v.pos+1)});if(b==o)return path;if(seen.insert(b).second)q.emplace_back(b,std::move(path));}
   return {};
  };
  auto path=visit(p,s,{});if(!path.empty())return path;
  while(!q.empty()){auto [v,prior]=std::move(q.front());q.pop_front();path=visit(279,v,prior);if(!path.empty())return path;}
  return {};
 }
 Result answer(K k)const{auto v=get(k);if(v.pos&&v.neg)return {Conflict,{}};auto path=prove(k);if(v.neg)return {path.empty()?Negative:Conflict,{}};return path.empty()?Result{Unknown,{}}:Result{Positive,std::move(path)};}
 bool verify(K target,const Proof& proof)const{
  if(proof.empty()||get(target).neg)return false;
  auto [p,s,o]=target;U from=s;for(size_t i=0;i<proof.size();++i){auto [r,a,b]=proof[i].k;auto v=get(proof[i].k);U bit=proof[i].bit;if(r!=(i?279:p)||a!=from||!bit||(bit&(bit-1))||!(v.pos&bit)||v.neg)return false;from=b;}return from==o;
 }
};
struct Journal{
 Graph graph;std::string file,id;
 Journal(Graph base,std::string path,std::string base_id):graph(std::move(base)),file(std::move(path)),id(std::move(base_id)){
  if(!std::filesystem::exists(file)){std::ofstream f(file);f<<"II66D "<<id<<'\n';f.flush();req(bool(f),"header write");}
  std::ifstream f(file);std::string line;req(bool(std::getline(f,line))&&line=="II66D "+id,"base identity");
  while(std::getline(f,line)){std::istringstream is(line);U p,s,o,bit,sign,add;std::string tail;req(bool(is>>p>>s>>o>>bit>>sign>>add)&&!(is>>tail)&&sign<=1&&add<=1,"journal record");graph.edit({{p,s,o},bit,bool(sign),bool(add)});}
  req(f.eof(),"journal read");
 }
 void edit(Edit e){Graph::validate(e);auto [p,s,o]=e.k;std::ofstream f(file,std::ios::app);f<<p<<' '<<s<<' '<<o<<' '<<e.bit<<' '<<e.positive<<' '<<e.add<<'\n';f.flush();req(bool(f),"journal append");graph.edit(e);}
};
Graph load(){Graph g;std::ifstream f("projection.tsv");U p,s,o,m;while(f>>p>>s>>o>>m){req(m&&m<32&&!g.facts.contains({p,s,o}),"source record");for(U b=1;b<32;b*=2)if(m&b)g.edit({{p,s,o},b,true,true});}req(f.eof()&&g.facts.size()==688,"source count");return g;}
std::set<K> closure(const Graph& g){
 std::set<K> edges,all;for(auto [k,v]:g.facts)if(v.pos&&!v.neg)edges.insert(k);all=edges;
 for(bool change=true;change;){change=false;auto prev=all;for(auto [p,s,o]:prev)for(auto [r,a,b]:edges)if(r==279&&o==a)change|=all.emplace(p,s,b).second;}
 return all;
}
State expected(const Graph& g,const std::set<K>& c,K k){auto v=g.get(k);bool pos=v.pos||c.contains(k);return v.neg?(pos?Conflict:Negative):(pos?Positive:Unknown);}
size_t compare(const Graph& g,const std::set<K>& keys){auto c=closure(g);auto all=keys;for(auto k:c)all.insert(k);for(auto [k,v]:g.facts)all.insert(k);for(auto k:all){auto a=g.answer(k);req(a.state==expected(g,c,k),"oracle status");req(a.state==Positive?g.verify(k,a.proof):a.proof.empty(),"proof");}return all.size();}
void controls(){
 Graph g;auto add=[&](K k,U b=1,bool pos=true){g.edit({k,b,pos,true});};auto del=[&](K k,U b=1,bool pos=true){g.edit({k,b,pos,false});};K a{279,10,11},b{279,11,13},c{279,10,12},d{279,12,13},t{279,10,13};add(a);add(a,2);add(b);add(c);add(d);auto old=g.answer(t);req(old.state==Positive&&g.verify(t,old.proof),"alternate base");del(a);req(!g.verify(t,old.proof)&&g.answer(t).state==Positive,"source withdrawal");del(a,2);req(g.answer(t).state==Positive,"alternate path");add(c,4,false);req(g.answer(c).state==Conflict&&g.answer(t).state==Unknown,"premise conflict");del(c,4,false);req(g.answer(t).state==Positive,"restore premise");add(t,4,false);req(g.answer(t).state==Conflict,"derived conflict");del(d);req(g.answer(t).state==Negative,"negative only");del(t,4,false);req(g.answer(t).state==Unknown,"unknown");add(d);add({279,13,10});req(g.answer({279,10,10}).state==Positive,"cycle");add({31,20,10});req(g.answer({31,20,13}).state==Positive,"instance path");auto bad=g.answer({31,20,13}).proof;bad[0].bit=8;req(!g.verify({31,20,13},bad),"forged source");req(!g.verify({31,20,13},{}),"empty proof");bool rejected=false;try{g.edit({a,3,true,true});}catch(const std::runtime_error&){rejected=true;}req(rejected,"bad source bit");
}
int main(){try{
 controls();auto base=load();auto orig=closure(base);std::set<K> targets;std::set<U> ids;std::vector<K> inferred;
 for(auto [k,v]:base.facts){auto [p,s,o]=k;ids.insert(s);ids.insert(o);targets.insert(k);}for(auto k:orig){targets.insert(k);if(!base.get(k).pos)inferred.push_back(k);}req(inferred.size()==52,"derived count");
 size_t initial=0;for(U p:{31u,279u})for(U s:ids)for(U o:ids){K k{p,s,o};auto a=base.answer(k);req(a.state==expected(base,orig,k),"full domain");req(a.state==Positive?base.verify(k,a.proof):a.proof.empty(),"full proof");++initial;}
 const std::string file="edits.log",id="6fef527e354a5f4e3e44510b1b9d816acb8aecf8";req(!std::filesystem::exists(file),"use fresh working directory");Journal j(base,file,id);size_t header=std::filesystem::file_size(file);size_t checks=0,revoked=0,alternates=0,edits=0;long long ns=0;
 for(K k:inferred){auto old=j.graph.answer(k);req(old.state==Positive&&j.graph.verify(k,old.proof),"old proof");auto edge=old.proof.front();auto start=Clock::now();j.edit({edge.k,edge.bit,true,false});ns+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();edits++;req(!j.graph.verify(k,old.proof),"stale proof accepted");auto a=j.graph.answer(k);if(a.state==Positive)alternates++;else revoked++;checks+=compare(j.graph,targets);j.edit({edge.k,edge.bit,true,true});edits++;checks+=compare(j.graph,targets);req(j.graph.facts==base.facts,"restore");}
 K k=inferred.front();j.edit({k,32,false,true});edits++;req(j.graph.answer(k).state==Conflict,"negative evidence");checks+=compare(j.graph,targets);Journal reopened(base,file,id);req(reopened.graph.facts==j.graph.facts,"replay");checks+=compare(reopened.graph,targets);
 bool bad=false;try{Journal wrong(base,file,"other");}catch(const std::runtime_error&){bad=true;}req(bad,"wrong base accepted");std::ofstream corrupt("bad.log");corrupt<<"II66D "<<id<<"\n31 1\n";corrupt.close();bad=false;try{Journal broken(base,"bad.log",id);}catch(const std::runtime_error&){bad=true;}req(bad,"malformed accepted");
 std::cout<<"source="<<base.facts.size()<<" entities="<<ids.size()<<" derived="<<inferred.size()<<" all_pair_checks="<<initial<<" revision_checks="<<checks<<" stale_proofs_rejected="<<inferred.size()<<" revoked="<<revoked<<" alternate="<<alternates<<" edits="<<edits<<" journal_bytes="<<std::filesystem::file_size(file)<<" header_bytes="<<header<<" retract_total_ns="<<ns<<" controls=PASS replay=PASS PASS\n";
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

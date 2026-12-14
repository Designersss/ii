#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using U=uint32_t; using Clock=std::chrono::steady_clock;
constexpr U inf=std::numeric_limits<U>::max();
void req(bool b,const char* msg){if(!b)throw std::runtime_error(msg);}
using Key=std::pair<U,U>; // proposition, exact context
struct Source{std::string locator;};
struct Record{Key key;U source,begin,end,known,withdrawn;bool positive;};
enum class State{Unknown,Supported,Refuted,Conflict};
struct Answer{std::vector<U> pos,neg,expired,future,withdrawn;auto operator<=>(const Answer&)const=default;
 State state()const{return State(unsigned(!pos.empty())+2*unsigned(!neg.empty()));}};
struct Memory{
 std::vector<Source> sources;std::vector<Record> records;std::map<Key,std::vector<U>> index;
 U source(std::string s){req(!s.empty(),"empty locator");for(U i=0;i<sources.size();++i)if(sources[i].locator==s)return i;req(sources.size()<inf,"source capacity");sources.push_back({std::move(s)});return U(sources.size()-1);}
 U add(Record r){req(r.key.first&&r.key.second&&r.source<sources.size()&&r.begin<r.end&&r.known<inf&&r.withdrawn==inf&&records.size()<inf,"invalid record");U id=U(records.size());records.push_back(r);index[r.key].push_back(id);return id;}
 void retract(U id,U t){req(id<records.size()&&t>=records[id].known&&t<inf&&records[id].withdrawn==inf,"invalid retraction");records[id].withdrawn=t;}
 Answer query(Key k,U valid,U asof)const{req(valid<inf&&asof<inf,"invalid time");Answer a;auto it=index.find(k);if(it==index.end())return a;
  for(U id:it->second){const auto& r=records[id];if(r.known>asof)continue;if(r.withdrawn<=asof)a.withdrawn.push_back(id);else if(valid<r.begin)a.future.push_back(id);else if(valid>=r.end)a.expired.push_back(id);else (r.positive?a.pos:a.neg).push_back(id);}return a;}
 bool verifies(Key k,U valid,U asof,U id,bool sign)const{if(id>=records.size())return false;auto a=query(k,valid,asof);const auto& ids=sign?a.pos:a.neg;return std::binary_search(ids.begin(),ids.end(),id);}
};
// Independent scan: partition known, matching records by mutually exclusive conditions.
Answer oracle(const Memory& m,Key k,U valid,U asof){Answer a;for(U i=0;i<m.records.size();++i){const auto& r=m.records[i];if(r.key!=k||asof<r.known)continue;const bool live=asof<r.withdrawn;
 if(live&&r.begin<=valid&&valid<r.end){if(r.positive)a.pos.push_back(i);else a.neg.push_back(i);}
 if(live&&r.end<=valid)a.expired.push_back(i);
 if(live&&valid<r.begin)a.future.push_back(i);
 if(!live)a.withdrawn.push_back(i);}return a;}
void controls(){Memory m;auto a=m.source("source-A"),b=m.source("source-B");req(m.source("source-A")==a,"source identity");Key k{1,1};auto x=m.add({k,a,2,6,3,inf,true});auto y=m.add({k,b,4,8,5,inf,false});
 req(m.query(k,4,2)==Answer{},"no future knowledge");req(m.query(k,1,3).future==std::vector<U>{x},"future validity");req(m.query(k,2,3).state()==State::Supported,"inclusive begin");req(m.query(k,4,5).state()==State::Conflict,"overlap");req(m.query(k,6,5).state()==State::Refuted,"exclusive end");req(m.query(k,8,5).expired==std::vector<U>({x,y}),"expiry");req(m.query({1,2},4,5)==Answer{},"scope");m.retract(x,7);req(m.query(k,4,6).state()==State::Conflict,"historical knowledge");req(m.query(k,4,7).state()==State::Refuted&&m.query(k,4,7).withdrawn==std::vector<U>{x},"withdrawal boundary");req(m.verifies(k,4,6,x,true)&&!m.verifies(k,4,7,x,true)&&!m.verifies(k,4,6,x,false)&&!m.verifies({2,1},4,6,x,true),"evidence verification");auto z=m.add({k,a,8,inf,9,inf,true});req(m.verifies(k,100,9,z,true),"explicit open end");req(m.query(k,8,8).state()==State::Unknown,"late observation");
 unsigned rejected=0;auto bad=[&](auto f){try{f();}catch(const std::runtime_error&){++rejected;}};bad([&]{m.add({k,999,1,2,1,inf,true});});bad([&]{m.add({k,a,2,2,1,inf,true});});bad([&]{m.retract(x,8);});bad([&]{m.retract(z,8);});bad([&]{m.source("");});bad([&]{m.query(k,inf,1);});bad([&]{m.add({{0,1},a,1,2,1,inf,true});});req(rejected==7,"invalid controls");}
int main(){try{controls();Memory m;for(U i=0;i<8;i++)m.source("synthetic-source-"+std::to_string(i));std::mt19937 rng(70701);for(U i=0;i<1000;i++){U begin=rng()%10,end=begin+1+rng()%5,known=rng()%12;auto id=m.add({{1+U(rng()%64),1+U(rng()%3)},U(rng()%8),begin,end,known,inf,bool(rng()%2)});if(rng()%4==0)m.retract(id,known+U(rng()%5));}
 std::array<size_t,4> counts{};size_t checks=0,proofs=0;for(U c=1;c<=64;c++)for(U s=1;s<=3;s++)for(U v=0;v<16;v++)for(U t=0;t<16;t++){Key k{c,s};auto a=m.query(k,v,t);req(a==oracle(m,k,v,t),"oracle mismatch");++checks;++counts[unsigned(a.state())];for(auto id:a.pos){req(m.verifies(k,v,t,id,true),"positive witness");++proofs;}for(auto id:a.neg){req(m.verifies(k,v,t,id,false),"negative witness");++proofs;}}
 std::cout<<"records="<<m.records.size()<<" sources="<<m.sources.size()<<" keys="<<m.index.size()<<" queries="<<checks<<" unknown="<<counts[0]<<" supported="<<counts[1]<<" refuted="<<counts[2]<<" conflict="<<counts[3]<<" witness_checks="<<proofs<<" controls=PASS invalid=7 PASS\n";
 struct Query{Key k;U valid,asof;};std::vector<Query> qs;for(int i=0;i<20000;i++)qs.push_back({{1+U(rng()%64),1+U(rng()%3)},U(rng()%16),U(rng()%16)});
 for(bool indexed:{false,true}){std::vector<long long> batches;size_t checksum=0;for(int r=0;r<5;r++){auto start=Clock::now();size_t sum=0;for(auto q:qs){auto a=indexed?m.query(q.k,q.valid,q.asof):oracle(m,q.k,q.valid,q.asof);sum+=unsigned(a.state())+a.pos.size()+a.neg.size()+a.expired.size()+a.future.size()+a.withdrawn.size();}batches.push_back(std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-start).count());if(r)req(sum==checksum,"checksum");else checksum=sum;}
 std::vector<long long> ns;for(auto q:qs){auto start=Clock::now();auto a=indexed?m.query(q.k,q.valid,q.asof):oracle(m,q.k,q.valid,q.asof);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());req(a==oracle(m,q.k,q.valid,q.asof),"timed query");}std::sort(ns.begin(),ns.end());std::cout<<(indexed?"indexed":"scan")<<" batch_us=";for(auto v:batches)std::cout<<v<<',';std::cout<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<" checksum="<<checksum<<'\n';}
 size_t ids=0;for(const auto& [k,v]:m.index){(void)k;ids+=v.size();}std::cout<<"record_bytes="<<sizeof(Record)<<" record_payload="<<sizeof(Record)*m.records.size()<<" index_id_payload="<<ids*sizeof(U)<<" index_keys="<<m.index.size()<<" (excludes containers and source strings)\n";
 return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

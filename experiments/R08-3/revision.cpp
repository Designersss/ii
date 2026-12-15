#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using U=uint32_t;using I=int64_t;using Clock=std::chrono::steady_clock;
void req(bool b,const char* s){if(!b)throw std::runtime_error(s);}
enum Status{Value,Unknown,Positive,Negative,Conflict,Budget,Unsupported,Rejected,Incomplete};
enum Method{Recall,Compute,Full,Reduced,Local,Fetch};
constexpr U flag(Method m){return 1u<<m;}constexpr U all=63;
struct Limits{U calls,assignments,records;};
struct Result{Status status=Unsupported;std::optional<I> value;U calls=0,assignments=0,records=0,attempted=0;};
void finish(Result& r,Status s,std::optional<I> v={}){r.status=s;r.value=v;}
bool allowed(U mask,Method m){return mask&flag(m);}
bool start(Result& r,Limits b,Method m){req(!(r.attempted&flag(m)),"repeat method");r.attempted|=flag(m);if(r.calls>=b.calls){finish(r,Budget);return false;}++r.calls;return true;}
struct Number{I a,b;std::optional<I> cached;U mask;Limits lim;};
Result number(const Number& q,U mode){Result r;bool rec=q.cached&&allowed(q.mask,Recall),calc=allowed(q.mask,Compute);bool first=rec&&!(mode==2&&calc);if(first){if(!start(r,q.lim,Recall))return r;I c=*q.cached;if(c==q.a+q.b){finish(r,Value,c);return r;}finish(r,Rejected);if(mode!=1||!calc)return r;}
 if(calc){if(start(r,q.lim,Compute))finish(r,Value,q.a+q.b);}return r;}
struct Rule{int a,b,head;};
struct Logic{U n;std::vector<int> facts;std::vector<Rule> rules;int goal;U mask;Limits lim;};
U index(int l){return U(l<0?-l:l)-1;}
bool holds(U x,int l){return bool(x&(1u<<index(l)))==(l>0);}
Status state(U signs){return signs==0?Conflict:signs==3?Unknown:signs==1?Positive:Negative;}
void enumerate(const Logic& q,Result& r,bool reduced){Method m=reduced?Reduced:Full;U total=1u<<q.n;U free=total-1,ones=0;
 if(!reduced){req(!(r.attempted&flag(m)),"repeat full");if(total>q.lim.assignments-r.assignments){r.attempted|=flag(m);finish(r,Budget);return;}}
 if(!start(r,q.lim,m))return;
 if(reduced){U zero=0;for(int l:q.facts)(l>0?ones:zero)|=1u<<index(l);if(ones&zero){finish(r,Conflict);return;}free&=~(ones|zero);total=1u<<std::popcount(free);if(total>q.lim.assignments-r.assignments){finish(r,Budget);return;}}
 U signs=0;for(U bits=free;;bits=(bits-1)&free){U x=ones|bits;++r.assignments;bool ok=true;if(!reduced)for(int l:q.facts)if(!holds(x,l)){ok=false;break;}if(ok)for(auto rule:q.rules)if(holds(x,rule.a)&&holds(x,rule.b)&&!holds(x,rule.head)){ok=false;break;}if(ok)signs|=holds(x,q.goal)?1:2;if(!bits)break;}
 finish(r,state(signs));}
Result logic(const Logic& q,U mode){Result r;bool f=allowed(q.mask,Full),s=allowed(q.mask,Reduced);if(s&&(mode==2||!f)){enumerate(q,r,true);return r;}if(!f)return r;enumerate(q,r,false);if(mode==1&&r.status==Budget&&s&&r.calls<q.lim.calls)enumerate(q,r,true);return r;}
struct Record{U key,scope,begin,end,known,withdrawn;bool pos;};
struct Evidence{U key,scope,v,t;bool complete;std::vector<Record> local,extra;U mask;Limits lim;};
U scan(const Evidence& q,const std::vector<Record>& rows){U s=0;for(auto x:rows)if(x.key==q.key&&x.scope==q.scope&&x.begin<=q.v&&q.v<x.end&&x.known<=q.t&&q.t<x.withdrawn)s|=x.pos?1:2;return s;}
Status evidence_state(U s){return s==0?Unknown:s==3?Conflict:s==1?Positive:Negative;}
Result evidence(const Evidence& q,U mode){Result r;if(!allowed(q.mask,Local))return r;U n=U(q.local.size()),k=U(q.extra.size());
 if(mode==2&&!q.complete){if(!allowed(q.mask,Fetch)){finish(r,Incomplete);return r;}if(q.lim.calls<2||q.lim.records<n+k){finish(r,Budget);return r;}}
 if(q.lim.records<n){finish(r,Budget);return r;}if(!start(r,q.lim,Local))return r;r.records+=n;U signs=scan(q,q.local);
 if(q.complete){finish(r,evidence_state(signs));return r;}
 if(mode==0||!allowed(q.mask,Fetch)){finish(r,Incomplete);return r;}
 if(q.lim.records-r.records<k){finish(r,Budget);return r;}if(!start(r,q.lim,Fetch))return r;r.records+=k;finish(r,evidence_state(signs|scan(q,q.extra)));return r;}
// Independent finite truth-table oracle using Boolean vectors, no reduction.
Status oracle(const Logic& q){U signs=0;std::vector<bool> bits(q.n);auto rec=[&](auto&& self,U i)->void{if(i<q.n){bits[i]=false;self(self,i+1);bits[i]=true;self(self,i+1);return;}auto h=[&](int l){return bits.at(index(l))==(l>0);};if(!std::all_of(q.facts.begin(),q.facts.end(),h))return;for(auto r:q.rules)if(h(r.a)&&h(r.b)&&!h(r.head))return;signs|=h(q.goal)?1:2;};rec(rec,0);return state(signs);}
Status oracle(const Evidence& q){bool pos=false,neg=false;auto read=[&](const auto& rows){for(auto x:rows){if(x.key!=q.key||x.scope!=q.scope||q.v<x.begin||x.end<=q.v||q.t<x.known||x.withdrawn<=q.t)continue;if(x.pos)pos=true;else neg=true;}};read(q.local);if(!q.complete)read(q.extra);return evidence_state(U(pos)+2*U(neg));}
struct Stats{U exact=0,wrong=0,decisive=0;std::array<U,9> statuses{};uint64_t calls=0,assignments=0,records=0,attempts=0;};
template<class T,class F,class O>void evaluate(const char* label,const std::vector<T>& tasks,F solve,O expected){std::vector<Result> refs;for(const auto& q:tasks)refs.push_back(expected(q));for(U mode=0;mode<3;mode++){Stats s;std::vector<long long> ns;for(U i=0;i<tasks.size();i++){const auto& q=tasks[i];auto t=Clock::now();auto r=solve(q,mode);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count());req(r.calls<=q.lim.calls&&r.assignments<=q.lim.assignments&&r.records<=q.lim.records,"budget");req(bool(r.value)==(r.status==Value)&&!(r.attempted&~q.mask),"value or permission");++s.statuses[r.status];s.calls+=r.calls;s.assignments+=r.assignments;s.records+=r.records;s.attempts+=std::popcount(r.attempted);if(r.status==refs[i].status&&r.value==refs[i].value){++s.exact;s.decisive+=r.status==Value||r.status==Positive||r.status==Negative;}else if(r.status<=Conflict)++s.wrong;}
 req(!s.wrong,"wrong substantive result");std::sort(ns.begin(),ns.end());std::cout<<label<<" mode="<<mode<<" n="<<tasks.size()<<" exact="<<s.exact<<" decisive="<<s.decisive<<" wrong="<<s.wrong<<" statuses=";for(auto x:s.statuses)std::cout<<x<<',';std::cout<<" calls="<<s.calls<<" assignments="<<s.assignments<<" records="<<s.records<<" attempts="<<s.attempts<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';}}
int main(int argc,char** argv){try{req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));std::vector<Number> nums;std::vector<Logic> ls;std::vector<Evidence> es;
 for(U i=0;i<3000;i++){I a=I(rng()%2001)-1000,b=I(rng()%2001)-1000;nums.push_back({a,b,i%5?std::optional<I>(a+b+I(i%3==0)):std::nullopt,U(rng()%4),{U(rng()%3),0,0}});
 U n=2+rng()%9;Logic l{n,{},{},int(1+rng()%n),U((rng()%4)<<2),{U(rng()%3),1u<<(rng()%(n+1)),0}};auto lit=[&](U a){return int(a)*(rng()%2?1:-1);};for(U j=1;j<=n;j++)if(rng()%100<(i%3)*40)l.facts.push_back(lit(j));if(i%17==0){l.facts.push_back(1);l.facts.push_back(-1);}for(U j=0;j<n*2;j++){U h=2+rng()%(n-1);l.rules.push_back({lit(1+rng()%(h-1)),lit(1+rng()%(h-1)),lit(h)});}l.goal=lit(U(l.goal));ls.push_back(std::move(l));
 Evidence e{1,1,U(rng()%8),U(rng()%8),i%3==0,{},{},U((rng()%4)<<4),{U(rng()%3),0,U(rng()%25)}};auto row=[&](){U b=rng()%6,k=rng()%6;return Record{1+U(rng()%2),1+U(rng()%2),b,b+1+U(rng()%5),k,k+U(rng()%6),bool(rng()%2)};};for(U j=0;j<i%9;j++)e.local.push_back(row());for(U j=0;j<i%11;j++)e.extra.push_back(row());es.push_back(std::move(e));}
 Number a{2,3,6,3,{2,0,0}};req(number(a,0).status==Rejected&&number(a,1).value==5&&number(a,1).calls==2&&number(a,2).calls==1,"fallback");a.lim.calls=1;req(number(a,1).status==Budget&&!number(a,1).value,"shared call budget");a.mask=flag(Recall);req(number(a,1).status==Rejected,"forbidden fallback");
 Logic l{3,{-2},{{1,1,2}},1,12,{1,4,0}};req(logic(l,0).status==Budget&&logic(l,1).status==Negative&&logic(l,1).assignments==4,"reduced contraposition");l.facts.push_back(2);req(logic(l,1).status==Conflict&&logic(l,1).assignments==0,"conflict no explosion");
 Evidence e{1,1,2,2,false,{{1,1,0,5,0,5,true}},{{1,1,0,5,0,5,false}},48,{2,0,2}};req(evidence(e,0).status==Incomplete&&evidence(e,1).status==Conflict,"hidden contradiction");e.extra[0].withdrawn=2;req(evidence(e,1).status==Positive,"withdrawn");e.extra[0].withdrawn=5;e.extra[0].scope=2;req(evidence(e,1).status==Positive,"scope");e.local.clear();e.extra.clear();req(evidence(e,1).status==Unknown,"complete absence");e.mask=flag(Local);req(evidence(e,1).status==Incomplete,"no search permission");e.mask=48;e.lim.calls=1;req(evidence(e,1).status==Budget,"shared search budget");
 evaluate("number",nums,number,[](const Number& q){Result r;finish(r,Value,q.a+q.b);return r;});evaluate("logic",ls,logic,[](const Logic& q){Result r;finish(r,oracle(q));return r;});evaluate("evidence",es,evidence,[](const Evidence& q){Result r;finish(r,oracle(q));return r;});std::cout<<"controls=11 comparisons=27000 PASS\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

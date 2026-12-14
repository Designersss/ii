#include "contract_model.hpp"
#include <bit>
// Reduced exact enumeration. Method IDs of the original contract are unchanged.
struct Outcome{Result r;bool reduced;};
Result reduced(const Task& q,U allowed,Budget budget){
 if(!valid(q)||allowed>all)return result(Status::Invalid,Method::Enumerate);
 if(!capable(Method::Enumerate,q)||!(allowed&flag(Method::Enumerate)))return result(Status::Unsupported,Method::Enumerate);
 if(!budget.calls)return result(Status::Budget,Method::Enumerate);
 const auto& m=*q.model;U fixed=0,ones=0;bool conflict=false;
 for(U i=1;i<=m.n;i++){auto s=m.mem.query({i,q.scope},q.v,q.t).state();U b=1u<<(i-1);if(s==State::Conflict)conflict=true;else if(s!=State::Unknown){fixed|=b;if(s==State::Supported)ones|=b;}}
 struct Clause{U pos,neg,head;bool sign;};std::vector<Clause> cs;
 for(U i=0;i<m.rules.size();i++){auto s=m.mem.query({m.n+i+1,q.scope},q.v,q.t).state();if(s==State::Conflict)conflict=true;if(s!=State::Supported)continue;
 const auto& r=m.rules[i];Clause c{0,0,1u<<(r.head.atom-1),r.head.pos};for(auto l:r.need)(l.pos?c.pos:c.neg)|=1u<<(l.atom-1);cs.push_back(c);}
 if(conflict)return result(Status::Conflict,Method::Enumerate,1);
 U free=((1u<<m.n)-1)&~fixed,need=1u<<std::popcount(free);
 if(budget.assignments<need)return result(Status::Budget,Method::Enumerate,1);
 U mask=0;for(U bits=free;;bits=(bits-1)&free){U x=ones|bits;bool ok=true;
 for(auto c:cs)if((x&c.pos)==c.pos&&!(x&c.neg)&&bool(x&c.head)!=c.sign){ok=false;break;}
 if(ok)mask|=(x&(1u<<(q.goal.atom-1)))?1:2;
 if(!bits)break;}
 return logic(mask==3?0:mask==0?3:mask,q.goal,Method::Enumerate,need);
}
Outcome run(const Task& q,U allowed,Budget b,U mode){
 // 0 original; 1 always reduced for eligible classical; 2 simple feature rule.
 bool use=mode!=0&&valid(q)&&q.domain==Domain::Classical&&capable(Method::Enumerate,q)&&(allowed&flag(Method::Enumerate))&&
 (mode==1||q.model->n>=5||b.assignments<(1u<<q.model->n));
 return {use?reduced(q,allowed,b):execute(q,Method::Auto,allowed,b),use};
}
struct Case{Task q;U allowed;Budget b;Result oracle;};
struct Counts{U correct=0,wrong=0,budget=0,unsupported=0,reduced=0;uint64_t calls=0,assignments=0;};
void measure(const std::vector<Case>& cases,const char* label,bool tight){
 for(U mode=0;mode<3;mode++){Counts c;std::vector<long long> ns,batches;uint64_t check=0;
 for(const auto& x:cases){auto b=tight?x.b:Budget{1,4096};auto start=Clock::now();auto o=run(x.q,x.allowed,b,mode);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());auto r=o.r;
 req(r.calls<=b.calls&&r.assignments<=b.assignments&&bool(r.value)==(r.status==Status::Value),"budget/value");c.calls+=r.calls;c.assignments+=r.assignments;c.reduced+=o.reduced;
 if(r.status==Status::Budget)++c.budget;else if(r.status==Status::Unsupported)++c.unsupported;else if(r.status==x.oracle.status&&r.value==x.oracle.value)++c.correct;else ++c.wrong;
 }
 req(c.wrong==0,"oracle mismatch");
 for(U rep=0;rep<5;rep++){auto start=Clock::now();uint64_t sum=0;for(const auto& x:cases){auto r=run(x.q,x.allowed,tight?x.b:Budget{1,4096},mode).r;sum+=U(r.status)*31+r.assignments+r.calls+uint64_t(r.value.value_or(0));}batches.push_back(std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-start).count());if(rep)req(sum==check,"checksum");else check=sum;}
 std::sort(ns.begin(),ns.end());std::cout<<label<<" tight="<<tight<<" mode="<<mode<<" n="<<cases.size()<<" correct="<<c.correct<<" wrong="<<c.wrong<<" budget="<<c.budget<<" unsupported="<<c.unsupported<<" reduced="<<c.reduced<<" calls="<<c.calls<<" assignments="<<c.assignments<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<" batch_us=";for(auto z:batches)std::cout<<z<<',';std::cout<<" checksum="<<check<<'\n';
 }}
int main(int argc,char** argv){try{req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));std::vector<Model> models;models.reserve(1800);std::vector<Case> cases,other;
 for(U i=0;i<1800;i++){U n=2+rng()%11;auto& m=models.emplace_back(n);m.mem.source("fixture");for(U j=0;j<n*2;j++){U a=2+rng()%(n-1);auto r=m.rule({a,bool(rng()%2)},{{1+U(rng()%(a-1)),bool(rng()%2)}});add(m,r,true,1+rng()%5,1,rng()%3);if(rng()%20==0)add(m,r,false,5,1,1);}
 U density=(i%3)*40;for(U a=1;a<=n;a++)if(rng()%100<density){add(m,a,bool(rng()%2),1+rng()%5,1,rng()%3);if(rng()%20==0)add(m,a,false,5,1,1);}
 Task q{Domain::Classical,&m,{1+U(rng()%n),bool(rng()%2)},1,U(rng()%5),U(rng()%4)};U allowed=i%17?all:all^flag(Method::Enumerate);Budget b{U(i%19!=0),1u<<(rng()% (n+1))};auto ref=execute(q,Method::Auto,allowed,{1,4096});cases.push_back({q,allowed,b,ref});
 Task s=q;s.domain=i%2?Domain::Signed:Domain::Direct;other.push_back({s,all,{1,0},execute(s,Method::Auto,all,{1,4096})});
 }
 for(U i=0;i<600;i++){Task q{Domain::Number};q.a=V(rng()%1000);q.b=-V(rng()%1000);q.cached=q.a+q.b+V(i%2);U allowed=i%3?all:flag(Method::Recall);other.push_back({q,allowed,{1,0},execute(q,Method::Auto,allowed,{1,4096})});}
 // Exhaustive fixture: known fact enables contraposition; signed semantics not substituted.
 Model m(2);m.mem.source("fixture");auto gate=m.rule({2,true},{{1,true}});add(m,gate);add(m,2,false);Task q{Domain::Classical,&m,{1,true}};expect(reduced(q,all,{1,2}),Status::Value,0);expect(reduced(q,all,{1,1}),Status::Budget);expect(reduced(q,all,{0,2}),Status::Budget);q.domain=Domain::Signed;expect(run(q,all,{1,4096},2).r,Status::Unknown);q.domain=Domain::Classical;add(m,1);expect(reduced(q,all,{1,2}),Status::Conflict);expect(reduced(q,all^flag(Method::Enumerate),{1,2}),Status::Unsupported);
 measure(cases,"classical",false);measure(cases,"classical",true);measure(other,"other",false);std::cout<<"controls=6 PASS\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

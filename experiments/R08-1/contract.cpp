#include "temporal_model.hpp"
#include <optional>
#include <cstdlib>
using V=int64_t;
enum class Domain{Number,Direct,Signed,Classical};
enum class Method{Recall,Compute,Lookup,Derive,Enumerate,Auto};
enum class Status{Value,Unknown,Conflict,Unsupported,Budget,Rejected,Invalid};
struct Task{Domain domain;const Model* model=nullptr;Lit goal{0,true};U scope=1,v=0,t=0;V a=0,b=0;std::optional<V> cached={};};
struct Budget{U calls,assignments;};
struct Result{Status status;std::optional<V> value;Method method;U calls=0,assignments=0;};
constexpr U flag(Method m){return 1u<<unsigned(m);}
constexpr U all=31;
constexpr V limit=1000000000;
bool bounded(V v){return -limit<=v&&v<=limit;}
bool valid(const Task& q){
 if(unsigned(q.domain)>unsigned(Domain::Classical))return false;
 if(q.domain==Domain::Number)return bounded(q.a)&&bounded(q.b);
 return q.model&&q.goal.atom&&q.goal.atom<=q.model->n&&q.scope&&q.v<inf&&q.t<inf&&q.model->mem.records.size()<=1024;
}
bool capable(Method m,const Task& q){switch(m){
 case Method::Recall:return q.domain==Domain::Number&&q.cached.has_value();
 case Method::Compute:return q.domain==Domain::Number;
 case Method::Lookup:return q.domain==Domain::Direct||(q.domain==Domain::Signed&&q.model->rules.empty());
 case Method::Derive:return q.domain==Domain::Signed;
 case Method::Enumerate:return q.domain==Domain::Classical&&q.model->n<=12;
 default:return false;}}
Result result(Status s,Method m,U c=0,U a=0,std::optional<V> v={}){return {s,v,m,c,a};}
Result logic(unsigned mask,Lit goal,Method m,U assignments=0){if(!mask)return result(Status::Unknown,m,1,assignments);if(mask==3)return result(Status::Conflict,m,1,assignments);return result(Status::Value,m,1,assignments,V(mask==bit(goal)));}
Result execute(const Task& q,Method requested,U allowed,Budget budget){
 if(!valid(q)||allowed>all||unsigned(requested)>unsigned(Method::Auto))return result(Status::Invalid,requested);
 Method m=requested;
 if(m==Method::Auto){for(auto candidate:{Method::Compute,Method::Recall,Method::Lookup,Method::Derive,Method::Enumerate})if((allowed&flag(candidate))&&capable(candidate,q)){m=candidate;break;}}
 if(m==Method::Auto||!capable(m,q)||!(allowed&flag(m)))return result(Status::Unsupported,m);
 U reserve=m==Method::Enumerate?1u<<q.model->n:0;
 if(!budget.calls||budget.assignments<reserve)return result(Status::Budget,m);
 if(m==Method::Compute||m==Method::Recall){V value=m==Method::Compute?q.a+q.b:*q.cached;
  if(value < -2*limit||value>2*limit||value-q.b!=q.a)return result(Status::Rejected,m,1);
  return result(Status::Value,m,1,0,value);}
 const auto& model=*q.model;
 if(m==Method::Lookup){auto a=model.mem.query({q.goal.atom,q.scope},q.v,q.t);return logic(unsigned(a.state()),q.goal,m);}
 if(m==Method::Derive){auto s=model.derive(q.scope,q.v,q.t);unsigned mask=s.masks[q.goal.atom];if((mask==1||mask==2)&&!model.verify({q.goal.atom,mask==1},s,q.scope,q.v,q.t))return result(Status::Rejected,m,1);return logic(mask,q.goal,m);}
 // Classical semantics is explicit; contradictory rule applicability is not a theorem.
 std::vector<unsigned> facts(model.n+1);std::vector<U> active;
 for(U i=1;i<=model.n;i++)facts[i]=unsigned(model.mem.query({i,q.scope},q.v,q.t).state());
 for(U i=0;i<model.rules.size();i++){auto a=model.mem.query({model.n+i+1,q.scope},q.v,q.t).state();if(a==State::Conflict)return result(Status::Conflict,m,1);if(a==State::Supported)active.push_back(i);}
 unsigned mask=0;for(U bits=0;bits<reserve;bits++){auto holds=[&](Lit l){return bool(bits&(1u<<(l.atom-1)))==l.pos;};bool ok=true;
  for(U i=1;i<=model.n;i++)if((facts[i]&1&&!holds({i,true}))||(facts[i]&2&&!holds({i,false}))){ok=false;break;}
  if(!ok)continue;
  for(U i:active){const auto& r=model.rules[i];if(std::all_of(r.need.begin(),r.need.end(),holds)&&!holds(r.head)){ok=false;break;}}
  if(ok)mask|=holds({q.goal.atom,true})?1:2;
 }
 // Both truth values possible => unknown; no model => inconsistent, not explosion.
 return logic(mask==3?0:mask==0?3:mask,q.goal,m,reserve);
}
void add(Model& m,U atom,bool pos=true,U end=inf,U scope=1,U known=0){m.mem.add({{atom,scope},0,0,end,known,inf,pos});}
void expect(Result r,Status s,std::optional<V> v={}){req(r.status==s&&r.value==v,"expected result");}
int main(){try{
 Model p(3);p.mem.source("fixture");auto gate=p.rule({2,true},{{1,true}});add(p,gate);add(p,2,false);add(p,3,true,3);
 Model empty(1);empty.mem.source("fixture");add(empty,1);Model big(13);
 Task num{Domain::Number};num.a=7;num.b=-2;num.cached=5;Task bad=num;bad.cached=6;Task absent=num;absent.cached.reset();
 Task direct{Domain::Direct,&p,{2,true}},signedQ{Domain::Signed,&p,{1,true}},classic{Domain::Classical,&p,{1,true}},simple{Domain::Signed,&empty,{1,true}},large{Domain::Classical,&big,{1,true}};
 struct Case{Task q;Method m;U mask;Budget b;Status s;std::optional<V> v;};
 std::vector<Case> tests={{num,Method::Auto,all,{1,0},Status::Value,5},{num,Method::Recall,all,{1,0},Status::Value,5},{bad,Method::Recall,all,{1,0},Status::Rejected,{}},{absent,Method::Recall,all,{1,0},Status::Unsupported,{}},{direct,Method::Auto,all,{1,0},Status::Value,0},{signedQ,Method::Auto,all,{1,0},Status::Unknown,{}},{classic,Method::Auto,all,{1,8},Status::Value,0},{classic,Method::Auto,all,{1,7},Status::Budget,{}},{classic,Method::Derive,all,{1,8},Status::Unsupported,{}},{signedQ,Method::Enumerate,all,{1,8},Status::Unsupported,{}},{signedQ,Method::Lookup,all,{1,8},Status::Unsupported,{}},{simple,Method::Auto,all,{1,0},Status::Value,1},{large,Method::Auto,all,{1,8192},Status::Unsupported,{}},{num,Method::Auto,flag(Method::Recall),{1,0},Status::Value,5}};
 for(auto c:tests)expect(execute(c.q,c.m,c.mask,c.b),c.s,c.v);
 // No admitted method may exceed either budget or expose a value on failure.
 // Independent fixture table: statuses/values for each method without admission limits.
 const Status X=Status::Unsupported,VV=Status::Value,UU=Status::Unknown,RR=Status::Rejected;
 const std::array<std::array<Status,5>,8> table={{{VV,VV,X,X,X},{RR,VV,X,X,X},{X,VV,X,X,X},{X,X,VV,X,X},{X,X,X,UU,X},{X,X,X,X,VV},{X,X,VV,VV,X},{X,X,X,X,X}}};
 const std::array<V,8> values={5,5,5,0,0,0,1,0};const std::array<Task,8> fixtures={num,bad,absent,direct,signedQ,classic,simple,large};
 size_t matrix=0;std::array<size_t,7> counts{};
 for(U i=0;i<fixtures.size();i++)for(U m=0;m<6;m++)for(U mask=0;mask<=all;mask++)for(U calls:{0u,1u})for(U a:{0u,7u,8u,8192u}){
  const auto& q=fixtures[i];auto r=execute(q,Method(m),mask,{calls,a});U chosen=m;
  if(m==5){for(U j:{1u,0u,2u,3u,4u})if((mask&(1u<<j))&&table[i][j]!=X){chosen=j;break;}}
  Status expected=chosen==5||!(mask&(1u<<chosen))?X:table[i][chosen];if(expected!=X&&(!calls||(chosen==4&&a<8)))expected=Status::Budget;
  expect(r,expected,expected==VV?std::optional<V>{values[i]}:std::optional<V>{});req(r.calls<=calls&&r.assignments<=a,"budget");
  bool ran=expected==VV||expected==UU||expected==RR;req(r.calls==unsigned(ran)&&r.assignments==(ran&&chosen==4?8u:0u),"exact accounting");req(r.method==Method(chosen),"method selection");
  req(bool(r.value)==(r.status==Status::Value),"value leak");++matrix;++counts[unsigned(r.status)];
 }

 // Explicit temporal and conflict controls: no classical explosion, no cross-scope support.
 Task t{Domain::Direct,&p,{3,true}};t.v=2;expect(execute(t,Method::Auto,all,{1,0}),Status::Value,1);t.v=3;expect(execute(t,Method::Auto,all,{1,0}),Status::Unknown);t.v=0;t.scope=2;expect(execute(t,Method::Auto,all,{1,0}),Status::Unknown);
 add(p,1);expect(execute(classic,Method::Auto,all,{1,8}),Status::Conflict);Task conflict{Domain::Signed,&p,{2,true}};expect(execute(conflict,Method::Auto,all,{1,0}),Status::Conflict);add(p,gate,false);expect(execute(classic,Method::Auto,all,{1,8}),Status::Conflict);expect(execute(conflict,Method::Auto,all,{1,0}),Status::Value,0);
 Task invalid=num;invalid.a=INT64_MAX;expect(execute(invalid,Method::Auto,all,{1,0}),Status::Invalid);invalid=num;invalid.cached=INT64_MIN;expect(execute(invalid,Method::Recall,all,{1,0}),Status::Rejected);expect(execute(num,Method::Auto,32,{1,0}),Status::Invalid);
 Task nofacts{Domain::Classical,&empty,{1,true}};nofacts.scope=2;expect(execute(nofacts,Method::Auto,all,{1,2}),Status::Unknown);Task neg{Domain::Direct,&empty,{1,false}};expect(execute(neg,Method::Auto,all,{1,0}),Status::Value,0);expect(execute(num,Method(99),all,{1,0}),Status::Invalid);invalid=num;invalid.domain=Domain(99);expect(execute(invalid,Method::Auto,all,{1,0}),Status::Invalid);
 size_t arithmetic=0;for(V a=-16;a<=16;a++)for(V b=-16;b<=16;b++)for(V delta:{-1,0,1}){Task q{Domain::Number};q.a=a;q.b=b;q.cached=a+b+delta;expect(execute(q,Method::Compute,all,{1,0}),Status::Value,a+b);expect(execute(q,Method::Recall,all,{1,0}),delta?Status::Rejected:Status::Value,delta?std::optional<V>{}:std::optional<V>{a+b});arithmetic+=2;}
 std::cout<<"matrix="<<matrix<<" states=";for(auto c:counts)std::cout<<c<<',';std::cout<<" arithmetic="<<arithmetic<<" manual="<<tests.size()+14<<" PASS\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
using U=uint32_t;using Clock=std::chrono::steady_clock;
void req(bool b,const char* s){if(!b)throw std::runtime_error(s);}
enum class Status{Parsed,Unsupported,Ambiguous,MissingContext,Invalid};
enum class Pred{Active,Contains,Supports};
struct Frame{Pred pred;U subject,object,scope,day;bool positive,question;auto operator<=>(const Frame&)const=default;};
struct Context{std::optional<U> scope,day;};
struct Result{Status status;std::optional<Frame> frame;};
constexpr std::array<std::string_view,6> names={"alpha","beta","gamma","delta","epsilon","zeta"};
constexpr std::array<std::string_view,2> scopes={"lab","field"};
Result fail(Status s){return {s,{}};}
Result parse(std::string text,Context ctx,bool extended=true){
 if(text.empty()||text.size()>256)return fail(Status::Invalid);
 for(char& c:text){if(c>='A'&&c<='Z')c=char(c-'A'+'a');else if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c==' '||c=='.'||c=='?'))return fail(Status::Unsupported);}
 while(!text.empty()&&text.back()==' ')text.pop_back();
 if(text.empty()||(text.back()!='.'&&text.back()!='?'))return fail(Status::Unsupported);
 bool question=text.back()=='?';text.pop_back();std::istringstream in(text);std::vector<std::string> w;for(std::string x;in>>x;)w.push_back(x);
 if(w.empty()||w.size()>16)return fail(Status::Unsupported);
 auto is=[&](size_t i,std::string_view s){return i<w.size()&&w[i]==s;};
 // Optional qualifiers have a strict order. Missing values come only from explicit context.
 size_t end=w.size();std::optional<U> day=ctx.day,scope=ctx.scope;
 if(end>=3&&is(end-3,"on")&&is(end-2,"day")){U d=0;auto& s=w[end-1];auto r=std::from_chars(s.data(),s.data()+s.size(),d);if(r.ec!=std::errc{}||r.ptr!=s.data()+s.size()||d>36500)return fail(Status::Invalid);day=d;end-=3;}
 if(end>=2&&is(end-2,"within")){auto it=std::find(scopes.begin(),scopes.end(),w[end-1]);if(it==scopes.end())return fail(Status::Unsupported);scope=U(it-scopes.begin()+1);end-=2;}
 w.resize(end);size_t i=0;bool positive=true,reverse=false;Pred p=Pred::Active;std::string subj,obj;
 auto take=[&](std::string_view s){if(is(i,s)){++i;return true;}return false;};
 auto entity=[&](std::string& s){if(i>=w.size())return false;s=w[i++];return true;};
 bool binary=false;
 if(question){
  if(!extended)return fail(Status::Unsupported);
  if(take("is")){if(!entity(subj))return fail(Status::Unsupported);if(take("not"))positive=false;if(!take("active"))return fail(Status::Unsupported);}
  else if(take("does")){if(!entity(subj))return fail(Status::Unsupported);if(take("not"))positive=false;if(take("contain"))p=Pred::Contains;else if(take("support"))p=Pred::Supports;else return fail(Status::Unsupported);binary=true;if(!entity(obj))return fail(Status::Unsupported);}
  else return fail(Status::Unsupported);
 }else{
  if(!entity(subj))return fail(Status::Unsupported);
  if(take("is")){if(take("not"))positive=false;if(take("active"))p=Pred::Active;
   else if(extended&&take("contained")&&take("in")){p=Pred::Contains;binary=true;reverse=true;}
   else if(extended&&take("supported")&&take("by")){p=Pred::Supports;binary=true;reverse=true;}
   else return fail(Status::Unsupported);}
  else{bool neg=take("does");if(neg){if(!take("not"))return fail(Status::Unsupported);positive=false;}
   if(take(neg?"contain":"contains"))p=Pred::Contains;else if(take(neg?"support":"supports"))p=Pred::Supports;else return fail(Status::Unsupported);binary=true;}
  if(binary&&!entity(obj))return fail(Status::Unsupported);
 }
 if(i!=w.size())return fail(Status::Unsupported);
 auto resolve=[](const std::string& s)->U{if(s=="station")return 99;auto it=std::find(names.begin(),names.end(),s);return it==names.end()?0:U(it-names.begin()+1);};
 U a=resolve(subj),b=binary?resolve(obj):0;if(a==99||b==99)return fail(Status::Ambiguous);if(!a||(binary&&!b))return fail(Status::Unsupported);
 if(!scope||!day)return fail(Status::MissingContext);
 if(*scope<1||*scope>2||*day>36500)return fail(Status::Invalid);
 if(reverse)std::swap(a,b);
 return {Status::Parsed,Frame{p,a,b,*scope,*day,positive,question}};
}
std::string render(const Frame& f,U form,bool qualifiers){
 auto a=std::string(names.at(f.subject-1));auto b=f.object?std::string(names.at(f.object-1)):"";std::string s;
 std::string neg=f.positive?"":"not ";
 if(f.pred==Pred::Active)s=f.question?"is "+a+" "+neg+"active":a+" is "+neg+"active";
 else{std::string verb=f.pred==Pred::Contains?"contain":"support";if(f.question)s="does "+a+" "+neg+verb+" "+b;else if(form==1)s=b+" is "+neg+(f.pred==Pred::Contains?"contained in ":"supported by ")+a;else s=a+(f.positive?" "+verb+"s ":" does not "+verb+" ")+b;}
 if(qualifiers)s+=" within "+std::string(scopes.at(f.scope-1))+" on day "+std::to_string(f.day);
 s+=f.question?'?':'.';return s;
}
struct Case{std::string text;Context ctx;Status status;std::optional<Frame> expected;};
int main(int argc,char** argv){try{req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));std::vector<Case> tests;
 for(U j=0;j<6000;j++){Pred p=Pred(j%3);Frame f{p,1+U(rng()%6),p==Pred::Active?0:1+U(rng()%6),1+U(rng()%2),U(rng()%36501),bool(rng()%2),bool(rng()%2)};bool q=j%2;auto text=render(f,(j/3)%2,q);if(j%7==0)for(char& c:text)if(c>='a'&&c<='z')c=char(c-'a'+'A');tests.push_back({text,q?Context{}:Context{f.scope,f.day},Status::Parsed,f});}
 const Context c{1,5};const std::array<std::pair<std::string,Status>,12> bad={{{"station is active.",Status::Ambiguous},{"alpha supports station.",Status::Ambiguous},{"omega is active.",Status::Unsupported},{"alpha might support beta.",Status::Unsupported},{"alpha supports beta and gamma.",Status::Unsupported},{"alpha is not not active.",Status::Unsupported},{"alpha is active",Status::Unsupported},{"alpha supports beta?",Status::Unsupported},{"alpha is active within ocean.",Status::Unsupported},{"alpha is active on day 36501.",Status::Invalid},{"alpha is active on day 1x.",Status::Invalid},{"alpha is active. beta is active.",Status::Unsupported}}};
 for(const auto& [s,k]:bad)tests.push_back({s,c,k,{}});
 tests.push_back({"alpha is active.",{},Status::MissingContext,{}});tests.push_back({"alpha is active within lab.",{},Status::MissingContext,{}});tests.push_back({"alpha is active on day 0.",{},Status::MissingContext,{}});tests.push_back({"alpha is active.",Context{3,1},Status::Invalid,{}});tests.push_back({"",c,Status::Invalid,{}});
 for(U mode=0;mode<2;mode++){U correct=0,wrong=0,miss=0,controls=0;std::vector<long long> ns;for(U i=0;i<tests.size();i++){const auto& t=tests[i];auto start=Clock::now();auto r=parse(t.text,t.ctx,mode!=0);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());req(bool(r.frame)==(r.status==Status::Parsed),"frame leak");if(i<6000){if(r.frame==t.expected)++correct;else if(r.frame)++wrong;else ++miss;}else if(r.status==t.status&&!r.frame)++controls;}
 req(!wrong,"wrong frame");if(mode)req(correct==6000&&controls==17,"extended mismatch");std::sort(ns.begin(),ns.end());std::cout<<"mode="<<mode<<" valid=6000 correct="<<correct<<" wrong="<<wrong<<" refused="<<miss<<" controls="<<controls<<"/17 p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';}
 // Independently authored exact frame controls, including qualifier override and argument direction.
 req(parse("Beta is not contained in Alpha within field on day 0.",c).frame==Frame{Pred::Contains,1,2,2,0,false,false},"reverse");req(parse("Does beta not support alpha?",c).frame==Frame{Pred::Supports,2,1,1,5,false,true},"query");req(parse("Is alpha active?",c).frame==Frame{Pred::Active,1,0,1,5,true,true},"unary query");req(parse("Alpha does not contain beta.",c).frame==Frame{Pred::Contains,1,2,1,5,false,false},"negative");std::cout<<"manual=4 PASS\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

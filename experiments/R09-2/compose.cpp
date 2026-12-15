// R09.2: bounded conjunction of normalized statement frames.
#define main r09_1_experiment_main
#include "../R09-1/semantic.cpp"
#undef main
struct InputContext { Context temporal; std::optional<U> focus; };
struct Document { Status status; std::vector<Frame> frames; };
Document reject(Status s){return {s,{}};}
Document compose(std::string text, InputContext ctx, U mode){
 if(text.empty()||text.size()>1024)return reject(Status::Invalid);
 if(ctx.focus&&(*ctx.focus<1||*ctx.focus>names.size()))return reject(Status::Invalid);
 for(char& c:text)if(c>='A'&&c<='Z')c=char(c-'A'+'a');
 // Canonicalize ASCII spaces, but preserve other bytes for atomic validation.
 std::string clean;for(char c:text){if(c==' '&&(clean.empty()||clean.back()==' '))continue;clean+=c;}
 if(!clean.empty()&&clean.back()==' ')clean.pop_back();
 if(clean.empty())return reject(Status::Invalid);
 if(clean.back()!='.'&&clean.back()!='?')return reject(Status::Unsupported);
 bool question=clean.back()=='?';
 if(mode==0){auto r=parse(clean,ctx.temporal);return r.frame?Document{r.status,{*r.frame}}:reject(r.status);}
 clean.pop_back();std::vector<std::string> clauses;
 size_t pos=0;for(;;){auto end=clean.find(" and ",pos);clauses.push_back(clean.substr(pos,end==std::string::npos?end:end-pos));if(clauses.size()>4)return reject(Status::Unsupported);if(end==std::string::npos)break;pos=end+5;}
 if(question&&clauses.size()!=1)return reject(Status::Unsupported);
 std::vector<Frame> out;auto focus=ctx.focus;bool ambiguous=false;
 for(auto clause:clauses){
  if(clause.empty()||clause.find_first_of(".?")!=std::string::npos)return reject(Status::Unsupported);
  if(clause.starts_with("it ")){
   if(mode<2||question)return reject(Status::Unsupported);
   if(ambiguous)return reject(Status::Ambiguous);
   if(!focus)return reject(Status::MissingContext);
   clause=std::string(names.at(*focus-1))+clause.substr(2);
  }
  auto r=parse(clause+(question?'?':'.'),ctx.temporal);
  if(!r.frame)return reject(r.status);
  const auto f=*r.frame;out.push_back(f);
  ambiguous=f.object!=0&&f.object!=f.subject;
  focus=ambiguous?std::optional<U>{}:std::optional<U>{f.subject};
 }
 return {Status::Parsed,out};
}
struct Trial{std::string text;InputContext ctx;Status status;std::vector<Frame> expected;};
void check(const Document& r){req((r.status==Status::Parsed)==!r.frames.empty(),"partial result");}
int main(int argc,char** argv){try{
 req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));std::vector<Trial> cases;
 const Context c{1,5};
 const auto active=[](U a,bool p=true){return Frame{Pred::Active,a,0,1,5,p,false};};
 const auto support=[](U a,U b){return Frame{Pred::Supports,a,b,1,5,true,false};};
 // Human-written fixtures: gold frames are specified without the parser or renderer.
 const std::vector<Trial> manual={
 {"Alpha is active and it supports beta.",{c,{}},Status::Parsed,{active(1),support(1,2)}},
 {"It is not active.",{c,3},Status::Parsed,{active(3,false)}},
 {"Alpha supports beta and it is active.",{c,{}},Status::Ambiguous,{}},
 {"It is active.",{c,{}},Status::MissingContext,{}},
 {"Alpha is active and omega is active.",{c,{}},Status::Unsupported,{}},
 {"Alpha is active and it is active within field on day 8.",{c,{}},Status::Parsed,{active(1),Frame{Pred::Active,1,0,2,8,true,false}}},
 {"Alpha is active within field on day 8 and it is active.",{c,{}},Status::Parsed,{Frame{Pred::Active,1,0,2,8,true,false},active(1)}},
 {"Alpha is active and beta is supported by gamma.",{c,{}},Status::Parsed,{active(1),support(3,2)}},
 {"Alpha supports alpha and it is active.",{c,{}},Status::Parsed,{support(1,1),active(1)}},
 {"Alpha supports beta and gamma is active and it supports delta.",{c,{}},Status::Parsed,{support(1,2),active(3),support(3,4)}},
 {"Alpha is active and beta is active?",{c,{}},Status::Unsupported,{}},
 {"Alpha is active or beta is active.",{c,{}},Status::Unsupported,{}},
 {"Alpha is active and it is not not active.",{c,{}},Status::Unsupported,{}},
 {"Alpha is active and it is active and it is active and it is active and it is active.",{c,{}},Status::Unsupported,{}},
 {"Alpha is active. and beta is active.",{c,{}},Status::Unsupported,{}},
 {"Alpha is active and station is active.",{c,{}},Status::Ambiguous,{}},
 {"Alpha is active and beta is active.",{{1,{}},{}},Status::MissingContext,{}},
 {"Alpha is active.",{c,7},Status::Invalid,{}},
 {"Alpha is active and it supports beta and it is active.",{c,{}},Status::Ambiguous,{}},
 {"Does alpha support beta?",{c,{}},Status::Parsed,{Frame{Pred::Supports,1,2,1,5,true,true}}},
 {"Alpha is active and  it is active.",{c,{}},Status::Parsed,{active(1),active(1)}},
 {"Alpha is active and it is active on day 99999.",{c,{}},Status::Invalid,{}}
 };
 for(U j=0;j<6000;j++){
  U type=j%4; U len=type==0?1:2+U(rng()%3);
  Context temporal{1+U(rng()%2),U(rng()%36501)};
  std::vector<Frame> gold;std::string text;U prev=0;
  for(U i=0;i<len;i++){
   bool pron=type>=2&&i>0;
   // For pronoun-bearing groups, preceding clauses are unary. Final clause may be binary.
   Pred p=(type>=2&&i+1<len)?Pred::Active:Pred(rng()%3);
   U a=pron?prev:1+U(rng()%6);
   Frame f{p,a,p==Pred::Active?0:1+U(rng()%6),*temporal.scope,*temporal.day,bool(rng()%2),false};
   bool explicit_q=rng()%2;if(explicit_q){f.scope=1+U(rng()%2);f.day=U(rng()%36501);}
   // Pronouns only in surface subject position; active voice for these clauses.
   auto s=render(f,pron?0:U(rng()%2),explicit_q);s.pop_back();
   if(pron)s="it"+s.substr(names.at(a-1).size());
   if(i)text+=" and ";
   text+=s;gold.push_back(f);prev=a;
  }
  text+='.';if(type==3){ // replace first named subject by externally supplied focus
    U a=gold.front().subject;auto n=names.at(a-1);
    req(text.starts_with(n),"first subject");text="it"+text.substr(n.size());
    cases.push_back({text,{temporal,a},Status::Parsed,gold});
  }else cases.push_back({text,{temporal,{}},Status::Parsed,gold});
 }
 for(U mode=0;mode<3;mode++){
  U exact=0,wrong=0,refused=0,controls=0;std::vector<long long> ns;
  for(const auto& t:cases){auto start=Clock::now();auto r=compose(t.text,t.ctx,mode);ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());check(r);if(r.frames==t.expected)++exact;else if(r.frames.empty())++refused;else ++wrong;}
  for(const auto& t:manual){auto r=compose(t.text,t.ctx,mode);check(r);if(r.status==t.status&&r.frames==t.expected)++controls;else if(mode==2){std::cerr<<"manual mismatch: "<<t.text<<'\n';return 1;}}
  req(wrong==0,"wrong generated interpretation");if(mode==2)req(exact==6000&&controls==manual.size(),"composition");
  std::sort(ns.begin(),ns.end());
  std::cout<<"mode="<<mode<<" exact="<<exact<<" wrong="<<wrong<<" refused="<<refused<<" manual="<<controls<<'/'<<manual.size()<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';
 }
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}


#include "core_embed.hpp"
#include <cmath>
#include <iomanip>
#include <unordered_map>
#include <cctype>
namespace ii {
using Words=std::vector<std::string>;
using Vec=std::map<std::string,double>;
constexpr int64_t bound=1000000000;
std::vector<std::string> split(const std::string& line,char sep='\t'){
 std::vector<std::string> r;size_t start=0;
 for(size_t i=0;i<=line.size();++i)if(i==line.size()||line[i]==sep){r.push_back(line.substr(start,i-start));start=i+1;}
 return r;
}
bool word(unsigned char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c>=128;}
bool digit(char c){return c>='0'&&c<='9';}
Words tokenize(const std::string& s){
 Words r;
 for(size_t i=0;i<s.size();){
  unsigned char c=s[i];
  if(word(c)||(c=='-'&&i+1<s.size()&&digit(s[i+1]))){
   size_t b=i++;while(i<s.size()&&word(static_cast<unsigned char>(s[i])))++i;
   std::string t=s.substr(b,i-b);for(auto& x:t)if(x>='A'&&x<='Z')x=char(x-'A'+'a');
   r.push_back(std::move(t));
  }else{
   if(std::string("+*?.,!-").find(char(c))!=std::string::npos)r.emplace_back(1,char(c));
   ++i;
  }
 }
 return r;
}
template<class T>std::optional<T> integer(const std::string& s){
 T n{};auto r=std::from_chars(s.data(),s.data()+s.size(),n);
 if(r.ec!=std::errc{}||r.ptr!=s.data()+s.size())return {};
 return n;
}
bool integer_shape(const std::string& s){
 size_t i=!s.empty()&&s[0]=='-'?1:0;
 if(i==s.size())return false;
 for(;i<s.size();++i)if(!digit(s[i]))return false;
 return true;
}
double real(const std::string& s){
 size_t i=0;double v=std::stod(s,&i);req(i==s.size()&&std::isfinite(v)&&v>0&&v<=100,"weight");return v;
}
std::vector<std::string> rows(const std::filesystem::path& path,const char* magic,size_t cap){
 std::error_code ec;auto size=std::filesystem::file_size(path,ec);
 req(!ec&&size>0&&size<=cap,"model size");
 std::ifstream f(path);std::string line;req(bool(std::getline(f,line))&&line==magic,"model version");
 std::vector<std::string> r;
 while(std::getline(f,line)){req(!line.empty()&&line.size()<=4096,"model row");r.push_back(std::move(line));}
 req(f.eof()&&!r.empty(),"model read");return r;
}
Vec features(Words t){
 t.insert(t.begin(),"^");t.push_back("$");Vec f;
 for(size_t i=0;i<t.size();++i){f["u:"+t[i]]+=1;if(i)f["b:"+t[i-1]+"|"+t[i]]+=1;}
 return f;
}
struct Label{Words text;U id;};
struct Candidate{std::string cls;int64_t a=0,b=0;double score=0,margin=0;};
struct Semantics{
 Vec idf;std::map<std::string,Vec> model;std::map<std::string,std::vector<Label>> labels;
 explicit Semantics(const std::filesystem::path& dir){
  for(auto& row:rows(dir/"semantic.tsv","II-SEM-1",262144)){
   auto x=split(row);if(x.size()==3&&x[0]=="I"){
    req(idf.emplace(x[1],real(x[2])).second,"duplicate idf");
   }else if(x.size()==4&&x[0]=="W"){
    req(model[x[1]].emplace(x[2],real(x[3])).second,"duplicate weight");
   }else req(false,"semantic format");
  }
  for(auto& [cls,w]:model){
   double sum=0;for(auto& [f,v]:w){req(idf.contains(f),"missing idf");sum+=v*v;}
   req(sum>0.999&&sum<1.001,"model norm");
  }
  for(auto& row:rows(dir/"labels.tsv","II-LABEL-1",131072)){
   auto x=split(row);req(x.size()==2,"label format");auto n=integer<U>(x[0]);req(n.has_value(),"label ID");
   auto t=split(x[1],' ');req(!t.empty()&&t.size()<=12,"label length");
   auto& set=labels[t[0]];for(auto& l:set)req(l.text!=t,"duplicate label");
   set.push_back({std::move(t),*n});
  }
 }
 void score(const Words& masked,bool entities,int64_t a,int64_t b,std::vector<Candidate>& out)const{
  for(auto& token:masked)if(!idf.contains("u:"+token))return;
  auto f=features(masked);double norm=0,known=0,total=0;
  for(auto& [k,v]:f){total+=v;auto it=idf.find(k);if(it!=idf.end()){known+=v;v*=it->second;}else v*=5.1;norm+=v*v;}
  if(norm==0||known<0.45*total)return;
  norm=std::sqrt(norm);
  for(auto& [cls,w]:model){
   bool entity=cls=="ask31"||cls=="ask279"||cls=="reject_entity";
   if(entity!=entities)continue;
   double dot=0;for(auto& [k,v]:f){auto it=w.find(k);if(it!=w.end())dot+=v*it->second;}
   out.push_back({cls,a,b,dot/norm,0});
  }
 }
 Candidate ground(const std::string& text)const{
  if(text.empty()||text.size()>500)return {};
  for(unsigned char c:text)if(!word(c)&&!std::isspace(c)&&std::string("+*?.,!-").find(char(c))==std::string::npos)return {};
  auto t=tokenize(text);if(t.empty()||t.size()>80)return {};
  // Bounded positive, single-task language. Negation/disjunction outside contract.
  static const std::set<std::string> prohibited={"not","never","or","except","without"};
  if(std::count(t.begin(),t.end(),"?")>1)return {};
  for(size_t i=0;i+1<t.size();++i)if(t[i]=="."||t[i]=="!"||t[i]=="?")return {};
  for(auto& x:t)if(prohibited.contains(x))return {};
  std::vector<int64_t> nums;Words masked=t;
  for(size_t i=0;i<t.size();++i)if(integer_shape(t[i])){
   auto n=integer<int64_t>(t[i]);if(!n||*n < -bound||*n>bound)return {};
   nums.push_back(*n);masked[i]="@n";
  }
  std::vector<Candidate> all;
  if(nums.size()==2)score(masked,false,nums[0],nums[1],all);
  else if(nums.empty()){
   struct Span{size_t start,end;U id;};
   std::vector<Span> spans;
   for(size_t i=0;i<t.size();++i){
    auto it=labels.find(t[i]);if(it==labels.end())continue;
    for(auto& l:it->second)if(i+l.text.size()<=t.size()&&std::equal(l.text.begin(),l.text.end(),t.begin()+i)){
     spans.push_back({i,i+l.text.size(),l.id});if(spans.size()>64)return {};
    }
   }
   size_t attempts=0;
   for(auto x:spans)for(auto y:spans)if(x.end<=y.start){
    if(++attempts>256)return {};
    Words q;
    for(size_t i=0;i<t.size();){
     if(i==x.start){q.push_back("@e");i=x.end;}
     else if(i==y.start){q.push_back("@e");i=y.end;}
     else q.push_back(t[i++]);
    }
    score(q,true,x.id,y.id,all);
   }
  }else return {};
  if(all.empty())return {};
  std::sort(all.begin(),all.end(),[](auto& a,auto& b){return a.score>b.score;});
  Candidate best=all.front();double second=0;
  for(auto& c:all)if(c.cls!=best.cls||c.a!=best.a||c.b!=best.b){second=c.score;break;}
  best.margin=best.score-second;
  if(best.score<0.36||best.margin<0.035||best.cls.starts_with("reject_")||
    ((best.cls=="ask31"||best.cls=="ask279")&&(!best.a||!best.b)))best.cls.clear();
  return best;
 }
};
struct Skill{U version,examples,validated;Words code;};
bool valid_code(const Words& code){
 if(code.empty()||code.size()>7)return false;
 int depth=0,ops=0;
 for(auto& x:code){
  if(x=="+"||x=="-"||x=="*"){if(depth<2)return false;--depth;++ops;}
  else{auto n=integer<int64_t>(x);if(x!="a"&&x!="b"&&(!n||*n < -2||*n>3))return false;++depth;}
 }
 return depth==1&&ops<=3;
}
std::optional<int64_t> checked(int64_t a,int64_t b,const std::string& op){
 __int128 z=op=="+"?__int128(a)+b:op=="-"?__int128(a)-b:__int128(a)*b;
 if(z < -bound||z>bound)return {};
 return static_cast<int64_t>(z);
}
std::optional<int64_t> atom(const std::string& t,int64_t a,int64_t b){
 if(t=="a")return a;
 if(t=="b")return b;
 return integer<int64_t>(t);
}
std::optional<int64_t> stack_eval(const Words& code,int64_t a,int64_t b){
 std::vector<int64_t> st;
 for(auto& t:code){
  if(t=="+"||t=="-"||t=="*"){
   if(st.size()<2)return {};
   int64_t y=st.back();st.pop_back();int64_t x=st.back();st.pop_back();
   auto z=checked(x,y,t);if(!z)return {};st.push_back(*z);
  }else{auto z=atom(t,a,b);if(!z)return {};st.push_back(*z);}
 }
 return st.size()==1?std::optional<int64_t>(st[0]):std::nullopt;
}
std::optional<int64_t> tree_eval(const Words& code,int& pos,int64_t a,int64_t b){
 if(pos<0)return {};
 auto t=code[size_t(pos--)];
 if(t!="+"&&t!="-"&&t!="*")return atom(t,a,b);
 auto y=tree_eval(code,pos,a,b);auto x=tree_eval(code,pos,a,b);
 if(!x||!y)return {};
 return checked(*x,*y,t);
}
struct Skills{
 std::map<std::string,Skill> values;
 explicit Skills(const std::filesystem::path& path){
  for(auto& row:rows(path,"II-SKILL-1",65536)){
   auto x=split(row);req(x.size()==5,"skill fields");auto v=integer<U>(x[1]),n=integer<U>(x[2]),m=integer<U>(x[3]);auto code=split(x[4],' ');
   req(x[0].starts_with("skill_")&&v&&*v&&n&&*n>=8&&m&&*m>=5&&valid_code(code),"skill invalid");
   req(values.emplace(x[0],Skill{*v,*n,*m,std::move(code)}).second,"duplicate skill");
  }
 }
 std::optional<int64_t> run(const Skill& s,int64_t a,int64_t b)const{
  auto x=stack_eval(s.code,a,b);int pos=int(s.code.size())-1;auto y=tree_eval(s.code,pos,a,b);
  if(!x||x!=y||pos!=-1)return {};
  return x;
 }
};
using Point=std::pair<int64_t,int64_t>;
struct Transition{int64_t dx,dy;U count,total;};
struct World{
 std::map<std::pair<std::string,U>,Transition> table;
 explicit World(const std::filesystem::path& path){
  for(auto& row:rows(path,"II-WORLD-1",65536)){
   auto x=split(row);req(x.size()==6,"world fields");
   auto block=integer<U>(x[1]);auto dx=integer<int64_t>(x[2]),dy=integer<int64_t>(x[3]);auto n=integer<U>(x[4]),m=integer<U>(x[5]);
   req(block&&*block<=1&&dx&&dy&&*dx>=-1&&*dx<=1&&*dy>=-1&&*dy<=1&&n&&m&&*m>=8&&*n<=*m,"world row");
   req(table.emplace(std::pair{x[0],*block},Transition{*dx,*dy,*n,*m}).second,"duplicate transition");
  }
 }
 std::optional<Point> step(Point p,const std::string& action,U blocked)const{
  auto i=table.find({action,blocked});
  if(i==table.end()||i->second.count!=i->second.total)return {};
  auto v=i->second;
  return Point{p.first+v.dx,p.second+v.dy};
 }
 struct Plan{std::string status;std::vector<std::string> actions;size_t used;};
 Plan plan(U width,U height,Point start,Point goal,const std::set<Point>& blocked,size_t budget)const{
  v2::Meter m{budget};
  auto inside=[&](Point p){return p.first>=0&&p.second>=0&&p.first<width&&p.second<height;};
  auto free=[&](Point p){return inside(p)&&!blocked.contains(p);};
  if(!width||!height||width>32||height>32||!free(start)||!free(goal))return {"invalid",{},0};
  for(auto p:blocked)if(!inside(p))return {"invalid",{},0};
  // Derive reachable actions from the learned model, not a hardcoded delta.
  std::vector<std::string> actions;
  for(auto& [key,v]:table)if(key.second==0){
   if(v.count!=v.total||std::abs(v.dx)+std::abs(v.dy)!=1)return {"unknown",{},0};
   auto stay=step({0,0},key.first,1);if(!stay||*stay!=Point{0,0})return {"unknown",{},0};
   actions.push_back(key.first);
  }
  if(actions!=std::vector<std::string>{"east","north","south","west"})return {"unknown",{},0};
  auto transition=[&](Point p,const std::string& action)->std::optional<Point>{
   auto dest=step(p,action,0);if(!dest)return {};
   return free(*dest)?dest:step(p,action,1);
  };
  try{
   std::queue<Point> queue;queue.push(start);
   std::set<Point> seen{start};
   std::map<Point,std::pair<Point,std::string>> parent;
   while(!queue.empty()){
    m.take();auto p=queue.front();queue.pop();
    if(p==goal){
     std::vector<std::string> path;
     for(auto q=p;q!=start;){m.take();auto e=parent.at(q);path.push_back(e.second);q=e.first;}
     std::reverse(path.begin(),path.end());
     // Replay using the learned model, independently of the search parents.
     auto q=start;
     for(auto& action:path){m.take();auto next=transition(q,action);if(!next||!free(*next))return {"invalid",{},m.used};q=*next;}
     if(q!=goal)return {"invalid",{},m.used};
     return {"planned",std::move(path),m.used};
    }
    for(auto& action:actions){
     m.take();auto q=transition(p,action);
     if(!q||!free(*q))return {"unknown",{},m.used};
     if(seen.insert(*q).second){parent.emplace(*q,std::pair{p,action});queue.push(*q);}
    }
   }
   return {"no_path",{},m.used};
  }catch(const v2::Limit&){return {"budget",{},m.used};}
 }

};
struct Response{std::string status="unsupported",goal="unsupported",value="-",evidence="-";double score=0,margin=0;};
struct Agent{
 const Store& store;v2::Engine kernel;Semantics sem;Skills skills;World world;
 Agent(const Store& s,const std::filesystem::path& dir,const std::filesystem::path& skill)
  :store(s),kernel(s),sem(dir),skills(skill),world(dir/"world.tsv"){}
 Response ask(const std::string& text)const{
  auto c=sem.ground(text);Response r;r.score=c.score;r.margin=c.margin;
  if(c.cls.empty())return r;
  r.goal=c.cls;
  if(c.cls=="ask31"||c.cls=="ask279"){
   U p=c.cls=="ask31"?31:279,x=U(c.a),y=U(c.b);
   r.goal+=":"+std::to_string(x)+":"+std::to_string(y);
   auto z=kernel.solve({{p,x,y},1,0,1,10000},true);
   r.status=v2::name(z.status);r.value=r.status;r.evidence=z.method;
   for(auto& e:z.path){
    auto [pr,a,b]=e.t;auto& rec=store.mem.records.at(e.id);
    r.evidence+=";"+std::to_string(pr)+":"+std::to_string(a)+":"+std::to_string(b)+"@"+std::to_string(e.id)+"@"+store.mem.sources.at(rec.source).locator;
   }
   for(auto id:z.neg)r.evidence+=";-"+std::to_string(id);
  }else if(c.cls=="add"||c.cls=="sub"||c.cls=="rsub"||c.cls=="mul"){
   char op=c.cls=="add"?'+':c.cls=="mul"?'*':'-';int64_t v=0;
   auto z=v2::calculate({c.cls=="rsub"?c.b:c.a,c.cls=="rsub"?c.a:c.b,op,2},v);
   r.status=v2::name(z.status);if(z.status==v2::Status::supported)r.value=std::to_string(v);r.evidence="inverse-check";
  }else if(c.cls.starts_with("skill_")){
   auto it=skills.values.find(c.cls);
   if(it==skills.values.end())return r;
   auto v=skills.run(it->second,c.a,c.b);
   if(v){r.status="supported";r.value=std::to_string(*v);r.evidence="skill-version="+std::to_string(it->second.version)+",validation="+std::to_string(it->second.validated);}
  }else if(c.cls.starts_with("world_")){
   auto s=split(c.cls,'_');if(s.size()!=3)return r;
   auto v=world.step({c.a,c.b},s[1],s[2]=="blocked"?1:0);
   if(v){auto i=world.table.at({s[1],s[2]=="blocked"?1u:0u});r.status="predicted";r.value=std::to_string(v->first)+","+std::to_string(v->second);r.evidence="observations="+std::to_string(i.count)+"/"+std::to_string(i.total);}
  }
  return r;
 }
};
void print(const Response& r){
 std::cout<<r.status<<'\t'<<r.goal<<'\t'<<r.value<<'\t'<<std::fixed<<std::setprecision(5)<<r.score<<'\t'<<r.margin<<'\t'<<r.evidence<<'\n';
}
}
int main(int argc,char** argv){
 try{
  if(argc==3&&std::string(argv[1])=="world-plan"){
   ii::World world(std::filesystem::path(argv[2])/"world.tsv");
   std::string line;
   while(std::getline(std::cin,line)){
    if(line=="exit")break;
    std::istringstream in(line);U w,h,n;size_t budget;ii::Point start,goal;
    if(!(in>>w>>h>>start.first>>start.second>>goal.first>>goal.second>>budget>>n)||n>1024||budget>1000000){std::cout<<"invalid\t0\n";continue;}
    std::set<ii::Point> obstacles;bool valid=true;
    for(U i=0;i<n;++i){ii::Point p;if(!(in>>p.first>>p.second)||!obstacles.insert(p).second){valid=false;break;}}
    std::string extra;
    if(!valid||in>>extra){std::cout<<"invalid\t0\n";continue;}
    auto r=world.plan(w,h,start,goal,obstacles,budget);std::cout<<r.status<<'\t'<<r.used;
    for(auto& action:r.actions)std::cout<<'\t'<<action;
    std::cout<<'\n';
   }
   return 0;
  }
  if(argc<2||std::string(argv[1])!="chat")return baseline_main(argc,argv);
  req(argc==4||argc==5,"usage: ii chat SNAPSHOT MODELS [SKILL_FILE]");
  auto s=readfile(argv[2]);std::filesystem::path dir(argv[3]);ii::Agent a(s,dir,argc==5?std::filesystem::path(argv[4]):dir/"skills.tsv");
  std::string line;while(std::getline(std::cin,line)){if(line=="exit")break;ii::print(a.ask(line));}
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

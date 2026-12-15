#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <limits>
#include <map>
#include <numeric>
#include <optional>
#include <random>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <charconv>
#include <filesystem>
namespace pp{
using V=std::vector<int>;using F=std::vector<unsigned>;
constexpr unsigned H=2048,P=512;
const std::vector<std::string> vocab={"n0","n1","n2","n3","n4","n5","n6","n7","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","c10","c12","c15","c20","c24","c25","c30","c50","c60","c100","c1000","+","-","*","/","STOP"};
constexpr int C=34,O=29,STOP=33;
using Scores=std::array<float,C>;
void req(bool v,const char* why){if(!v)throw std::runtime_error(why);}
unsigned hash(const std::string& s,unsigned mod){uint32_t h=2166136261u;for(unsigned char c:s){h^=c;h*=16777619u;}return h%mod;}
struct Rat{
 int64_t n=0,d=1;
 static std::optional<Rat> make(__int128 n,__int128 d){
  if(!d)return {};
  if(d<0){n=-n;d=-d;}
  auto a=n<0?-n:n,b=d;while(b){auto r=a%b;a=b;b=r;}
  n/=a;d/=a;if(n < -1000000000000LL||n>1000000000000LL||d>100000000LL)return {};
  return Rat{int64_t(n),int64_t(d)};
 }
 auto operator<=>(const Rat&)const=default;
};
std::optional<Rat> op(Rat a,Rat b,int token){
 __int128 x=a.n,y=b.n,u=a.d,v=b.d;
 if(token==O)return Rat::make(x*v+y*u,u*v);
 if(token==O+1)return Rat::make(x*v-y*u,u*v);
 if(token==O+2)return Rat::make(x*y,u*v);
 if(token==O+3)return Rat::make(x*v,u*y);
 return {};
}
std::optional<Rat> number(std::string s){
 if(s.size()>24)return {};
 s.erase(std::remove(s.begin(),s.end(),','),s.end());
 __int128 n=0,d=1;bool frac=false;unsigned digits=0;
 for(char c:s){
  if(c=='.'&&!frac){frac=true;continue;}
  if(c<'0'||c>'9')return {};
  ++digits;n=n*10+c-'0';if(frac)d*=10;
  if(n>1000000000000000LL||d>100000000LL)return {};
 }
 if(!digits)return {};
 return Rat::make(n,d);
}
struct Question{std::vector<Rat> nums;F f;bool valid=false;};
Question parse(const std::string& q){
 Question r;if(q.size()>1800)return r;
 static const std::regex num(R"((^|[^A-Za-z0-9_])([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)(?![A-Za-z0-9_]))");
 std::string masked;size_t end=0;
 for(std::sregex_iterator i(q.begin(),q.end(),num),last;i!=last;++i){
  auto m=*i;size_t start=size_t(m.position(2));auto v=number(m.str(2));
  if(!v||r.nums.size()>=8)return r;
  masked+=q.substr(end,start-end)+" n"+std::to_string(r.nums.size())+" ";
  end=start+size_t(m.length(2));r.nums.push_back(*v);
 }
 masked+=q.substr(end);
 if(r.nums.size()<2)return r;
 std::vector<std::string> words;std::string t;
 for(unsigned char c:masked){
  if((c>='a'&&c<='z')||(c>='0'&&c<='9')||(c>='A'&&c<='Z')){
   t+=char(c>='A'&&c<='Z'?c+32:c);
  }else if(!t.empty()){words.push_back(t);t.clear();}
 }
 if(!t.empty())words.push_back(t);
 if(words.size()>240)return r;
 auto add=[&](const std::string& s){r.f.push_back(hash(s,H));};
 add("count:"+std::to_string(r.nums.size()));
 for(size_t i=0;i<words.size();++i){
  add("u:"+words[i]);
  if(i)add("b:"+words[i-1]+"|"+words[i]);
  if(words[i].size()==2&&words[i][0]=='n'&&words[i][1]>='0'&&words[i][1]<='7'){
   for(int d=-3;d<=3;++d)if(d&&int(i)+d>=0&&int(i)+d<int(words.size()))
    add("slot:"+words[i]+":"+std::to_string(d)+":"+words[size_t(int(i)+d)]);
  }
  if(i+15>=words.size())add("tail:"+words[i]);
 }
 std::sort(r.f.begin(),r.f.end());r.f.erase(std::unique(r.f.begin(),r.f.end()),r.f.end());
 r.valid=true;return r;
}
struct Prefix{
 V seq;int depth=0,ops=0;bool slot=false;
 void append(int t){seq.push_back(t);if(t<O){++depth;if(t<8)slot=true;}else if(t<STOP){--depth;++ops;}}
 int phase()const{return depth==0?0:depth==1?1:2;}
};
bool allowed(const Prefix& s,int t,int count){
 if(t==STOP)return s.depth==1&&s.ops>0&&s.slot;
 if(t<O)return (t>=8||t<count)&&s.depth<5&&s.seq.size()+size_t(s.depth)+1<16;
 return s.depth>=2&&s.ops<7;
}
F prefix(const Prefix& s,int n){
 F f;auto add=[&](const std::string& x){f.push_back(hash(x,P));};
 add("bias");add("depth:"+std::to_string(s.depth));add("ops:"+std::to_string(s.ops));
 add("step:"+std::to_string(s.seq.size()));add("n:"+std::to_string(n)+":"+std::to_string(s.depth));
 if(!s.seq.empty())add("last:"+std::to_string(s.seq.back()));
 if(s.seq.size()>1)add("prev:"+std::to_string(s.seq[s.seq.size()-2])+":"+std::to_string(s.seq.back()));
 for(int i=0;i<n;++i)if(std::find(s.seq.begin(),s.seq.end(),i)!=s.seq.end())add("used:"+std::to_string(i));
 return f;
}
struct Model{
 std::vector<float> text=std::vector<float>(3*H*C),hist=std::vector<float>(P*C);
 Scores base(const Question& q,int phase)const{
  Scores z{};float k=1/std::sqrt(float(q.f.size()));
  for(auto f:q.f){auto p=&text[(phase*H+f)*C];for(int c=0;c<C;++c)z[c]+=p[c]*k;}
  return z;
 }
 Scores logits(const Scores& b,const F& f)const{
  Scores z=b;float k=1/std::sqrt(float(f.size()));
  for(auto a:f){auto p=&hist[a*C];for(int c=0;c<C;++c)z[c]+=p[c]*k;}
  return z;
 }
 Scores probability(Scores z,const Prefix& s,int n)const{
  float m=-1e30f;
  for(int c=0;c<C;++c)if(allowed(s,c,n))m=std::max(m,z[c]);
  float sum=0;
  for(int c=0;c<C;++c){z[c]=allowed(s,c,n)?std::exp(z[c]-m):0;sum+=z[c];}
  if(sum>0)for(auto& x:z)x/=sum;
  return z;
 }
 void save(const std::string& path)const{
  std::ofstream out(path,std::ios::binary);out.write("II-DEC-1",8);
  out.write(reinterpret_cast<const char*>(text.data()),text.size()*sizeof(float));
  out.write(reinterpret_cast<const char*>(hist.data()),hist.size()*sizeof(float));req(bool(out),"write");
 }
 void load(const std::string& path){
  std::ifstream in(path,std::ios::binary);char magic[8];req(bool(in.read(magic,8))&&std::string(magic,8)=="II-DEC-1","model magic");
  req(bool(in.read(reinterpret_cast<char*>(text.data()),text.size()*sizeof(float))),"model text");
  req(bool(in.read(reinterpret_cast<char*>(hist.data()),hist.size()*sizeof(float))),"model history");
  char extra;req(!in.get(extra)&&in.eof(),"model trailing");
  for(auto* v:{&text,&hist})for(float x:*v)req(std::isfinite(x)&&std::abs(x)<1000,"weight");
 }
};
struct Example{Question q;V code;};
std::vector<Example> read(const std::string& path){
 std::ifstream in(path);std::string line;std::vector<Example> data;req(bool(in),"data");
 while(std::getline(in,line)){
  auto tab=line.find('\t');req(tab!=std::string::npos,"row");
  auto q=parse(line.substr(0,tab));if(!q.valid)continue;
  std::istringstream ss(line.substr(tab+1));std::string word;Prefix p;bool ok=true;
  while(ss>>word){
   auto i=std::find(vocab.begin(),vocab.end(),word);req(i!=vocab.end(),"token");
   int c=int(i-vocab.begin());if(c==STOP||!allowed(p,c,int(q.nums.size()))){ok=false;break;}p.append(c);
  }
  if(!ok||!allowed(p,STOP,int(q.nums.size())))continue;
  p.seq.push_back(STOP);data.push_back({std::move(q),std::move(p.seq)});
 }
 return data;
}
void train(Model& m,std::vector<Example>& data,int epochs){
 std::vector<float> gt(m.text.size(),0.05f),gh(m.hist.size(),0.05f);
 std::mt19937 rng(2026121508u);std::vector<size_t> order(data.size());std::iota(order.begin(),order.end(),0);
 auto update=[](float* w,float* g,const Scores& d,float k){for(int c=0;c<C;++c){float a=d[c]*k;g[c]+=a*a;w[c]-=.095f*a/std::sqrt(g[c]);}};
 for(int epoch=0;epoch<epochs;++epoch){
  std::shuffle(order.begin(),order.end(),rng);double loss=0;size_t steps=0,correct=0;
  for(auto i:order){
   auto& e=data[i];Prefix p;
   std::array<Scores,3> bases{m.base(e.q,0),m.base(e.q,1),m.base(e.q,2)},ds{};
   std::array<int,3> count{};
   for(int target:e.code){
    int ph=p.phase();auto f=prefix(p,int(e.q.nums.size()));
    auto z=m.probability(m.logits(bases[ph],f),p,int(e.q.nums.size()));
    loss-=std::log(std::max(z[target],1e-20f));++steps;correct+=int(std::max_element(z.begin(),z.end())-z.begin())==target;
    z[target]-=1;
    for(int c=0;c<C;++c)ds[ph][c]+=z[c];
    ++count[ph];float scale=1/std::sqrt(float(f.size()));
    for(auto a:f)update(&m.hist[a*C],&gh[a*C],z,scale);
    if(target!=STOP)p.append(target);
   }
   for(int ph=0;ph<3;++ph)if(count[ph]){
    float k=1/std::sqrt(float(e.q.f.size()*size_t(count[ph])));
    for(auto a:e.q.f)update(&m.text[(ph*H+a)*C],&gt[(ph*H+a)*C],ds[ph],k);
   }
  }
  std::cerr<<"epoch="<<epoch+1<<" tokens="<<steps<<" loss="<<loss/steps<<" teacher_accuracy="<<double(correct)/steps<<'\n';
 }
}
std::optional<Rat> atom(int t,const Question& q){
 if(t<8){if(size_t(t)>=q.nums.size())return {};return q.nums[t];}
 return number(vocab[t].substr(1));
}
std::optional<Rat> stack_eval(const V& code,const Question& q){
 std::vector<Rat> st;for(int t:code){
  if(t<O){auto a=atom(t,q);if(!a)return {};st.push_back(*a);}
  else{if(st.size()<2)return {};auto b=st.back();st.pop_back();auto a=st.back();st.pop_back();auto v=op(a,b,t);if(!v)return {};st.push_back(*v);}
 }
 if(st.size()!=1)return {};
 return st[0];
}
std::optional<Rat> tree_eval(const V& code,int& pos,const Question& q){
 if(pos<0)return {};
 int t=code[size_t(pos--)];
 if(t<O)return atom(t,q);
 auto b=tree_eval(code,pos,q);auto a=tree_eval(code,pos,q);if(!a||!b)return {};
 return op(*a,*b,t);
}
struct Hyp{Prefix p;double logp=0;};
struct Answer{V code;Rat value;double score=0,margin=0;bool ok=false;};
Answer decode(const Model& m,const Question& q){
 if(!q.valid)return {};
 constexpr size_t width=10;
 std::array<Scores,3> base{m.base(q,0),m.base(q,1),m.base(q,2)};
 std::vector<Hyp> beam(1);std::vector<Answer> done;
 for(unsigned step=0;step<16&&!beam.empty();++step){
  std::vector<Hyp> next;
  for(auto& h:beam){
   auto z=m.probability(m.logits(base[h.p.phase()],prefix(h.p,int(q.nums.size()))),h.p,int(q.nums.size()));
   std::array<int,C> rank{};std::iota(rank.begin(),rank.end(),0);
   std::partial_sort(rank.begin(),rank.begin()+width,rank.end(),[&](int a,int b){return z[a]==z[b]?a<b:z[a]>z[b];});
   for(size_t i=0;i<width;++i){
    int t=rank[i];if(z[t]<=0)continue;
    double lp=h.logp+std::log(z[t]);
    if(t==STOP){
     auto v=stack_eval(h.p.seq,q);int p=int(h.p.seq.size())-1;auto w=tree_eval(h.p.seq,p,q);
     if(v&&w&&*v==*w&&p==-1)done.push_back({h.p.seq,*v,lp/std::pow(double(step+1),.70),0,true});
    }else{
     auto s=h;s.p.append(t);s.logp=lp;next.push_back(std::move(s));
    }
   }
  }
  std::sort(next.begin(),next.end(),[](auto& a,auto& b){return a.logp==b.logp?a.p.seq<b.p.seq:a.logp>b.logp;});
  if(next.size()>width)next.resize(width);
  beam=std::move(next);
 }
 if(done.empty())return {};
 std::sort(done.begin(),done.end(),[](auto& a,auto& b){return a.score==b.score?a.code<b.code:a.score>b.score;});
 auto best=done.front();best.margin=1;
 for(size_t i=1;i<done.size();++i)if(done[i].value!=best.value){best.margin=best.score-done[i].score;break;}
 return best;
}
void print(const Answer& a){
 if(!a.ok){std::cout<<"unsupported\t-\t0\t0\t-\n";return;}
 std::cout<<"candidate\t"<<a.value.n<<'/'<<a.value.d<<'\t'<<std::setprecision(9)<<a.score<<'\t'<<a.margin<<'\t';
 for(size_t i=0;i<a.code.size();++i){if(i)std::cout<<' ';std::cout<<vocab[a.code[i]];}
 std::cout<<'\n';
}
}
int main(int argc,char** argv){
 try{
  pp::req(argc>=2,"mode");std::string mode=argv[1];pp::Model m;
  if(mode=="train"&&argc==5){
   auto d=pp::read(argv[2]);pp::req(!d.empty(),"empty train");std::cerr<<"train_examples="<<d.size()<<'\n';
   int epochs=std::stoi(argv[4]);pp::req(epochs>0&&epochs<=30,"epochs");pp::train(m,d,epochs);m.save(argv[3]);return 0;
  }
  pp::req(mode=="predict"&&argc==3,"mode");m.load(argv[2]);std::string line;
  while(std::getline(std::cin,line)){if(line=="exit")break;pp::print(pp::decode(m,pp::parse(line)));}
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

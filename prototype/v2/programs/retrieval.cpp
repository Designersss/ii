#define main decoder_main
#include "decoder.cpp"
#undef main
namespace pp {
struct Neighbor {F features;V code;unsigned count;float norm=0;};
struct Retrieval {
 std::vector<Neighbor> data;
 std::array<float,H> idf{};
 void fit(const std::vector<Example>& ex){
  std::array<unsigned,H> df{};
  for(auto& e:ex)for(auto f:e.q.f)++df[f];
  for(unsigned i=0;i<H;++i)idf[i]=float(std::log((1.0+ex.size())/(1.0+df[i]))+1);
  for(auto& e:ex){
   Neighbor n{e.q.f,e.code,unsigned(e.q.nums.size()),0};
   n.code.pop_back();
   for(auto f:n.features)n.norm+=idf[f]*idf[f];
   n.norm=std::sqrt(n.norm);data.push_back(std::move(n));
  }
 }
 template<class T>static void put(std::ostream& f,const T& x){f.write(reinterpret_cast<const char*>(&x),sizeof(x));}
 template<class T>static T get(std::istream& f){T x{};req(bool(f.read(reinterpret_cast<char*>(&x),sizeof(x))),"retrieval truncated");return x;}
 void save(const std::string& path)const{
  std::ofstream f(path,std::ios::binary);f.write("II-RET-1",8);
  put(f,uint32_t(data.size()));for(float x:idf)put(f,x);
  for(auto& n:data){
   put(f,uint32_t(n.count));put(f,uint32_t(n.features.size()));put(f,uint32_t(n.code.size()));
   for(auto x:n.features)put(f,uint16_t(x));
   for(auto x:n.code)put(f,uint8_t(x));
  }req(bool(f),"retrieval save");
 }
 void load(const std::string& path){
  std::ifstream f(path,std::ios::binary);char magic[8];req(bool(f.read(magic,8))&&std::string(magic,8)=="II-RET-1","retrieval magic");
  auto count=get<uint32_t>(f);req(count>0&&count<=100000,"retrieval count");
  for(auto& x:idf){x=get<float>(f);req(std::isfinite(x)&&x>=1&&x<20,"idf");}
  data.reserve(count);
  for(unsigned i=0;i<count;++i){
   Neighbor n{};n.count=get<uint32_t>(f);auto nf=get<uint32_t>(f),nc=get<uint32_t>(f);
   req(n.count>=2&&n.count<=8&&nf>0&&nf<=H&&nc>0&&nc<=15,"retrieval row");
   for(unsigned j=0;j<nf;++j){auto a=get<uint16_t>(f);req(a<H&&(n.features.empty()||a>n.features.back()),"retrieval feature");n.features.push_back(a);n.norm+=idf[a]*idf[a];}
   n.norm=std::sqrt(n.norm);Prefix p;
   for(unsigned j=0;j<nc;++j){auto a=get<uint8_t>(f);req(a<STOP&&allowed(p,a,int(n.count)),"retrieval code");n.code.push_back(a);p.append(a);}
   req(allowed(p,STOP,int(n.count)),"retrieval stop");data.push_back(std::move(n));
  }char extra;req(!f.get(extra)&&f.eof(),"retrieval trailing");
 }
 Answer predict(const Question& q)const{
  if(!q.valid)return {};
  std::array<float,H> weights{};float norm=0;
  for(auto f:q.f){weights[f]=idf[f]*idf[f];norm+=weights[f];}norm=std::sqrt(norm);
  struct Hit{float sim;size_t id;};std::vector<Hit> hits;
  for(size_t i=0;i<data.size();++i){
   auto& n=data[i];if(n.count!=q.nums.size())continue;
   float dot=0;for(auto f:n.features)dot+=weights[f];
   float sim=dot/(norm*n.norm);if(sim>0)hits.push_back({sim,i});
  }
  std::sort(hits.begin(),hits.end(),[](auto a,auto b){return a.sim==b.sim?a.id<b.id:a.sim>b.sim;});
  if(hits.size()>8)hits.resize(8);
  struct Group{double weight=0;float best=0;V code;};
  std::map<Rat,Group> groups;double total=0;
  for(auto h:hits){
   auto& n=data[h.id];auto v=stack_eval(n.code,q);int p=int(n.code.size())-1;auto w=tree_eval(n.code,p,q);
   if(!v||!w||*v!=*w||p!=-1)continue;
   double weight=std::pow(double(h.sim),6);total+=weight;
   auto& g=groups[*v];g.weight+=weight;if(h.sim>g.best){g.best=h.sim;g.code=n.code;}
  }
  if(groups.empty())return {};
  auto it=std::max_element(groups.begin(),groups.end(),[](auto& a,auto& b){return a.second.weight<b.second.weight;});
  double runner=0;for(auto& [v,g]:groups)if(v!=it->first)runner=std::max(runner,g.weight);
  return {it->second.code,it->first,it->second.best,(it->second.weight-runner)/total,true};
 }
};
}
int main(int argc,char** argv){
 try{
  pp::req(argc>=2,"mode");std::string mode=argv[1];pp::Retrieval r;
  if(mode=="fit"&&argc==4){auto d=pp::read(argv[2]);pp::req(!d.empty(),"empty train");r.fit(d);r.save(argv[3]);std::cerr<<"retrieval_examples="<<d.size()<<'\n';return 0;}
  pp::req(mode=="predict"&&argc==3,"mode");r.load(argv[2]);std::string line;
  while(std::getline(std::cin,line)){if(line=="exit")break;pp::print(r.predict(pp::parse(line)));}
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

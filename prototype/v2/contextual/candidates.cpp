#define main decoder_main
#include "../programs/decoder.cpp"
#undef main
#include "retrieval_embed.hpp"
// Laboratory candidate enumeration, no gold labels or program execution side effects.
int main(int argc,char** argv){
 try{
  pp::req(argc==2,"model path");pp::Retrieval model;model.load(argv[1]);
  std::string line;
  while(std::getline(std::cin,line)){
   if(line=="exit")break;
   auto q=pp::parse(line);
   if(!q.valid){std::cout<<"-\n";continue;}
   std::array<float,pp::H> weights{};float norm=0;
   for(auto f:q.f){weights[f]=model.idf[f]*model.idf[f];norm+=weights[f];}
   norm=std::sqrt(norm);
   std::vector<std::pair<float,size_t>> hits;
   for(size_t i=0;i<model.data.size();++i){
    const auto& n=model.data[i];if(n.count!=q.nums.size())continue;
    float dot=0;for(auto f:n.features)dot+=weights[f];
    float s=dot/(norm*n.norm);if(s>0)hits.emplace_back(s,i);
   }
   std::sort(hits.begin(),hits.end(),[](auto a,auto b){return a.first==b.first?a.second<b.second:a.first>b.first;});
   std::map<pp::V,float> unique;size_t examined=0;
   for(auto [s,i]:hits){
    if(examined++==32)break;
    auto& p=model.data[i].code;
    auto v=pp::stack_eval(p,q);int pos=int(p.size())-1;auto w=pp::tree_eval(p,pos,q);
    if(!v||!w||*v!=*w||pos!=-1)continue;
    unique.try_emplace(p,s);
   }
   if(unique.empty()){std::cout<<"-\n";continue;}
   bool first=true;
   for(auto& [p,s]:unique){
    auto v=pp::stack_eval(p,q);
    if(!first){std::cout<<'\t';}
    first=false;std::cout<<std::setprecision(9)<<s<<'|'<<v->n<<'/'<<v->d<<'|';
    for(size_t j=0;j<p.size();++j){if(j)std::cout<<' ';std::cout<<pp::vocab[p[j]];}
   }
   std::cout<<'\n';
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

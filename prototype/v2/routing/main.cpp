#include "core_embed.hpp"
#include "runtime.hpp"
int main(int argc,char** argv){
 try{
  if(argc<2||std::string(argv[1])!="learned")return baseline_main(argc,argv);
  req(argc==4,"usage: ii learned SNAPSHOT POLICY");
  auto policy=hybrid::load(argv[3]);
  auto s=readfile(argv[2]);v2::Engine e(s);
  std::string line;
  while(std::getline(std::cin,line)){
   std::istringstream in(line);std::string op,extra;
   if(!(in>>op))continue;
   if(op=="exit")break;
   if(op=="ask"){
    U p,x,y,sc,v,a;size_t budget;
    if(!(in>>p>>x>>y>>sc>>v>>a>>budget)||in>>extra||budget>1000000){std::cout<<"invalid\n";continue;}
    v2::emit(e.solve({{p,x,y},sc,v,a,budget},false,hybrid::learned,policy.get()),s);
   }else if(op=="calc"){
    v2::Numeric n{};int64_t value=0;
    if(!(in>>n.a>>n.op>>n.b>>n.budget)||in>>extra||n.budget>1000000){std::cout<<"invalid\n";continue;}
    auto z=v2::calculate(n,value);std::cout<<v2::name(z.status)<<'\t'<<z.method<<'\t'<<z.used;
    if(z.status==v2::Status::supported)std::cout<<'\t'<<value;
    std::cout<<'\n';
   }else std::cout<<"unsupported\n";
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

#include "integrated_embed.hpp"
#define main decoder_main
#include "decoder.cpp"
#undef main
#include "retrieval_embed.hpp"
namespace program_runtime {
void gate(const char* path){
 std::ifstream in(path);std::string line;
 pp::req(bool(std::getline(in,line))&&line=="II-PROGRAM-GATE-1","gate version");
 pp::req(bool(std::getline(in,line))&&line=="diagnostic mixed-retrieval","gate method");
 pp::req(bool(std::getline(in,line))&&line=="promoted none","gate not approved");
 pp::req(!std::getline(in,line)&&in.eof(),"gate trailing");
}
void controls(){
 using namespace pp;
 auto q=parse("There are 3 and 4.");
 pp::req(q.valid&&q.nums.size()==2,"parse");
 V code{0,1,O+3};auto a=stack_eval(code,q);int i=int(code.size())-1;auto b=tree_eval(code,i,q);
 pp::req(a&&b&&*a==Rat{3,4}&&a==b&&i==-1,"fraction");
 auto z=parse("There are 8 and 0.");
 pp::req(!stack_eval(code,z),"divide zero");
 pp::req(!stack_eval(V{O},q),"invalid stack");
 pp::req(!parse("There are no numbers.").valid,"missing numbers");
 std::cout<<"program controls=5 PASS\n";
}
}
int main(int argc,char** argv){
 try{
  if(argc>1&&std::string(argv[1])=="program-control"){program_runtime::controls();return 0;}
  if(argc>1&&std::string(argv[1])=="word-problem"){
   pp::req(argc==3,"usage: word-problem GATE");program_runtime::gate(argv[2]);
   std::string line;while(std::getline(std::cin,line)){if(line=="exit")break;std::cout<<"unsupported\t-\tsemantic-gate-failed\n";}
   return 0;
  }
  if(argc>1&&std::string(argv[1])=="research-word-problem"){
   pp::req(argc==4,"usage: research-word-problem MODEL GATE");program_runtime::gate(argv[3]);
   pp::Retrieval model;model.load(argv[2]);std::string line;
   while(std::getline(std::cin,line)){if(line=="exit")break;pp::print(model.predict(pp::parse(line)));}
   return 0;
  }
  return integrated_main(argc,argv);
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

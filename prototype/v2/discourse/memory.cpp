#include "evidence_embed.hpp"
#include <sstream>
#include <set>
struct Entry{std::string place;U line,antecedent,record,anchor_record;};
struct Context{
 Memory mem;U scope=1,last=0;
 std::map<std::string,Entry> state;
 U anchor=0;std::map<std::string,U> anchor_records;
 void clear(U line){req(line>last,"order");last=line;state.clear();anchor=0;anchor_records.clear();}
 void reset(){req(scope<inf-1,"scope");++scope;last=0;state.clear();anchor=0;anchor_records.clear();mem=Memory{};}
 void move(U line,const std::string& loc,const std::vector<std::string>& actors,U ref){
  req(line>last&&ref<line&&!actors.empty()&&actors.size()<=4,"event");
  std::set<std::string> unique(actors.begin(),actors.end());req(unique.size()==actors.size(),"duplicate actor");
  if(ref){
   req(ref==anchor&&anchor_records.size()==actors.size(),"antecedent mismatch");
   for(auto& actor:actors){
    auto it=anchor_records.find(actor);req(it!=anchor_records.end(),"antecedent actor");
    U record=it->second;
    req(mem.verifies({record+1,scope},ref,last,record,true),"antecedent evidence");
   }
  }
  auto src=mem.source("sentence:"+std::to_string(line));last=line;
  if(!ref){anchor=line;anchor_records.clear();}
  for(auto& actor:actors){
   U key=U(mem.records.size()+1);
   U id=mem.add({{key,scope},src,line,inf,line,inf,true});
   state[actor]={loc,line,ref,id,ref?anchor_records.at(actor):inf};
   if(!ref)anchor_records.emplace(actor,id);
  }
 }
 std::string ask(const std::string& actor){
  auto i=state.find(actor);if(i==state.end())return "unknown";
  auto& v=i->second;
  req(mem.verifies({v.record+1,scope},last,last,v.record,true),"proof");
  req(mem.sources[mem.records[v.record].source].locator=="sentence:"+std::to_string(v.line),"event source");
  std::string out="hypothesis\t"+v.place+"\t";
  if(v.antecedent){
   req(v.anchor_record<mem.records.size()&&mem.verifies({v.anchor_record+1,scope},v.antecedent,last,v.anchor_record,true),"anchor proof");
   req(mem.sources[mem.records[v.anchor_record].source].locator=="sentence:"+std::to_string(v.antecedent),"anchor source");
   out+=std::to_string(v.antecedent)+",";
  }
  return out+std::to_string(v.line);
 }
};
int main(int argc,char** argv){
 try{
  Context c;
  if(argc==2&&std::string(argv[1])=="control"){
   c.move(1,"office",{"Mary","John"},0);c.move(2,"hallway",{"Mary","John"},1);
   req(c.ask("Mary")=="hypothesis\thallway\t1,2","reference");
   req(c.ask("John")==c.ask("Mary"),"group");
   req(c.ask("Sandra")=="unknown","unknown");
   bool wrong=false;try{c.move(3,"garden",{"Sandra","John"},1);}catch(...){wrong=true;}req(wrong,"wrong antecedent group");
   c.move(3,"garden",{"Sandra"},0);
   req(c.ask("Mary")=="hypothesis\thallway\t1,2","historical anchor");
   bool stale=false;try{c.move(4,"office",{"Mary","John"},1);}catch(...){stale=true;}req(stale,"stale antecedent");
   c.clear(4);req(c.ask("Mary")=="unknown","invalidate");
   c.reset();req(c.ask("John")=="unknown","scope");
   bool bad=false;try{c.move(2,"garden",{"Mary"},1);}catch(...){bad=true;}req(bad,"missing reference");
   std::cout<<"controls=9 PASS\n";return 0;
  }
  req(argc==1,"mode");std::string line;
  while(std::getline(std::cin,line)){
   std::istringstream s(line);std::string op,extra;
   req(bool(s>>op),"command");
   if(op=="exit")break;
   if(op=="reset"){req(!(s>>extra),"trailing");c.reset();}
   else if(op=="clear"){U id;req(bool(s>>id)&&!(s>>extra),"clear");c.clear(id);}
   else if(op=="move"){
    U id,ref,n;std::string loc;req(bool(s>>id>>ref>>loc>>n)&&n>0&&n<=4,"move");
    std::vector<std::string> a(n);for(auto& x:a)req(bool(s>>x),"actor");
    req(!(s>>extra),"trailing");c.move(id,loc,a,ref);
   }else if(op=="ask"){std::string who;req(bool(s>>who)&&!(s>>extra),"ask");std::cout<<c.ask(who)<<'\n';}
   else req(false,"unknown command");
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

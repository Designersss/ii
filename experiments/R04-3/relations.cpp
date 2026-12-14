#include "relations.hpp"
using namespace ii::relations;
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    Memory m;auto a=m.declare(Kind::Object,"a","box"),b=m.declare(Kind::Object,"b","box"),c=m.declare(Kind::Object,"c","room");
    auto t=m.declare(Kind::Concept,"t","container");Relations r(m);
    r.define("inside",Kind::Object,Kind::Object);r.define("inside",Kind::Object,Kind::Object);
    r.define("instance",Kind::Object,Kind::Concept);r.define("near",Kind::Object,Kind::Object);
    r.observe(a,"inside",b,true);r.observe(a,"inside",b,true);r.observe(b,"inside",c,true);
    require(r.query(a,"inside",b)==Truth::True&&r.query(b,"inside",a)==Truth::Unknown,"direction");
    require(r.query(a,"inside",c)==Truth::Unknown&&r.query(a,"near",b)==Truth::Unknown,"no implicit inference");
    r.observe(b,"inside",a,false);require(r.query(b,"inside",a)==Truth::False,"explicit negative");
    r.observe(a,"inside",b,false);require(r.query(a,"inside",b)==Truth::Conflict,"retain contradiction");
    r.observe(a,"instance",t,true);require(r.query(a,"instance",t)==Truth::True,"typed endpoints");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{r.define("",Kind::Object,Kind::Object);});reject([&]{r.define("inside",Kind::Concept,Kind::Object);});
    reject([&]{r.observe(a,"missing",b,true);});reject([&]{r.observe(t,"inside",b,true);});
    reject([&]{r.observe(a,"instance",b,true);});reject([&]{r.observe(0,"inside",b,true);});
    reject([&]{r.query(a,"inside",999);});reject([&]{r.query(a,"missing",b);});
    require(rejected==8&&r.size()==4&&r.query(a,"inside",b)==Truth::Conflict,"invalid state unchanged");
    Memory g;Relations s(g);std::vector<Id> ids;std::string names[]={"inside","near","part_of"};
    for(int i=0;i<40;++i)ids.push_back(g.declare(Kind::Object,"o"+std::to_string(i),"object"));
    for(auto& n:names)s.define(n,Kind::Object,Kind::Object);
    std::mt19937 rng(70403);unsigned oracle[3][40][40]{};size_t counts[4]{};
    for(int k=0;k<3;++k)for(int i=0;i<40;++i)for(int j=0;j<40;++j){
        unsigned mask=rng()%4;oracle[k][i][j]=mask;
        if(mask&1){s.observe(ids[i],names[k],ids[j],true);s.observe(ids[i],names[k],ids[j],true);}
        if(mask&2)s.observe(ids[i],names[k],ids[j],false);
    }
    for(int k=0;k<3;++k)for(int i=0;i<40;++i)for(int j=0;j<40;++j){
        unsigned mask=oracle[k][i][j];require(s.query(ids[i],names[k],ids[j])==static_cast<Truth>(mask),"oracle");++counts[mask];
    }
    require(s.size()==counts[1]+counts[2]+counts[3],"fact count");
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<"\nobjects=40 relations=3 oracle_checks=4800 unknown="<<counts[0]<<" true="<<counts[1]<<" false="<<counts[2]<<" conflict="<<counts[3]<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

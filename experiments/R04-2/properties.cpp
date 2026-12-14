#include "entities.hpp"
#include <variant>
using Value=std::variant<bool,int64_t,std::string>;
enum class Type { Boolean, Integer, Text };
enum class State { Unknown, Known, Conflict };
struct Result { State state; std::set<Value> values; };
class Properties {
    const Memory& memory;
    std::map<std::string,Type> schema;
    std::map<std::pair<Id,std::string>,std::set<Value>> facts;
    void check(Id id,const std::string& key) const {
        if(memory.at(id).kind!=Kind::Object||!schema.contains(key))
            throw std::invalid_argument("invalid object or property");
    }
public:
    explicit Properties(const Memory& m):memory(m){}
    void define(const std::string& key,Type type){
        if(key.empty())throw std::invalid_argument("empty property");
        auto [it,inserted]=schema.emplace(key,type);
        if(!inserted&&it->second!=type)throw std::invalid_argument("schema conflict");
    }
    void observe(Id id,const std::string& key,const Value& value){
        check(id,key);
        if(value.index()!=static_cast<size_t>(schema.at(key)))throw std::invalid_argument("value type");
        facts[{id,key}].insert(value);
    }
    Result query(Id id,const std::string& key) const {
        check(id,key);
        auto it=facts.find({id,key});
        if(it==facts.end())return {State::Unknown,{}};
        return {it->second.size()==1?State::Known:State::Conflict,it->second};
    }
    size_t slots() const {return facts.size();}
};
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    Memory m; auto a=m.declare(Kind::Object,"a","box"),b=m.declare(Kind::Object,"b","box");
    auto c=m.declare(Kind::Concept,"c","box");
    Properties p(m);p.define("open",Type::Boolean);p.define("mass_g",Type::Integer);p.define("color",Type::Text);
    p.define("open",Type::Boolean);p.observe(a,"open",false);p.observe(a,"open",false);
    p.observe(a,"mass_g",int64_t(0));p.observe(a,"color",std::string(""));
    require(p.query(a,"open").values==std::set<Value>{false}&&p.query(a,"open").state==State::Known,"false known");
    require(p.query(b,"open").state==State::Unknown,"unknown distinct");
    require(p.query(a,"mass_g").values==std::set<Value>{int64_t(0)},"zero known");
    require(p.query(a,"color").values==std::set<Value>{std::string("")},"empty text known");
    p.observe(a,"open",true);p.observe(a,"open",true);
    require(p.query(a,"open").state==State::Conflict&&p.query(a,"open").values==std::set<Value>{false,true},"conflict retains both");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{p.define("open",Type::Text);});reject([&]{p.define("",Type::Integer);});
    reject([&]{p.observe(a,"open",int64_t(1));});reject([&]{p.observe(a,"missing",true);});
    reject([&]{p.observe(c,"open",true);});reject([&]{p.observe(0,"open",true);});
    reject([&]{p.query(999,"open");});reject([&]{p.query(b,"missing");});
    require(rejected==8&&p.slots()==3&&p.query(a,"open").state==State::Conflict&&p.query(b,"open").state==State::Unknown,"rejected state unchanged");
    Memory generated;Properties g(generated);g.define("flag",Type::Boolean);
    std::mt19937 rng(70402);size_t counts[3]{};
    for(int i=0;i<3000;++i){auto id=generated.declare(Kind::Object,"o"+std::to_string(i),"object");
        unsigned mask=rng()%4;if(mask&1)g.observe(id,"flag",false);if(mask&2)g.observe(id,"flag",true);
        if(mask&1)g.observe(id,"flag",false);
        auto r=g.query(id,"flag");State expected=mask==0?State::Unknown:mask==3?State::Conflict:State::Known;
        require(r.state==expected&&r.values.contains(Value(false))==bool(mask&1)&&r.values.contains(Value(true))==bool(mask&2),"mask oracle");++counts[static_cast<size_t>(expected)];
    }
    require(g.slots()==counts[1]+counts[2],"slot count");
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<"\nobjects=3000 unknown="<<counts[0]<<" known="<<counts[1]<<" conflict="<<counts[2]<<" oracle_checks=3000\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

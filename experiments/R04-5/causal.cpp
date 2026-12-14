#include <array>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
using Id=unsigned;
struct Gate { Id a,b; unsigned table; };
struct Count { unsigned yes,total; bool operator==(const Count&) const=default; };
struct Fix { Id id; bool value; };
class Model {
    unsigned roots;
    std::vector<Gate> gates;
    void check(Id id) const { if(id>=size())throw std::invalid_argument("unknown variable"); }
public:
    explicit Model(unsigned n):roots(n){if(n==0||n>12)throw std::invalid_argument("root count");}
    unsigned size() const {return roots+static_cast<unsigned>(gates.size());}
    Id add(Id a,Id b,unsigned table){
        check(a);check(b);if(table>15||size()>=64)throw std::invalid_argument("gate bounds");
        Id id=size();gates.push_back({a,b,table});return id;
    }
    Count count(Id target,std::optional<Fix> condition={},std::optional<Fix> intervention={}) const {
        check(target);if(condition)check(condition->id);if(intervention)check(intervention->id);
        Count result{};
        for(unsigned world=0;world<(1u<<roots);++world){
            std::array<bool,64> v{};
            for(Id i=0;i<roots;++i)v[i]=(world>>i)&1u;
            if(intervention&&intervention->id<roots)v[intervention->id]=intervention->value;
            for(Id i=roots;i<size();++i){const auto& g=gates[i-roots];
                v[i]=(g.table>>(2u*unsigned(v[g.a])+unsigned(v[g.b])))&1u;
                if(intervention&&intervention->id==i)v[i]=intervention->value;
            }
            if(condition&&v[condition->id]!=condition->value)continue;
            ++result.total;result.yes+=v[target];
        }
        return result;
    }
};
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    // Uniform independent binary root variables; table 12 copies first input.
    Model confounded(1);auto x=confounded.add(0,0,12),y=confounded.add(0,0,12);
    require(confounded.count(y,Fix{x,true})==Count{1,1},"observed association");
    require(confounded.count(y,{},Fix{x,true})==Count{1,2}&&confounded.count(y,{},Fix{x,false})==Count{1,2},"common cause not direct effect");
    Model chain(1);auto cx=chain.add(0,0,12),cy=chain.add(cx,cx,12);
    require(chain.count(cy,{},Fix{cx,true})==Count{2,2}&&chain.count(cy,{},Fix{cx,false})==Count{0,2},"chain intervention");
    Model conditions(2);auto both=conditions.add(0,1,8),either=conditions.add(0,1,14),never=conditions.add(0,1,0);
    require(conditions.count(both,{},Fix{0,false})==Count{0,4}&&conditions.count(both,{},Fix{0,true})==Count{2,4},"necessary not sufficient");
    require(conditions.count(either,{},Fix{0,true})==Count{4,4}&&conditions.count(either,{},Fix{0,false})==Count{2,4},"sufficient not necessary");
    require(conditions.count(0,Fix{never,true})==Count{0,0},"impossible observation no probability");
    require(conditions.count(both,{},Fix{both,true})==Count{4,4},"intervene target");
    unsigned rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([]{Model bad(0);});reject([]{Model bad(13);});reject([&]{chain.add(9,0,0);});reject([&]{chain.add(0,0,16);});
    reject([&]{chain.count(99);});reject([&]{chain.count(0,Fix{99,true});});reject([&]{chain.count(0,{},Fix{99,false});});
    require(rejected==7&&chain.size()==3,"rejected state");
    std::mt19937 rng(70405);unsigned checks=0;
    for(int trial=0;trial<100;++trial){
        Model m(3);std::vector<Gate> defs;
        for(Id i=3;i<8;++i){Gate g{static_cast<Id>(rng()%i),static_cast<Id>(rng()%i),static_cast<unsigned>(rng()%16)};defs.push_back(g);m.add(g.a,g.b,g.table);}
        // Independent recursive oracle uses the supplied equations without the forward evaluator.
        for(Id target=0;target<8;++target)for(Id selected=0;selected<8;++selected)for(bool value:{false,true}){
            Count observed{},forced{};
            for(unsigned world=0;world<8;++world){
                auto eval=[&](auto&& self,Id id,bool apply)->bool{
                    if(apply&&id==selected)return value;
                    if(id<3)return (world&(1u<<id))!=0;
                    const Gate& g=defs[id-3];bool a=self(self,g.a,apply),b=self(self,g.b,apply);
                    unsigned bit=a?(b?3u:2u):(b?1u:0u);return (g.table&(1u<<bit))!=0;
                };
                if(eval(eval,selected,false)==value){++observed.total;observed.yes+=eval(eval,target,false);}
                ++forced.total;forced.yes+=eval(eval,target,true);
            }
            require(m.count(target,Fix{selected,value})==observed,"observation oracle");
            require(m.count(target,{},Fix{selected,value})==forced,"intervention oracle");checks+=2;
        }
    }
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<"\nmodels=100 oracle_checks="<<checks<<" observation_checks="<<checks/2<<" intervention_checks="<<checks/2<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

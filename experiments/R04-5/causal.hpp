#pragma once
#include <array>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
namespace ii::causal {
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
}

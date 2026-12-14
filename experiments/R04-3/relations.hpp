#pragma once
#include "entities.hpp"
#include <tuple>
namespace ii::relations {
enum class Truth { Unknown, True, False, Conflict };
class Relations {
    const Memory& memory;
    std::map<std::string,std::pair<Kind,Kind>> schema;
    std::map<std::tuple<Id,std::string,Id>,unsigned> facts;
    void check(Id a,const std::string& r,Id b) const {
        auto it=schema.find(r);
        if(it==schema.end()||memory.at(a).kind!=it->second.first||memory.at(b).kind!=it->second.second)
            throw std::invalid_argument("relation types");
    }
public:
    explicit Relations(const Memory& m):memory(m){}
    void define(const std::string& r,Kind a,Kind b){
        if(r.empty())throw std::invalid_argument("empty relation");
        auto [it,inserted]=schema.emplace(r,std::pair{a,b});
        if(!inserted&&it->second!=std::pair{a,b})throw std::invalid_argument("schema conflict");
    }
    void observe(Id a,const std::string& r,Id b,bool positive){
        check(a,r,b);facts[{a,r,b}]|=positive?1u:2u;
    }
    Truth query(Id a,const std::string& r,Id b) const {
        check(a,r,b);auto it=facts.find({a,r,b});
        return it==facts.end()?Truth::Unknown:static_cast<Truth>(it->second);
    }
    size_t size() const {return facts.size();}
};
}

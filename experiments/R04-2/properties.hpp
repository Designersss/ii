#pragma once
#include "entities.hpp"
#include <variant>
namespace ii::properties {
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
}

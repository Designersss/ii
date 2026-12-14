#pragma once
#include <cstdint>
#include <iostream>
#include <map>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using Id=uint32_t;
enum class Kind { Object, Concept };
enum class Membership { Unknown, Known };
struct Entity { Kind kind; std::string key, label; };
class Memory {
    std::vector<Entity> entities;
    std::map<std::string,Id> keys;
    std::set<std::pair<Id,Id>> memberships;
public:
    Id declare(Kind kind,const std::string& key,const std::string& label) {
        if(key.empty()||label.empty()) throw std::invalid_argument("empty identity or label");
        if(auto it=keys.find(key);it!=keys.end()) {
            const auto& e=at(it->second);
            if(e.kind!=kind||e.label!=label) throw std::invalid_argument("identity conflict");
            return it->second;
        }
        if(entities.size()>=UINT32_MAX) throw std::length_error("identity capacity");
        Id id=static_cast<Id>(entities.size()+1);
        entities.push_back({kind,key,label});
        try { keys.emplace(key,id); } catch(...) { entities.pop_back(); throw; }
        return id;
    }
    const Entity& at(Id id) const {
        if(id==0||id>entities.size()) throw std::invalid_argument("unknown identity");
        return entities[id-1];
    }
    std::vector<Id> lookup_label(const std::string& label) const {
        std::vector<Id> out;
        for(size_t i=0;i<entities.size();++i) if(entities[i].label==label) out.push_back(static_cast<Id>(i+1));
        return out;
    }
    void classify(Id object,Id category) {
        check_types(object,category);
        memberships.emplace(object,category);
    }
    Membership member(Id object,Id category) const {
        check_types(object,category);
        return memberships.contains({object,category})?Membership::Known:Membership::Unknown;
    }
    size_t size() const { return entities.size(); }
    size_t facts() const { return memberships.size(); }
private:
    void check_types(Id object,Id category) const {
        if(at(object).kind!=Kind::Object||at(category).kind!=Kind::Concept) throw std::invalid_argument("membership types");
    }
};

#pragma once
#include "entities.hpp"
#include <optional>
#include <algorithm>
namespace ii::events {
struct Interval { int64_t start,end; bool operator==(const Interval&) const=default; };
struct Event { std::string action; std::vector<Id> participants; std::optional<Interval> time; bool operator==(const Event&) const=default; };
enum class Order { Unknown, Before, After, Overlap };
class Events {
    const Memory& memory;
    std::map<std::string,std::vector<std::string>> actions;
    std::map<std::string,Event> records;
public:
    explicit Events(const Memory& m):memory(m){}
    void define(const std::string& action,const std::vector<std::string>& roles){
        std::set<std::string> unique(roles.begin(),roles.end());
        if(action.empty()||unique.contains("")||unique.size()!=roles.size())throw std::invalid_argument("action schema");
        auto [it,inserted]=actions.emplace(action,roles);
        if(!inserted&&it->second!=roles)throw std::invalid_argument("schema conflict");
    }
    void record(const std::string& key,const Event& event){
        auto it=actions.find(event.action);
        if(key.empty()||it==actions.end()||event.participants.size()!=it->second.size())throw std::invalid_argument("event schema");
        for(auto id:event.participants)if(memory.at(id).kind!=Kind::Object)throw std::invalid_argument("participant type");
        if(event.time&&event.time->start>event.time->end)throw std::invalid_argument("time interval");
        auto [found,inserted]=records.emplace(key,event);
        if(!inserted&&found->second!=event)throw std::invalid_argument("event identity conflict");
    }
    std::optional<Event> query(const std::string& key) const {
        auto it=records.find(key);if(it==records.end())return std::nullopt;return it->second;
    }
    std::optional<Id> participant(const std::string& key,const std::string& role) const {
        auto it=records.find(key);if(it==records.end())return std::nullopt;
        const auto& roles=actions.at(it->second.action);auto r=std::find(roles.begin(),roles.end(),role);
        if(r==roles.end())return std::nullopt;
        return it->second.participants[static_cast<size_t>(r-roles.begin())];
    }
    Order order(const std::string& a,const std::string& b) const {
        auto x=records.find(a),y=records.find(b);
        if(x==records.end()||y==records.end()||!x->second.time||!y->second.time)return Order::Unknown;
        const auto& p=*x->second.time;const auto& q=*y->second.time;
        if(p.end<q.start)return Order::Before;
        if(q.end<p.start)return Order::After;
        return Order::Overlap;
    }
    size_t size() const {return records.size();}
};
}

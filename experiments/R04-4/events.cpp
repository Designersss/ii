#include "entities.hpp"
#include <optional>
#include <algorithm>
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
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    Memory m;auto a=m.declare(Kind::Object,"a","box"),b=m.declare(Kind::Object,"b","box"),c=m.declare(Kind::Object,"c","room");
    auto t=m.declare(Kind::Concept,"t","container");Events e(m);
    e.define("move",{"item","destination"});e.define("move",{"item","destination"});e.define("wait",{"actor"});
    const Event first{"move",{a,c},Interval{1,3}};
    e.record("e1",first);e.record("e1",first);e.record("e2",{"move",{b,c},Interval{4,5}});
    e.record("e3",{"wait",{a},Interval{3,4}});e.record("e4",{"wait",{a},std::nullopt});
    e.record("e5",first);e.record("e6",{"wait",{b},Interval{INT64_MIN,INT64_MIN}});
    e.record("e7",{"wait",{b},Interval{INT64_MAX,INT64_MAX}});
    require(e.size()==7&&e.query("e1")==first&&e.query("e5")==first,"identity and repeat");
    require(e.participant("e1","item")==a&&e.participant("e2","item")==b&&e.participant("e1","destination")==c,"roles");
    require(!e.participant("e1","actor")&&!e.query("absent")&&!e.participant("absent","item"),"missing");
    require(e.order("e1","e2")==Order::Before&&e.order("e2","e1")==Order::After,"direction");
    require(e.order("e1","e3")==Order::Overlap&&e.order("e1","e5")==Order::Overlap,"closed interval");
    require(e.order("e4","e1")==Order::Unknown&&e.order("e1","absent")==Order::Unknown,"unknown time");
    require(e.order("e6","e7")==Order::Before,"extreme times");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{e.define("",{});});reject([&]{e.define("bad",{"x","x"});});reject([&]{e.define("bad",{""});});
    reject([&]{e.define("move",{"destination","item"});});reject([&]{e.record("",first);});
    reject([&]{e.record("bad",{"missing",{},std::nullopt});});reject([&]{e.record("bad",{"move",{a},std::nullopt});});
    reject([&]{e.record("bad",{"wait",{t},std::nullopt});});reject([&]{e.record("bad",{"wait",{0},std::nullopt});});
    reject([&]{e.record("bad",{"wait",{a},Interval{5,4}});});reject([&]{e.record("e1",{"move",{b,c},Interval{1,3}});});
    require(rejected==11&&e.size()==7&&e.query("e1")==first&&!e.query("bad"),"invalid state unchanged");
    Events g(m);g.define("wait",{"actor"});std::mt19937 rng(70404);
    struct Sample{bool known;int lo,hi;Id actor;};std::vector<Sample> samples;std::vector<std::string> keys;
    for(int i=0;i<100;++i){int lo=static_cast<int>(rng()%61)-30,hi=lo+static_cast<int>(rng()%11);bool known=rng()%5!=0;Id actor=i%2?a:b;
        samples.push_back({known,lo,hi,actor});keys.push_back("g"+std::to_string(i));
        g.record(keys.back(),{"wait",{actor},known?std::optional<Interval>{{lo,hi}}:std::nullopt});
    }
    size_t counts[4]{};for(size_t i=0;i<samples.size();++i){const auto& p=samples[i];
        auto rec=g.query(keys[i]);require(rec&&rec->time.has_value()==p.known&&g.participant(keys[i],"actor")==p.actor,"record oracle");
        if(p.known)require(rec->time==Interval{p.lo,p.hi},"interval oracle");
        for(size_t j=0;j<samples.size();++j){const auto& q=samples[j];Order expected=Order::Unknown;
            if(p.known&&q.known){bool shared=false;for(int tick=-30;tick<=40;++tick)if(p.lo<=tick&&tick<=p.hi&&q.lo<=tick&&tick<=q.hi){shared=true;break;}
                expected=shared?Order::Overlap:p.lo<q.lo?Order::Before:Order::After;}
            require(g.order(keys[i],keys[j])==expected,"time oracle");++counts[static_cast<size_t>(expected)];
        }
    }
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<"\nevents="<<g.size()<<" record_checks=100 order_checks=10000 unknown="<<counts[0]<<" before="<<counts[1]<<" after="<<counts[2]<<" overlap="<<counts[3]<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

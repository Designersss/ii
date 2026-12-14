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
void req(bool condition,const char* message){if(!condition)throw std::runtime_error(message);}
int main(){try{
    Memory m;
    auto cat=m.declare(Kind::Concept,"concept:cat","cat");
    auto a=m.declare(Kind::Object,"animal:1","Milo");
    auto b=m.declare(Kind::Object,"animal:2","Milo");
    auto robot=m.declare(Kind::Concept,"concept:robot","robot");
    req(a!=b&&m.lookup_label("Milo")==std::vector<Id>{a,b},"homonyms");
    req(m.declare(Kind::Object,"animal:1","Milo")==a&&m.size()==4,"stable identity");
    m.classify(a,cat);m.classify(a,cat);
    req(m.facts()==1&&m.member(a,cat)==Membership::Known,"idempotent membership");
    req(m.member(b,cat)==Membership::Unknown&&m.member(a,robot)==Membership::Unknown,"unknown is not false");
    req(m.lookup_label("absent").empty(),"absent label");
    size_t rejected=0;
    auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid operation accepted");};
    reject([&]{m.declare(Kind::Concept,"animal:1","Milo");});
    reject([&]{m.declare(Kind::Object,"animal:1","other");});
    reject([&]{m.declare(Kind::Object,"","empty");});
    reject([&]{m.declare(Kind::Object,"empty","");});
    reject([&]{m.classify(cat,a);});
    reject([&]{m.classify(a,b);});
    reject([&]{m.classify(0,cat);});
    reject([&]{m.classify(999,cat);});
    reject([&]{(void)m.member(a,999);});
    req(rejected==9&&m.size()==4&&m.facts()==1&&m.member(a,cat)==Membership::Known,"rejected state unchanged");
    Memory generated;std::vector<Id> objects,categories;
    for(int i=0;i<100;++i)objects.push_back(generated.declare(Kind::Object,"o"+std::to_string(i),"object"+std::to_string(i%5)));
    for(int i=0;i<10;++i)categories.push_back(generated.declare(Kind::Concept,"c"+std::to_string(i),"category"+std::to_string(i)));
    std::mt19937 rng(70401);bool truth[100][10]{};size_t known=0;
    for(int i=0;i<100;++i)for(int j=0;j<10;++j)if(rng()%3==0){truth[i][j]=true;++known;generated.classify(objects[i],categories[j]);}
    for(int i=0;i<100;++i)for(int j=0;j<10;++j)req((generated.member(objects[i],categories[j])==Membership::Known)==truth[i][j],"membership oracle");
    for(int j=0;j<5;++j){auto hits=generated.lookup_label("object"+std::to_string(j));req(hits.size()==20,"label count");for(int i=0;i<20;++i)req(hits[i]==objects[j+5*i],"label identity");}
    req(generated.facts()==known&&generated.size()==110,"generated totals");
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<"\nobjects=100 concepts=10 known_memberships="<<known<<" membership_checks=1000 label_identity_checks=100\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

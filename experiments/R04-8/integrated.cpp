#include "../R04-2/properties.hpp"
#include "../R04-3/relations.hpp"
#include "../R04-4/events.hpp"
#include "../R04-5/causal.hpp"
#include "../R04-6/logic.hpp"
#include "../R04-7/revision.hpp"
namespace p=ii::properties;namespace r=ii::relations;namespace e=ii::events;namespace c=ii::causal;namespace l=ii::logic;namespace v=ii::revision;
void req(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
// Map explicitly named semantic observations into signed, grounded atoms. No inference from mere sequence.
struct World {
    Memory memory;
    p::Properties props{memory};r::Relations relations{memory};e::Events events{memory};
    Id plant=memory.declare(Kind::Object,"plant:1","plant"), other=memory.declare(Kind::Object,"plant:2","plant"),
       bed=memory.declare(Kind::Object,"bed:1","bed"), gardener=memory.declare(Kind::Object,"person:1","gardener"),
       species=memory.declare(Kind::Concept,"concept:plant","plant");
    c::Model cause{2};c::Id growth=cause.add(0,1,8); // water AND light
    World(){memory.classify(plant,species);props.define("light",p::Type::Boolean);props.define("water",p::Type::Boolean);
        relations.define("inside",Kind::Object,Kind::Object);events.define("water",{"actor","plant"});events.define("inspect",{"plant"});}
    // atom 0 membership, 1 location, 2 light, 3 water, 4 earlier watering, 5 causal support,
    // 6 growth prediction, 7 review. Grounding is explicit and scoped to the selected plant.
    v::Logic ground(Id id) const {
        v::Logic m({0,0,0,0,0,0,1,2});
        if(memory.member(id,species)==Membership::Known)m.fact(0);
        auto loc=static_cast<unsigned>(relations.query(id,"inside",bed));if(loc&1)m.fact(2);if(loc&2)m.fact(3);
        for(auto [key,atom]:{std::pair{"light",2u},std::pair{"water",3u}}){auto values=props.query(id,key).values;
            if(values.contains(p::Value(true)))m.fact(2*atom);
            if(values.contains(p::Value(false)))m.fact(2*atom+1);}
        if(events.participant("w","plant")==id&&events.participant("i","plant")==id&&events.order("w","i")==e::Order::Before)m.fact(8);
        // Explicit model supports a water effect only when light is fixed true.
        if(cause.count(growth,c::Fix{1,true},c::Fix{0,true})==c::Count{2,2}&&cause.count(growth,c::Fix{1,true},c::Fix{0,false})==c::Count{0,2})m.fact(10);
        m.rule({{0,2,4,6,8,10},{3,5,7},12}); // prediction, not observed growth
        m.rule({{12},{13},14});m.rule({{5},{},13});m.rule({{7},{},13});
        return m;
    }
};
int main(){try{
    size_t checks=0,proofs=0;
    // Exhaustive cross-product: signed light, water, location, event timing, membership.
    for(unsigned light=0;light<4;++light)for(unsigned water=0;water<4;++water)for(unsigned loc=0;loc<4;++loc)
    for(unsigned timing=0;timing<3;++timing)for(bool member:{false,true}){
        World w;Id id=member?w.plant:w.other;
        auto put=[&](const char* key,unsigned mask){if(mask&1)w.props.observe(id,key,true);if(mask&2)w.props.observe(id,key,false);};
        put("light",light);put("water",water);if(loc&1)w.relations.observe(id,"inside",w.bed,true);if(loc&2)w.relations.observe(id,"inside",w.bed,false);
        w.events.record("w",{"water",{w.gardener,id},timing==2?std::nullopt:std::optional<e::Interval>{{0,1}}});
        w.events.record("i",{"inspect",{id},e::Interval{timing==0?2:1,3}});
        auto m=w.ground(id);auto s=m.derive();bool predicted=member&&light==1&&water==1&&loc==1&&timing==0;
        bool negative=(light&2)||(water&2);unsigned expected=unsigned(predicted)|(unsigned(negative)<<1);
        req(s.state(6)==expected,"prediction oracle");++checks;
        req(s.state(7)==unsigned(predicted),"review oracle");++checks;
        req(s.state(4)==unsigned(timing==0),"event oracle");++checks;
        for(v::Lit x=0;x<16;++x)if(s.proofs[x]){req(m.verify(s,x),"proof oracle");++proofs;}
        // Positive Horn fragment consumes actual grounded observations, independently checks conjunction.
        l::Logic strict(3);if(s.state(0)==1)strict.fact(0);if(s.state(4)==1)strict.fact(1);strict.rule({{0,1},2});
        auto sr=strict.derive(2);req(sr.complete&&bool(sr.proofs[2])==(member&&timing==0),"positive fragment");++checks;
    }
    World w;w.props.observe(w.plant,"water",true);w.props.observe(w.plant,"light",true);w.relations.observe(w.plant,"inside",w.bed,true);
    w.events.record("w",{"water",{w.gardener,w.plant},e::Interval{0,1}});w.events.record("i",{"inspect",{w.plant},e::Interval{2,3}});
    auto initial=w.ground(w.plant);auto old=initial.derive();req(old.state(6)==1&&initial.verify(old,12),"initial prediction");
    w.props.observe(w.plant,"light",false);auto revised=w.ground(w.plant);auto now=revised.derive();
    req(now.state(2)==3&&now.state(6)==2&&now.state(7)==0&&!revised.verify(old,12),"conflict retracts stale prediction");
    req(w.ground(w.other).derive().state(6)==0,"same label isolated");
    std::cout<<"worlds=384 oracle_checks="<<checks<<" proof_checks="<<proofs<<" revision_controls=PASS\nPASS\n";
}catch(const std::exception& ex){std::cerr<<"FAIL "<<ex.what()<<'\n';return 1;}}

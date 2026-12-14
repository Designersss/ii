#include <limits>
#define main historical_experiment_main
#include "core.cpp"
#undef main
#include "properties.hpp"
#include "relations.hpp"
#include "logic.hpp"
namespace composition {
#include "compose_impl.hpp"
}
namespace p=ii::properties;
namespace r=ii::relations;
namespace l=ii::logic;
namespace q=composition;
enum class Outcome { Verified, Unknown, Conflict, Refuted, Budget, Unverified };
struct Answer { Outcome status; optional<I> value{}; size_t visits=0; };
struct Context {
    Memory mem; p::Properties props{mem}; r::Relations rel{mem};
    Id item=mem.declare(Kind::Object,"item","sample"), model=mem.declare(Kind::Object,"model","model");
    Context(){props.define("input",p::Type::Integer);rel.define("applicable",Kind::Object,Kind::Object);}
};
Answer solve_mixed(const Core& core,const Context& ctx,size_t budget){
    auto relation=ctx.rel.query(ctx.item,"applicable",ctx.model);
    auto input=ctx.props.query(ctx.item,"input");
    if(relation==r::Truth::Conflict||input.state==p::State::Conflict)return {Outcome::Conflict};
    if(relation==r::Truth::False)return {Outcome::Refuted};
    l::Logic logic(3);
    if(relation==r::Truth::True)logic.fact(0);
    if(input.state==p::State::Known)logic.fact(1);
    logic.rule({{0,1},2});auto proof=logic.derive(2);
    if(!proof.proofs[2])return {Outcome::Unknown};
    req(logic.verify(proof,2),"semantic proof");
    I x=std::get<I>(*input.values.begin());if(x<0||x>=128)return {Outcome::Unverified};
    auto candidate=core.recall("f",x);I reference=core.get("reference",static_cast<uint32_t>(x));
    if(!candidate||*candidate!=reference)return {Outcome::Unverified};
    q::Plan plan;auto a=plan.add({q::Op::Input,0,0,0,candidate});auto goal=plan.add({q::Op::Add,a,a,0,{}});
    auto answer=plan.solve(goal,budget);
    if(answer.value.status==q::Status::Budget)return {Outcome::Budget,{},answer.visits};
    if(answer.value.status!=q::Status::Known||answer.value.n!=2*reference)return {Outcome::Unverified,{},answer.visits};
    return {Outcome::Verified,answer.value.n,answer.visits};
}
int main(){try{
    Core training;vector<I> reference;for(I x=0;x<128;++x)reference.push_back(x*x+3);
    training.store("reference",reference);auto learned=training.learn("f",samples(f,-30,K),samples(f,-8,8));
    req(learned.status=="hypothesis","learned skill");
    training.save("mixed.snapshot");auto core=Core::load("mixed.snapshot",true);
    size_t checks=0,counts[6]{},visits=0;
    for(I x=0;x<128;++x)for(unsigned mask=0;mask<4;++mask)for(unsigned mode=0;mode<3;++mode)for(size_t budget=0;budget<3;++budget){
        Context ctx;if(mask&1)ctx.rel.observe(ctx.item,"applicable",ctx.model,true);if(mask&2)ctx.rel.observe(ctx.item,"applicable",ctx.model,false);
        if(mode)ctx.props.observe(ctx.item,"input",p::Value{x});if(mode==2)ctx.props.observe(ctx.item,"input",p::Value{x+1});
        auto out=solve_mixed(core,ctx,budget);Outcome expected=mask==3||mode==2?Outcome::Conflict:mask==2?Outcome::Refuted:mask==0||mode==0?Outcome::Unknown:budget<2?Outcome::Budget:Outcome::Verified;
        req(out.status==expected&&out.value.has_value()==(expected==Outcome::Verified),"mixed status");
        if(out.value)req(*out.value==2*(x*x+3),"heldout value");
        req(out.visits<=budget,"plan budget");++checks;++counts[static_cast<unsigned>(out.status)];visits+=out.visits;
    }
    Context ctx;ctx.rel.observe(ctx.item,"applicable",ctx.model,true);ctx.props.observe(ctx.item,"input",p::Value{I(17)});
    req(solve_mixed(core,ctx,2).status==Outcome::Verified,"initial");
    auto revised=training.learn("f",samples(h,-30,K),samples(h,-8,8));req(revised.status=="hypothesis","revision");
    req(solve_mixed(training,ctx,2).status==Outcome::Unverified,"stale reference rejects revision");
    req(solve_mixed(core,ctx,2).value==2*f(17),"old snapshot unchanged");
    req(training.recall_version(learned.id,17)==f(17),"historical version");
    Context outside;outside.rel.observe(outside.item,"applicable",outside.model,true);outside.props.observe(outside.item,"input",p::Value{I(128)});
    req(solve_mixed(core,outside,2).status==Outcome::Unverified,"outside reference");
    bool readonly=false;try{core.store("reference",{1});}catch(const runtime_error& ex){readonly=string(ex.what())=="read-only";}req(readonly,"readonly flag");
    cout<<"mixed_checks="<<checks<<" verified="<<counts[0]<<" unknown="<<counts[1]<<" conflict="<<counts[2]<<" refuted="<<counts[3]<<" budget="<<counts[4]<<" unverified="<<counts[5]<<" plan_visits="<<visits<<'\n';
    cout<<"learned_skill_bytes="<<core.skill_bytes("f")<<" reference_payload_bytes="<<core.array_bytes("reference")<<" revision_controls=PASS snapshot_controls=PASS domain_control=PASS\nPASS\n";
    filesystem::remove("mixed.snapshot");
}catch(const exception& ex){cerr<<"FAIL "<<ex.what()<<'\n';return 1;}}

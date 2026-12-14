#include "logic.hpp"
using namespace ii::logic;
void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    Logic l(8);l.fact(0);l.fact(1);l.rule({{0,1},2});l.rule({{2},3});l.rule({{3},2});l.rule({{4},5});l.rule({{5},4});l.rule({{0,0},6});
    auto r=l.derive(100);require(r.complete&&r.proofs[2]&&r.proofs[3]&&r.proofs[6]&&!r.proofs[4]&&!r.proofs[5]&&!r.proofs[7],"closure and cycles");
    for(Atom a:{0u,1u,2u,3u,6u})require(l.verify(r,a),"proof");
    auto short_run=l.derive(1);require(!short_run.complete&&short_run.steps==1&&!short_run.proofs[3]&&l.verify(short_run,0),"budget");
    auto forged=r;forged.proofs[3]->rule=0;require(!l.verify(forged,3),"wrong rule");
    forged=r;forged.proofs[2]->rule=2;require(!l.verify(forged,3),"cyclic proof");
    forged=r;forged.proofs[0]=std::nullopt;require(!l.verify(forged,3),"missing premise");
    forged=r;forged.proofs[7]=Proof{std::nullopt,7};require(!l.verify(forged,7),"fake fact");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{l.fact(8);});reject([&]{l.rule({{0},8});});reject([&]{l.rule({{8},0});});reject([&]{l.rule({{},0});});reject([&]{l.verify(r,8);});
    auto after=l.derive(100);require(after.steps==r.steps&&after.complete&&!after.proofs[7],"rejection unchanged");
    std::mt19937 rng(70406);size_t proved=0,unknown=0,proof_checks=0,budget_checks=0;
    for(int trial=0;trial<200;++trial){Logic m(8);unsigned base=rng()%256;std::vector<Rule> rs;
        for(Atom a=0;a<8;++a)if(base&(1u<<a))m.fact(a);
        for(int i=0;i<12;++i){Rule rule{{static_cast<Atom>(rng()%8)},static_cast<Atom>(rng()%8)};if(rng()%2)rule.premises.push_back(static_cast<Atom>(rng()%8));rs.push_back(rule);m.rule(rule);}
        unsigned intersection=255;size_t models=0;
        for(unsigned world=0;world<256;++world){if((world&base)!=base)continue;bool valid=true;
            for(const auto& rule:rs){bool body=true;for(auto a:rule.premises)body=body&&bool(world&(1u<<a));if(body&&!(world&(1u<<rule.head))){valid=false;break;}}
            if(valid){intersection&=world;++models;}}
        require(models>0,"models");auto full=m.derive(100);require(full.complete,"full budget");auto limited=m.derive(rng()%6);
        for(Atom a=0;a<8;++a){bool expected=intersection&(1u<<a);require(bool(full.proofs[a])==expected,"entailment oracle");
            if(expected){++proved;require(m.verify(full,a),"generated proof");++proof_checks;}else ++unknown;
            require(!limited.proofs[a]||(expected&&m.verify(limited,a)),"partial soundness");if(limited.complete)require(bool(limited.proofs[a])==expected,"complete partial");++budget_checks;}
    }
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<" forged_proofs_rejected=4\nmodels=200 entailment_checks=1600 proved="<<proved<<" unknown="<<unknown<<" proof_checks="<<proof_checks<<" budget_checks="<<budget_checks<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

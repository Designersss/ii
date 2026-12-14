#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
using Atom=unsigned;
struct Rule { std::vector<Atom> premises; Atom head; };
struct Proof { std::optional<size_t> rule; size_t rank; };
struct Result { std::vector<std::optional<Proof>> proofs; bool complete; size_t steps; };
class Logic {
    size_t n;
    std::vector<Rule> rules;
    std::vector<bool> facts;
    void check(Atom a) const { if(a>=n) throw std::invalid_argument("atom"); }
public:
    explicit Logic(size_t count):n(count),facts(count){}
    void fact(Atom a){check(a);facts[a]=true;}
    void rule(Rule r){check(r.head);if(r.premises.empty())throw std::invalid_argument("empty body");for(auto a:r.premises)check(a);rules.push_back(std::move(r));}
    Result derive(size_t budget) const {
        Result out{std::vector<std::optional<Proof>>(n),false,0};
        std::vector<Atom> queue;std::vector<std::vector<size_t>> watchers(n);std::vector<size_t> left;
        auto add=[&](Atom a,std::optional<size_t> rule){if(!out.proofs[a]){out.proofs[a]=Proof{rule,queue.size()};queue.push_back(a);}};
        for(size_t a=0;a<n;++a)if(facts[a])add(static_cast<Atom>(a),std::nullopt);
        for(size_t i=0;i<rules.size();++i){left.push_back(rules[i].premises.size());for(auto a:rules[i].premises)watchers[a].push_back(i);}
        for(size_t i=0;i<queue.size();++i)for(auto r:watchers[queue[i]]){
            if(out.steps==budget)return out;
            ++out.steps;if(--left[r]==0)add(rules[r].head,r);
        }
        out.complete=true;return out;
    }
    bool verify(const Result& r,Atom target) const {
        check(target);if(r.proofs.size()!=n||!r.proofs[target])return false;
        std::vector<bool> seen(n,false);std::vector<Atom> todo{target};
        while(!todo.empty()){auto a=todo.back();todo.pop_back();if(seen[a])continue;seen[a]=true;
            if(!r.proofs[a])return false;
            auto p=*r.proofs[a];if(!p.rule){if(!facts[a])return false;continue;}
            if(*p.rule>=rules.size())return false;
            const auto& rule=rules[*p.rule];if(rule.head!=a)return false;
            for(auto b:rule.premises){if(!r.proofs[b]||r.proofs[b]->rank>=p.rank)return false;todo.push_back(b);}
        }return true;
    }
};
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

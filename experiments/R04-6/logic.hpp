#pragma once
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
namespace ii::logic {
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
}

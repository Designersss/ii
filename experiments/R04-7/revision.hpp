#pragma once
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
namespace ii::revision {
using Lit=unsigned;
struct Rule { std::vector<Lit> need, absent; Lit head; };
struct Proof { std::optional<size_t> rule; size_t rank; };
struct Snapshot {
    std::vector<std::optional<Proof>> proofs;
    unsigned state(unsigned atom) const {
        if(atom>=proofs.size()/2)throw std::invalid_argument("atom");
        return unsigned(bool(proofs[2*size_t(atom)])) | (unsigned(bool(proofs[2*size_t(atom)+1]))<<1);
    }
};
class Logic {
    std::vector<unsigned> levels;
    std::vector<bool> facts;
    std::vector<Rule> rules;
    unsigned level(Lit x) const { if(x>=facts.size())throw std::invalid_argument("literal");return levels[x/2]; }
public:
    explicit Logic(std::vector<unsigned> l):levels(std::move(l)),facts(2*levels.size()){
        if(levels.empty()||*std::max_element(levels.begin(),levels.end())>levels.size())throw std::invalid_argument("levels");
    }
    void fact(Lit x,bool present=true){(void)level(x);facts[x]=present;}
    void rule(Rule r){unsigned h=level(r.head);if(r.need.empty())throw std::invalid_argument("empty body");
        for(auto x:r.need)if(level(x)>h)throw std::invalid_argument("forward dependency");
        for(auto x:r.absent)if(level(x)>=h)throw std::invalid_argument("unstratified exception");
        rules.push_back(std::move(r));
    }
    Snapshot derive() const {
        Snapshot s{std::vector<std::optional<Proof>>(facts.size())};size_t rank=0;
        auto add=[&](Lit x,std::optional<size_t> r){if(s.proofs[x])return false;s.proofs[x]=Proof{r,rank++};return true;};
        for(unsigned h=0;h<=*std::max_element(levels.begin(),levels.end());++h){
            for(Lit x=0;x<facts.size();++x)if(level(x)==h&&facts[x])add(x,std::nullopt);
            bool changed=true;while(changed){changed=false;
                for(size_t i=0;i<rules.size();++i){const auto& r=rules[i];if(level(r.head)!=h||s.proofs[r.head])continue;
                    if(std::all_of(r.need.begin(),r.need.end(),[&](Lit x){return bool(s.proofs[x]);})&&
                       std::none_of(r.absent.begin(),r.absent.end(),[&](Lit x){return bool(s.proofs[x]);}))changed|=add(r.head,i);
                }
            }
        }return s;
    }
    bool verify(const Snapshot& s,Lit target) const {
        (void)level(target);if(s.proofs.size()!=facts.size()||!s.proofs[target])return false;
        // Recompute closure to certify absence; a supplied snapshot may be incomplete or stale.
        const auto current=derive();std::vector<Lit> todo{target};std::vector<bool> seen(facts.size());
        while(!todo.empty()){auto x=todo.back();todo.pop_back();if(seen[x])continue;seen[x]=true;
            if(!s.proofs[x]||!current.proofs[x])return false;
            auto p=*s.proofs[x];if(!p.rule){if(!facts[x])return false;continue;}
            if(*p.rule>=rules.size())return false;
            const auto& r=rules[*p.rule];if(r.head!=x)return false;
            for(auto b:r.absent)if(current.proofs[b])return false;
            for(auto b:r.need){if(!s.proofs[b]||s.proofs[b]->rank>=p.rank)return false;todo.push_back(b);}
        }return true;
    }
};
}

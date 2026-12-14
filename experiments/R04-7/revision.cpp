#include "revision.hpp"
using namespace ii::revision;
void req(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
// Independent semantic oracle: enumerate candidate models per stratum and intersect them.
unsigned oracle(const std::vector<unsigned>& levels,unsigned facts,const std::vector<Rule>& rules){
    unsigned lower=0;
    for(unsigned h=0;h<=2;++h){unsigned mask=0;for(unsigned i=0;i<levels.size();++i)if(levels[i]==h)mask|=3u<<(2*i);
        unsigned intersection=mask;bool found=false;
        for(unsigned w=mask;;w=(w-1)&mask){unsigned world=lower|w;bool valid=(world&(facts&mask))==(facts&mask);
            for(const auto& r:rules)if(levels[r.head/2]==h&&valid){bool enabled=true;
                for(auto x:r.absent)if(lower&(1u<<x))enabled=false;
                for(auto x:r.need)if(!(world&(1u<<x)))enabled=false;
                if(enabled&&!(world&(1u<<r.head)))valid=false;
            }
            if(valid){intersection&=w;found=true;}if(w==0)break;
        }
        req(found,"no model");lower|=intersection;
    }return lower;
}
int main(){try{
    // bird, penguin, flies, travels_by_flight, unrelated, independent_support
    Logic l({0,0,1,2,2,0});l.fact(0);l.rule({{0},{1,2},4});l.rule({{2},{},5});l.rule({{4},{},6});l.rule({{10},{},6});
    auto initial=l.derive();req(initial.state(2)==1&&initial.state(3)==1&&l.verify(initial,6),"default");
    l.fact(2);auto exception=l.derive();req(exception.state(2)==2&&exception.state(3)==0&&!l.verify(initial,6),"exception retracts dependency");
    l.fact(10);auto alternative=l.derive();req(alternative.state(3)==1&&l.verify(alternative,6),"alternative support");
    l.fact(4);auto conflict=l.derive();req(conflict.state(2)==3&&conflict.state(4)==0,"contradiction without explosion");
    l.fact(4,false);l.fact(2,false);l.fact(10,false);req(l.derive().state(2)==1&&l.derive().state(3)==1,"restore");
    l.fact(1);req(l.derive().state(0)==3&&l.derive().state(2)==0,"conflicting default premise blocks");l.fact(1,false);
    auto fake=initial;fake.proofs[6]->rule=0;req(!l.verify(fake,6),"forged proof");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{l.fact(12);});reject([&]{l.rule({{}, {},4});});reject([&]{l.rule({{6},{},0});});reject([&]{l.rule({{0},{4},4});});reject([&]{l.rule({{0},{6},4});});reject([&]{l.rule({{0},{},12});});
    req(l.derive().state(2)==1&&l.derive().state(3)==1,"rejection unchanged");
    std::mt19937 rng(70407);size_t counts[4]{},checks=0,proofs=0;
    const std::vector<unsigned> levels{0,0,1,1,2,2};
    for(int trial=0;trial<200;++trial){Logic m(levels);unsigned facts=rng()%4096;std::vector<Rule> rs;
        for(Lit x=0;x<12;++x)m.fact(x,bool(facts&(1u<<x)));
        for(int i=0;i<18;++i){Lit head=rng()%12;unsigned h=levels[head/2];Rule r{{},{},head};r.need.reserve(2);r.need.push_back(rng()%(4*(h+1)));
            if(rng()%2)r.need.push_back(rng()%(4*(h+1)));
            if(h&&rng()%2)r.absent.push_back(rng()%(4*h));
            Rule copy{{},{},r.head};for(auto x:r.need)copy.need.push_back(x);for(auto x:r.absent)copy.absent.push_back(x);
            rs.push_back(std::move(r));m.rule(std::move(copy));
        }
        for(int rev=0;rev<3;++rev){auto s=m.derive();unsigned expected=oracle(levels,facts,rs);
            for(unsigned a=0;a<6;++a){unsigned state=(expected>>(2*a))&3u;req(s.state(a)==state,"state oracle");++counts[state];++checks;}
            for(Lit x=0;x<12;++x)if(expected&(1u<<x)){req(m.verify(s,x),"proof oracle");++proofs;}
            if(rev<2){Lit x=rng()%12;facts^=1u<<x;m.fact(x,bool(facts&(1u<<x)));}
        }
    }
    std::cout<<"semantic_controls=PASS rejected_operations="<<rejected<<" forged_proofs_rejected=1\nmodels=200 snapshots=600 state_checks="<<checks<<" proof_checks="<<proofs<<" unknown="<<counts[0]<<" positive="<<counts[1]<<" negative="<<counts[2]<<" conflict="<<counts[3]<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

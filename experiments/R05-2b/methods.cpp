#include "../R04-6/logic.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <optional>
#include <random>
#include <vector>
using namespace std;
using Clock=chrono::steady_clock;
enum Method { Recall, Compute, Infer };
enum class Status { Verified, Unavailable, Budget, Unverified };
struct Task { vector<unsigned> edges; optional<unsigned> cache; unsigned allowed; };
struct Result { Status status=Status::Unavailable; optional<unsigned> state; size_t calls=0,rejected=0; };
using Order=array<Method,3>;
constexpr array<Order,3> orders{{{Recall,Compute,Infer},{Compute,Recall,Infer},{Infer,Compute,Recall}}};
void req(bool ok,const char* msg){if(!ok)throw runtime_error(msg);}
unsigned numeric(const Task& t){unsigned p=1,n=0;for(auto e:t.edges){p&=e&1u;n|=e&2u;}return p|n;}
unsigned oracle(const Task& t){uint64_t pos=0,neg=0;for(size_t i=0;i<t.edges.size();++i){if(t.edges[i]&1)pos|=1ull<<i;if(t.edges[i]&2)neg|=1ull<<i;}return unsigned(pos==((1ull<<t.edges.size())-1))|(neg?2u:0u);}
unsigned infer(const Task& t){using namespace ii::logic;unsigned n=static_cast<unsigned>(t.edges.size()),blocked=3*n+1;Logic l(blocked+1);l.fact(0);
    for(unsigned i=0;i<n;++i){unsigned open=n+1+i,closed=2*n+1+i;if(t.edges[i]&1)l.fact(open);if(t.edges[i]&2)l.fact(closed);l.rule({{i,open},i+1});l.rule({{closed},blocked});}
    auto s=l.derive(3*n);req(s.complete,"incomplete closure");return unsigned(bool(s.proofs[n]))|(s.proofs[blocked]?2u:0u);
}
Result run(const Task& t,Order order,size_t budget){Result r;if(!(t.allowed&8)){r.status=Status::Unverified;return r;}
    auto spend=[&](){if(r.calls==budget){r.status=Status::Budget;return false;}++r.calls;return true;};
    for(auto m:order){if(!(t.allowed&(1u<<m)))continue;if(!spend())return r;optional<unsigned> candidate;
        if(m==Recall)candidate=t.cache;else if(m==Compute)candidate=numeric(t);else candidate=infer(t);
        if(!candidate)continue;
        if(!spend())return r;
        if(*candidate==oracle(t)){r.status=Status::Verified;r.state=candidate;return r;}++r.rejected;
    }return r;
}
Order choose(const Task& t){if(t.allowed&2)return orders[1];if((t.allowed&1)&&t.cache)return orders[0];return orders[2];}
int main(){try{
    size_t checks=0,counts[4]{},states[4]{},rejects=0;
    for(unsigned pattern=0;pattern<256;++pattern){Task t{{},nullopt,0};for(unsigned i=0;i<4;++i)t.edges.push_back((pattern>>(2*i))&3u);
        auto expected=oracle(t);req(numeric(t)==expected&&infer(t)==expected,"method agreement");++states[expected];
        for(unsigned cached=0;cached<5;++cached)for(unsigned mask=0;mask<16;++mask)for(size_t budget=0;budget<=6;++budget){t.cache=cached==4?nullopt:optional<unsigned>(cached);t.allowed=mask;auto r=run(t,choose(t),budget);auto full=run(t,choose(t),6);
            req(r.calls<=budget,"budget");req(r.state.has_value()==(r.status==Status::Verified),"state exposure");if(r.state)req(*r.state==expected,"answer");
            if(!(mask&8))req(r.status==Status::Unverified&&r.calls==0,"verification permission");
            if(budget>=full.calls)req(r.status==full.status&&r.state==full.state&&r.calls==full.calls,"budget consistency");
            else req(r.status==Status::Budget,"budget exhausted");
            if(mask&8){bool possible=(mask&6)||((mask&1)&&t.cache==expected);req((full.status==Status::Verified)==possible,"coverage");}
            ++checks;++counts[static_cast<unsigned>(r.status)];rejects+=r.rejected;
        }
    }
    cout<<"exhaustive="<<checks<<" verified="<<counts[0]<<" unavailable="<<counts[1]<<" budget="<<counts[2]<<" unverified="<<counts[3]<<" rejected="<<rejects<<"\npatterns=256 unknown="<<states[0]<<" positive="<<states[1]<<" negative="<<states[2]<<" conflict="<<states[3]<<'\n';
    mt19937 rng(70522);vector<Task> tasks;for(int k=0;k<12000;++k){Task t{{},nullopt,15};unsigned n=1+rng()%24;for(unsigned i=0;i<n;++i)t.edges.push_back(rng()%4);if(rng()%5!=0){unsigned e=oracle(t);t.cache=rng()%4?e:(e+1)%4;}tasks.push_back(move(t));}
    for(unsigned m=0;m<4;++m){array<double,5> durations{};size_t calls=0,bad=0;uint64_t checksum=0;for(unsigned rep=0;rep<5;++rep){auto start=Clock::now();size_t c=0,b=0;uint64_t sum=0;for(const auto& t:tasks){auto r=run(t,m==3?choose(t):orders[m],6);req(r.status==Status::Verified&&r.state==oracle(t),"heldout");c+=r.calls;b+=r.rejected;sum+=*r.state;}
            durations[rep]=chrono::duration<double,milli>(Clock::now()-start).count();if(rep==0){calls=c;bad=b;checksum=sum;}else req(c==calls&&b==bad&&sum==checksum,"repeat");}
        auto sorted=durations;sort(sorted.begin(),sorted.end());cout<<"method="<<m<<" tasks=12000 calls="<<calls<<" rejected="<<bad<<" checksum="<<checksum<<" batch_ms=";for(auto x:durations)cout<<x<<',';cout<<" median_ms="<<sorted[2]<<'\n';}
    cout<<"PASS\n";
}catch(const exception& e){cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

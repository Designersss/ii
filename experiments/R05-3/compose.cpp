#include <array>
#include <cstdint>
#include <iostream>
#include <limits>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
using N=int64_t;
enum class Op { Input, Add, Equal, Select };
enum class Status { Known, Unknown, Budget, Overflow };
struct Value { Status status; N n=0; bool operator==(const Value&) const=default; };
struct Node { Op op; size_t a=0,b=0,c=0; std::optional<N> input; };
struct Result { Value value; size_t visits=0,hits=0; };
class Plan {
    std::vector<Node> nodes;
public:
    size_t add(Node node){
        size_t i=nodes.size();if(i>=128)throw std::invalid_argument("capacity");
        if(node.op!=Op::Input&&(node.a>=i||node.b>=i||(node.op==Op::Select&&node.c>=i)))throw std::invalid_argument("dependency");
        nodes.push_back(node);return i;
    }
    Result solve(size_t goal,size_t budget,bool reuse=true) const {
        if(goal>=nodes.size())throw std::invalid_argument("goal");
        Result r{{Status::Unknown}};std::vector<std::optional<Value>> memo(nodes.size());
        auto eval=[&](auto&& self,size_t i)->Value{
            if(reuse&&memo[i]){++r.hits;return *memo[i];}
            if(r.visits==budget)return {Status::Budget};
            ++r.visits;const auto& x=nodes[i];Value v{Status::Unknown};
            if(x.op==Op::Input){if(x.input)v={Status::Known,*x.input};}
            else {
                auto a=self(self,x.a);
                if(a.status!=Status::Known)v=a;
                else if(x.op==Op::Select)v=self(self,a.n!=0?x.b:x.c);
                else {
                    auto b=self(self,x.b);
                    if(b.status!=Status::Known)v=b;
                    else if(x.op==Op::Equal)v={Status::Known,N(a.n==b.n)};
                    else {N sum=0;v=__builtin_add_overflow(a.n,b.n,&sum)?Value{Status::Overflow}:Value{Status::Known,sum};}
                }
            }
            if(reuse&&v.status!=Status::Budget)memo[i]=v;
            return v;
        };
        r.value=eval(eval,goal);return r;
    }
};
void req(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
// Independent eager topological evaluator; select ignores the unused branch.
Value oracle(const std::vector<Node>& nodes){
    std::vector<Value> v;
    for(auto x:nodes){
        Value r{Status::Unknown};
        if(x.op==Op::Input){if(x.input)r={Status::Known,*x.input};}
        else if(v[x.a].status!=Status::Known)r=v[x.a];
        else if(x.op==Op::Select)r=v[v[x.a].n?x.b:x.c];
        else if(v[x.b].status!=Status::Known)r=v[x.b];
        else if(x.op==Op::Equal)r={Status::Known,N(v[x.a].n==v[x.b].n)};
        else {__int128 s=__int128(v[x.a].n)+v[x.b].n;
            r=s<std::numeric_limits<N>::min()||s>std::numeric_limits<N>::max()?Value{Status::Overflow}:Value{Status::Known,static_cast<N>(s)};}
        v.push_back(r);
    }return v.back();
}
int main(){try{
    Plan p;auto a=p.add({Op::Input,0,0,0,1}),b=p.add({Op::Input,0,0,0,std::nullopt});
    auto c=p.add({Op::Select,a,a,b,{}});req(p.solve(c,2).value==Value{Status::Known,1},"lazy select and reuse");
    auto d=p.add({Op::Add,a,b,0,{}});req(p.solve(d,3).value.status==Status::Unknown,"missing input");
    auto e=p.add({Op::Input,0,0,0,std::numeric_limits<N>::max()});auto f=p.add({Op::Add,e,a,0,{}});req(p.solve(f,3).value.status==Status::Overflow,"overflow");
    req(p.solve(c,1).value.status==Status::Budget,"budget");
    size_t rejected=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++rejected;return;}throw std::runtime_error("invalid accepted");};
    reject([&]{p.add({Op::Add,100,0,0,{}});});reject([&]{p.add({Op::Select,0,0,6,{}});});reject([&]{p.solve(100,10);});
    req(p.solve(c,2).value==Value{Status::Known,1},"unchanged");
    std::mt19937 rng(70503);size_t states[4]{},checks=0,bounded=0;
    for(size_t trial=0;trial<1000;++trial){Plan plan;std::vector<Node> nodes;auto add=[&](Node x){nodes.push_back(x);plan.add(x);};
        for(int i=0;i<4;++i){std::optional<N> x;switch(rng()%5){case 0:break;case 1:x=std::numeric_limits<N>::max();break;case 2:x=std::numeric_limits<N>::min();break;default:x=N(rng()%21)-10;}add({Op::Input,0,0,0,x});}
        for(size_t i=4;i<24;++i){auto op=static_cast<Op>(1+rng()%3);add({op,rng()%i,rng()%i,rng()%i,{}});}
        auto expected=oracle(nodes);auto full=plan.solve(23,128);req(full.value==expected,"oracle");++checks;++states[static_cast<unsigned>(expected.status)];
        for(size_t budget=0;budget<=24;++budget){auto r=plan.solve(23,budget);req(r.visits<=budget,"budget bound");req(r.value==(budget<full.visits?Value{Status::Budget}:expected),"budget oracle");++bounded;}
    }
    Plan shared;size_t goal=shared.add({Op::Input,0,0,0,1});for(int i=0;i<18;++i)goal=shared.add({Op::Add,goal,goal,0,{}});
    auto fast=shared.solve(goal,1000000),slow=shared.solve(goal,1000000,false);
    req(fast.value==slow.value&&fast.value==Value{Status::Known,262144}&&fast.visits==19&&slow.visits==524287,"reuse benchmark");
    std::cout<<"oracle_checks="<<checks<<" known="<<states[0]<<" unknown="<<states[1]<<" overflow="<<states[3]<<" budget_checks="<<bounded<<" invalid_rejected="<<rejected<<"\nshared_depth=18 memo_visits="<<fast.visits<<" memo_hits="<<fast.hits<<" repeated_visits="<<slow.visits<<" result="<<fast.value.n<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

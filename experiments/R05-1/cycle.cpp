#include <cstdint>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <vector>
using Number=int64_t;
enum class Op { Recall, Compute, Verify };
enum class Status { Solved, Unknown, Budget, Unverified };
struct Task { std::optional<Number> a,b,cache; unsigned allowed; size_t budget; };
struct Result { Status status=Status::Unknown; std::optional<Number> value; std::vector<Op> trace; size_t rejected=0; };
constexpr unsigned bit(Op op){return 1u<<static_cast<unsigned>(op);}
Result solve(const Task& t){
    for(auto x:{t.a,t.b})if(x&&(*x < -2000000||*x > 2000000))throw std::invalid_argument("range");
    if(t.cache&&(*t.cache < -4000000||*t.cache > 4000000))throw std::invalid_argument("cache range");
    if(t.allowed>7)throw std::invalid_argument("operations");
    Result r;
    auto allowed=[&](Op op){return bool(t.allowed&bit(op));};
    auto spend=[&](Op op){if(r.trace.size()==t.budget){r.status=Status::Budget;return false;}r.trace.push_back(op);return true;};
    if(!t.a||!t.b)return r;
    if(!allowed(Op::Verify)){r.status=Status::Unverified;return r;}
    auto verify=[&](Number candidate){return candidate-*t.b==*t.a;};
    if(allowed(Op::Recall)){
        if(!spend(Op::Recall))return r;
        if(t.cache){if(!spend(Op::Verify))return r;
            if(verify(*t.cache)){r.status=Status::Solved;r.value=t.cache;return r;}
            ++r.rejected;
        }
    }
    if(!allowed(Op::Compute))return r;
    if(!spend(Op::Compute))return r;
    Number candidate=*t.a+*t.b;
    if(!spend(Op::Verify))return r;
    if(verify(candidate)){r.status=Status::Solved;r.value=candidate;}else{++r.rejected;r.status=Status::Unverified;}
    return r;
}
void req(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
int main(){try{
    size_t counts[4]{},checks=0,rejections=0;
    for(Number a=-3;a<=3;++a)for(Number b=-3;b<=3;++b)
    for(unsigned known=0;known<4;++known)for(unsigned cached=0;cached<3;++cached)
    for(unsigned mask=0;mask<8;++mask)for(size_t budget=0;budget<=5;++budget){
        Task t{known&1?std::optional<Number>(a):std::nullopt,known&2?std::optional<Number>(b):std::nullopt,
            cached==0?std::nullopt:std::optional<Number>(a+b+(cached==2)),mask,budget};
        // Independent expected complete trace, truncated at the supplied budget.
        Status expected=Status::Unknown;std::vector<Op> path;size_t bad=0;
        if(known==3){if(!(mask&4))expected=Status::Unverified;else{
            bool hit=(mask&1)&&cached==1;
            if(mask&1){path.push_back(Op::Recall);if(cached)path.push_back(Op::Verify);}
            if(hit)expected=Status::Solved;
            else if(mask&2){path.push_back(Op::Compute);path.push_back(Op::Verify);expected=Status::Solved;}
            if((mask&1)&&cached==2&&budget>=2)bad=1;
        }}
        if(path.size()>budget){path.resize(budget);expected=Status::Budget;}
        auto r=solve(t);req(r.status==expected&&r.trace==path&&r.rejected==bad,"oracle state/trace");
        req(r.value.has_value()==(expected==Status::Solved),"no unchecked result");
        if(r.value)req(*r.value==a+b,"sum oracle");
        ++counts[static_cast<unsigned>(r.status)];++checks;rejections+=r.rejected;
    }
    auto edge=solve({2000000,2000000,std::nullopt,6,2});req(edge.value==4000000,"upper edge");
    edge=solve({-2000000,-2000000,std::nullopt,6,2});req(edge.value==-4000000,"lower edge");
    edge=solve({2000000,2000000,4000000,5,2});req(edge.value==4000000,"cached edge");
    size_t invalid=0;auto reject=[&](auto fn){try{fn();}catch(const std::invalid_argument&){++invalid;return;}throw std::runtime_error("invalid accepted");};
    reject([]{solve({2000001,0,0,7,5});});reject([]{solve({0,0,-4000001,7,5});});reject([]{solve({0,0,0,8,5});});
    std::cout<<"cases="<<checks<<" solved="<<counts[0]<<" unknown="<<counts[1]<<" budget="<<counts[2]<<" unverified="<<counts[3]<<" rejected_candidates="<<rejections<<" invalid_inputs="<<invalid<<" edge_checks=3\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

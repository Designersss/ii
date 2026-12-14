#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <optional>
#include <random>
#include <stdexcept>
#include <vector>
using Clock=std::chrono::steady_clock;
enum Method { Scan, Binary, Hint };
enum class Status { Solved, Unknown, Budget, Unverified };
struct Task { unsigned bucket; int x; std::optional<size_t> hint; };
struct Result { Status status=Status::Unknown; size_t index=0,work=0,attempts=0; };
using Order=std::array<Method,3>;
using Data=std::array<std::vector<int>,4>;
constexpr Order scan_first{Scan,Binary,Hint}, binary_first{Binary,Scan,Hint}, hint_first{Hint,Binary,Scan};
constexpr size_t unlimited=100000;
void req(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
size_t expected(size_t n,int x){return x<=1?0:std::min(n,static_cast<size_t>(x/2));}
Result run(const std::vector<int>& a,const Task& t,Order order,unsigned allowed,size_t budget){
    Result r;
    if(!(allowed&8)){r.status=Status::Unverified;return r;}
    auto less=[&](size_t i)->bool{if(r.work==budget)throw Status::Budget;++r.work;return a[i]<t.x;};
    auto verify=[&](size_t i){return i<=a.size()&&(i==0||less(i-1))&&(i==a.size()||!less(i));};
    try{for(auto m:order){if(!(allowed&(1u<<m)))continue;if(m==Hint&&!t.hint)continue;++r.attempts;
        size_t i=0;
        if(m==Hint)i=*t.hint;
        else if(m==Scan){while(i<a.size()&&less(i))++i;}
        else {size_t hi=a.size();while(i<hi){size_t mid=i+(hi-i)/2;if(less(mid))i=mid+1;else hi=mid;}}
        if(verify(i)){r.status=Status::Solved;r.index=i;return r;}
    }}catch(Status s){r.status=s;}
    return r;
}
std::vector<Task> generate(const Data& d,unsigned seed,size_t per_bucket,bool shifted){
    std::mt19937 rng(seed);std::vector<Task> ts;constexpr unsigned hits[]={25,85,10,90};
    for(unsigned b=0;b<d.size();++b)for(size_t k=0;k<per_bucket;++k){size_t n=d[b].size();int x=static_cast<int>(rng()%(2*n+3))-1;
        std::optional<size_t> hint;if(rng()%5!=0){size_t correct=expected(n,x);hint=(!shifted&&rng()%100<hits[b])?correct:(correct+1)%(n+1);}
        ts.push_back({b,x,hint});}
    std::shuffle(ts.begin(),ts.end(),rng);return ts;
}
using Policy=std::array<std::array<Order,2>,4>;
Policy calibrate(const Data& d,const std::vector<Task>& ts){
    const std::array<Order,3> choices{scan_first,binary_first,hint_first};
    size_t costs[4][2][3]{};Policy p{};
    for(const auto& t:ts)for(size_t j=0;j<choices.size();++j){auto r=run(d[t.bucket],t,choices[j],15,unlimited);req(r.status==Status::Solved&&r.index==expected(d[t.bucket].size(),t.x),"calibration");costs[t.bucket][t.hint.has_value()][j]+=r.work;}
    for(unsigned b=0;b<4;++b)for(unsigned h=0;h<2;++h){size_t best=0;for(size_t j=1;j<3;++j)if(costs[b][h][j]<costs[b][h][best])best=j;
        p[b][h]=choices[best];std::cout<<"cal bucket="<<b<<" hint="<<h<<" work_scan="<<costs[b][h][0]<<" work_binary="<<costs[b][h][1]<<" work_hint="<<costs[b][h][2]<<" choice="<<p[b][h][0]<<'\n';}
    return p;
}
Result adaptive(const Data& d,const Task& t,const Policy& p,unsigned allowed,size_t budget){return run(d[t.bucket],t,p[t.bucket][t.hint.has_value()],allowed,budget);}
void evaluate(const Data& d,const std::vector<Task>& ts,const Policy& p,const char* label){
    for(unsigned method=0;method<4;++method){std::vector<double> ns;ns.reserve(ts.size());size_t work=0,attempts=0;
        auto start=Clock::now();
        for(const auto& t:ts){auto t0=Clock::now();Result r=method==3?adaptive(d,t,p,15,unlimited):run(d[t.bucket],t,method==0?scan_first:method==1?binary_first:hint_first,15,unlimited);auto t1=Clock::now();
            req(r.status==Status::Solved&&r.index==expected(d[t.bucket].size(),t.x),"test oracle");work+=r.work;attempts+=r.attempts;ns.push_back(std::chrono::duration<double,std::nano>(t1-t0).count());}
        double total=std::chrono::duration<double,std::milli>(Clock::now()-start).count();std::sort(ns.begin(),ns.end());
        std::cout<<label<<" method="<<method<<" solved="<<ts.size()<<" work="<<work<<" attempts="<<attempts<<" p50_ns="<<ns[ns.size()/2]<<" p95_ns="<<ns[ns.size()*95/100]<<" p99_ns="<<ns[ns.size()*99/100]<<" loop_ms="<<total<<'\n';
    }
}
int main(){try{
    Data d;size_t sizes[]={8,64,512,4096};for(unsigned b=0;b<4;++b)for(size_t i=0;i<sizes[b];++i)d[b].push_back(static_cast<int>(2*i+1));
    auto train=generate(d,70502,1000,false),test=generate(d,70503,3000,false),shift=generate(d,70504,3000,true);
    auto p=calibrate(d,train);evaluate(d,test,p,"heldout");evaluate(d,shift,p,"shift");
    size_t checks=0,states[4]{};for(size_t k=0;k<400;++k){const auto& t=test[k];for(unsigned mask=0;mask<16;++mask)for(size_t budget=0;budget<=15;++budget){auto r=adaptive(d,t,p,mask,budget);
        req(r.work<=budget,"budget");if(r.status==Status::Solved)req((mask&8)&&r.index==expected(d[t.bucket].size(),t.x),"bounded oracle");
        if(!(mask&8))req(r.status==Status::Unverified&&r.work==0&&r.attempts==0,"verification permission");
        if((mask&8)&&!(mask&7))req(r.status==Status::Unknown&&r.attempts==0,"method permission");
        auto full=adaptive(d,t,p,mask,unlimited);if(budget>=full.work)req(r.status==full.status&&r.work==full.work,"budget consistency");
        if(full.status==Status::Solved&&budget<full.work)req(r.status==Status::Budget,"budget exhausted");
        ++checks;++states[static_cast<unsigned>(r.status)];}}
    std::cout<<"bounded_checks="<<checks<<" solved="<<states[0]<<" unknown="<<states[1]<<" budget="<<states[2]<<" unverified="<<states[3]<<"\nPASS\n";
}catch(const std::exception& e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

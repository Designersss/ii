#include "mixed_impl.hpp"
#include <array>
#include <ctime>
#include <random>
#include <chrono>
using Timer=std::chrono::steady_clock;
I linear(I x){return 3*x+2;}
I quadratic(I x){return x*x-2*x+1;}
I cube(I x){return x*x*x;}
I periodic(I x){return x%3;}
I shifted(I x){return x<0?x+1:x+2;}
I wide(I x){return 98765*x+1234567;}
struct Query { I x; unsigned mask,mode; size_t budget; };
Answer actual(const Core& core,Query t){Context ctx;
    if(t.mask&1)ctx.rel.observe(ctx.item,"applicable",ctx.model,true);
    if(t.mask&2)ctx.rel.observe(ctx.item,"applicable",ctx.model,false);
    if(t.mode)ctx.props.observe(ctx.item,"input",p::Value{t.x});
    if(t.mode==2)ctx.props.observe(ctx.item,"input",p::Value{t.x+1});
    return solve_mixed(core,ctx,t.budget);
}
Answer direct(const vector<I>& ref,Query t){
    if(t.mask==3||t.mode==2)return {Outcome::Conflict};
    if(t.mask==2)return {Outcome::Refuted};
    if(!t.mask||!t.mode)return {Outcome::Unknown};
    if(t.x<0||t.x>=128)return {Outcome::Unverified};
    if(t.budget<2)return {Outcome::Budget};
    return {Outcome::Verified,2*ref.at(static_cast<size_t>(t.x))};
}
vector<Query> generate(){std::mt19937 rng(70555);vector<Query> out;out.reserve(12000);
    for(int k=0;k<12000;++k){Query t{I(rng()%128),1,1,2};switch(k%10){case 0:t.mask=0;break;case 1:t.mode=0;break;case 2:t.mask=3;break;case 3:t.mode=2;break;case 4:t.mask=2;break;case 5:t.budget=rng()%2;break;case 6:t.x+=128;break;default:break;}out.push_back(t);}
    std::shuffle(out.begin(),out.end(),rng);return out;
}
void benchmark(const Core& core,const vector<I>& ref,const vector<Query>& tasks){
    for(int method=0;method<2;++method){vector<double> batches;vector<double> cpu;uint64_t checksum=0;size_t counts[6]{};
        for(int rep=0;rep<5;++rep){uint64_t sum=0;auto begin=Timer::now();auto c0=std::clock();
            for(auto t:tasks){auto a=method?direct(ref,t):actual(core,t);sum+=unsigned(a.status)+uint64_t(a.value.value_or(0));if(rep==0)++counts[unsigned(a.status)];}
            cpu.push_back(1000.*(std::clock()-c0)/CLOCKS_PER_SEC);batches.push_back(std::chrono::duration<double,std::milli>(Timer::now()-begin).count());
            if(!rep)checksum=sum;else req(sum==checksum,"checksum repeat");
        }
        vector<double> latency,answered;latency.reserve(tasks.size());
        for(auto t:tasks){auto begin=Timer::now();auto a=method?direct(ref,t):actual(core,t);auto end=Timer::now();double ns=std::chrono::duration<double,std::nano>(end-begin).count();latency.push_back(ns);if(a.value)answered.push_back(ns);auto e=direct(ref,t);req(a.status==e.status&&a.value==e.value,"benchmark oracle");}
        sort(latency.begin(),latency.end());sort(answered.begin(),answered.end());auto b=batches,c=cpu;sort(b.begin(),b.end());sort(c.begin(),c.end());
        cout<<"bench="<<(method?"table":"mixed")<<" queries="<<tasks.size()<<" answered="<<counts[0]<<" checksum="<<checksum<<" batch_ms=";for(auto v:batches)cout<<v<<',';cout<<" median_ms="<<b[2]<<" cpu_ms="<<c[2]<<" p50_ns="<<latency[latency.size()/2]<<" p95_ns="<<latency[latency.size()*95/100]<<" p99_ns="<<latency[latency.size()*99/100]<<" answered_p50_ns="<<answered[answered.size()/2]<<" answered_p99_ns="<<answered[answered.size()*99/100]<<'\n';
    }
}
int main(int argc,char** argv){try{
    const string mode=argc>1?argv[1]:"all";
    if(mode=="serve"||mode=="table"){vector<I> ref;for(I x=0;x<128;++x)ref.push_back(cube(x));auto tasks=generate();uint64_t sum=0;
        if(mode=="serve"){auto core=Core::load("cube.snapshot",true);for(auto t:tasks){auto a=actual(core,t);auto e=direct(ref,t);req(a.status==e.status&&a.value==e.value,"serve oracle");sum+=unsigned(a.status)+uint64_t(a.value.value_or(0));}}
        else for(auto t:tasks){auto a=direct(ref,t);sum+=unsigned(a.status)+uint64_t(a.value.value_or(0));}
        cout<<"mode="<<mode<<" checksum="<<sum<<" PASS\n";return 0;}
    const array<pair<const char*,Fn>,6> families{{{"linear",linear},{"quadratic",quadratic},{"cube",cube},{"periodic",periodic},{"shifted",shifted},{"wide",wide}}};
    size_t accepted=0,raw_ok=0,raw_total=0,verified=0,wrong=0,unverified=0,total=0;
    for(auto [name,fn]:families){Core core;auto t0=Timer::now();auto learned=core.learn("f",samples(fn,-30,K),samples(fn,-8,8),false);double train_us=std::chrono::duration<double,std::micro>(Timer::now()-t0).count();
        if(!learned.id){total+=128;unverified+=128;cout<<"family="<<name<<" learn="<<learned.status<<" train_us="<<train_us<<" tried="<<learned.tried<<" raw_correct=NA raw_total=0 verified=0 refused=128\n";continue;}
        ++accepted;size_t ok=0,v=0,u=0;for(I x=0;x<640;++x)ok+=core.recall("f",x)==optional<I>(fn(x));raw_ok+=ok;raw_total+=640;
        vector<I> ref;for(I x=0;x<128;++x)ref.push_back(fn(x));t0=Timer::now();core.store("reference",ref);double store_us=std::chrono::duration<double,std::micro>(Timer::now()-t0).count();
        string path=string(name)+".snapshot";t0=Timer::now();core.save(path);double save_us=std::chrono::duration<double,std::micro>(Timer::now()-t0).count();t0=Timer::now();auto loaded=Core::load(path,true);double load_us=std::chrono::duration<double,std::micro>(Timer::now()-t0).count();
        for(I x=0;x<128;++x){auto a=actual(loaded,{x,1,1,2});if(a.status==Outcome::Verified){++v;if(a.value!=2*fn(x))++wrong;}else{req(a.status==Outcome::Unverified&&!a.value,"refusal");++u;}}
        verified+=v;unverified+=u;total+=128;
        cout<<"family="<<name<<" learn="<<learned.status<<" train_us="<<train_us<<" tried="<<learned.tried<<" raw_correct="<<ok<<" raw_total=640 verified="<<v<<" refused="<<u<<" skill_bytes="<<loaded.skill_bytes("f")<<" reference_bytes="<<loaded.array_bytes("reference")<<" snapshot_bytes="<<filesystem::file_size(path)<<" store_us="<<store_us<<" save_us="<<save_us<<" load_us="<<load_us<<'\n';
        if(string(name)=="cube"){req(v==128,"cube coverage");benchmark(loaded,ref,generate());}
        else filesystem::remove(path);
    }
    req(wrong==0&&verified+unverified==total,"false verified answer");cout<<"families=6 learned="<<accepted<<" raw_correct="<<raw_ok<<" raw_total="<<raw_total<<" eligible="<<total<<" verified="<<verified<<" refused="<<unverified<<" wrong_verified="<<wrong<<"\nPASS\n";
}catch(const exception& ex){cerr<<"FAIL "<<ex.what()<<'\n';return 1;}}

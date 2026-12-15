#define main previous_main
#include "revision.cpp"
#undef main
// New workload: all methods allowed; scarce vs generous budgets; varied cache errors.
int main(int argc,char** argv){try{req(argc==2,"seed");std::mt19937 rng(std::stoul(argv[1]));
 for(U profile=0;profile<2;profile++){std::vector<Number> nums;std::vector<Logic> ls;std::vector<Evidence> es;
 for(U i=0;i<2000;i++){
 I a=I(rng()%2000001)-1000000,b=I(rng()%2000001)-1000000;U calls=profile?2:1+U(rng()%2);nums.push_back({a,b,i%7?std::optional<I>(a+b+I(i%2==0)):std::nullopt,3,{calls,0,0}});
 U n=3+rng()%8;Logic l{n,{},{},int(1+rng()%n),12,{calls,profile?1024u:1u<<(rng()%(n+1)),0}};
 auto lit=[&](U x){return int(x)*(rng()%2?1:-1);};for(U j=1;j<=n;j++)if(rng()%100<((i%2)?80:15))l.facts.push_back(lit(j));if(i%13==0){l.facts.push_back(1);l.facts.push_back(-1);}for(U j=0;j<n*3;j++){U h=2+rng()%(n-1);l.rules.push_back({lit(1+rng()%(h-1)),lit(1+rng()%(h-1)),lit(h)});}l.goal=lit(U(l.goal));ls.push_back(std::move(l));
 Evidence e{1,1,U(rng()%10),U(rng()%10),i%4==0,{},{},48,{calls,0,profile?40u:U(rng()%24)}};
 auto row=[&](){U b=rng()%8,k=rng()%8;return Record{1+U(rng()%2),1+U(rng()%2),b,b+1+U(rng()%8),k,k+U(rng()%10),bool(rng()%2)};};for(U j=0;j<1+i%12;j++)e.local.push_back(row());for(U j=0;j<1+i%16;j++)e.extra.push_back(row());es.push_back(std::move(e));}
 std::cout<<"profile="<<profile<<" seed="<<argv[1]<<'\n';
 evaluate("number",nums,number,[](const Number& q){Result r;finish(r,Value,q.a+q.b);return r;});evaluate("logic",ls,logic,[](const Logic& q){Result r;finish(r,oracle(q));return r;});evaluate("evidence",es,evidence,[](const Evidence& q){Result r;finish(r,oracle(q));return r;});
 // Repeated batch timing includes selection, attempts, checks internal to the solver, and result.
 for(U mode=0;mode<3;mode++){std::vector<long long> batches;uint64_t checksum=0;for(U rep=0;rep<5;rep++){auto t=Clock::now();uint64_t sum=0;auto record=[&](Result r){sum+=U(r.status)+r.calls+r.assignments+r.records+uint64_t(r.value.value_or(0));};for(const auto& q:nums)record(number(q,mode));for(const auto& q:ls)record(logic(q,mode));for(const auto& q:es)record(evidence(q,mode));batches.push_back(std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-t).count());if(rep)req(sum==checksum,"checksum");else checksum=sum;}std::cout<<"batch mode="<<mode<<" us=";for(auto x:batches)std::cout<<x<<',';std::cout<<" checksum="<<checksum<<'\n';}
 }std::cout<<"comparisons=36000 PASS\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

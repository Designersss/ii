#include <bits/stdc++.h>
#include "../R04-4/events.hpp"
namespace evd {
#define main evidence_original_main
#include "../R07-1/evidence.cpp"
#undef main
}
namespace evt=ii::events;
using Frame=std::array<std::string,3>;
struct Result{std::string value; unsigned line; bool operator==(const Result&)const=default;};
void check(bool x,const char* why){if(!x)throw std::runtime_error(why);}
struct Story{
    Memory entities; evt::Events events{entities}; evd::Memory evidence;
    std::vector<unsigned> lines; std::map<unsigned,evd::U> proofs;
    unsigned scope;
    explicit Story(unsigned s):scope(s){check(s>0,"scope");events.define("transfer",{"agent","theme","recipient"});}
    void add(unsigned line,const Frame& f){
        check(line>0&&(lines.empty()||line>lines.back()),"line order");
        for(auto& x:f)check(!x.empty()&&x!="?"&&x!="*","fact value");
        std::vector<Id> ids;
        for(auto& x:f)ids.push_back(entities.declare(Kind::Object,x,x));
        events.record(std::to_string(line),{"transfer",ids,evt::Interval{line,line}});
        auto src=evidence.source(std::to_string(scope)+":"+std::to_string(line));
        auto id=evidence.add({{line,scope},src,line,evd::inf,line,evd::inf,true});
        proofs.emplace(line,id);lines.push_back(line);
    }
    void retract(unsigned line,unsigned asof){evidence.retract(proofs.at(line),asof);}
    std::optional<Result> match(unsigned line,const Frame& q,unsigned asof)const{
        auto e=events.query(std::to_string(line));
        if(!e||line>=asof||!evidence.verifies({line,scope},asof,asof,proofs.at(line),true))return {};
        std::optional<std::string> value;
        for(unsigned j=0;j<3;++j){
            auto& x=entities.at(e->participants[j]).label;
            if(q[j]=="?")value=x;
            else if(q[j]!="*"&&q[j]!=x)return {};
        }
        if(!value)return {};
        return Result{*value,line};
    }
    std::optional<Result> answer(const Frame& q,unsigned asof)const{
        if(std::count(q.begin(),q.end(),"?")!=1)return {};
        for(auto i=lines.rbegin();i!=lines.rend();++i)if(auto z=match(*i,q,asof))return z;
        return {};
    }
    bool verify(const Frame& q,unsigned asof,const Result& z)const{
        if(std::count(q.begin(),q.end(),"?")!=1)return false;
        // Separate forward scan, using participant API and evidence identity.
        std::optional<Result> latest;
        const std::array<std::string,3> roles{"agent","theme","recipient"};
        for(unsigned line:lines){
            if(line>=asof)continue;
            auto id=proofs.at(line);
            auto a=evidence.query({line,scope},asof,asof);
            if(a.state()!=evd::State::Supported||a.pos!=std::vector<evd::U>{id})continue;
            if(evidence.sources.at(evidence.records.at(id).source).locator!=std::to_string(scope)+":"+std::to_string(line))return false;
            bool ok=true;std::string value;
            for(unsigned j=0;j<3;++j){
                auto p=events.participant(std::to_string(line),roles[j]);if(!p)return false;
                auto& x=entities.at(*p).label;
                if(q[j]=="?")value=x;else if(q[j]!="*"&&q[j]!=x)ok=false;
            }
            if(ok)latest=Result{value,line};
        }
        return latest==z;
    }
};
void controls(){
    Story s(1);s.add(1,{"A","book","B"});s.add(3,{"A","book","C"});
    Frame q{"A","book","?"};
    check(s.answer(q,2)==Result{"B",1},"historical");
    check(s.answer(q,3)==Result{"B",1},"no current/future line");
    check(s.answer(q,4)==Result{"C",3},"latest");
    check(s.verify(q,4,{"C",3}),"verified");
    check(!s.verify(q,4,{"B",1}),"stale");
    check(!s.verify(q,4,{"B",3}),"wrong participant");
    check(!s.answer({"D","book","?"},4),"unknown");
    check(!s.answer({"?","book","?"},4),"multiple gap");
    check(s.answer({"*","book","?"},4)==Result{"C",3},"wildcard");
    s.retract(3,5);
    check(s.answer(q,5)==Result{"B",1}&&!s.verify(q,5,{"C",3}),"withdrawn");
    check(s.answer(q,4)==Result{"C",3},"past asof");
    Story other(2);check(!other.answer(q,5),"story isolation");
    std::cerr<<"native_controls=12 PASS\n";
}
int main(int argc,char** argv){
    try{
        controls();if(argc==2&&std::string(argv[1])=="control")return 0;
        check(argc==1,"arguments");
        std::unique_ptr<Story> story;unsigned scope=0,previous=0;size_t facts=0,queries=0,verified=0;
        char op;unsigned s,line;Frame f;std::vector<long long> ns;
        while(std::cin>>op>>s>>line>>f[0]>>f[1]>>f[2]){
            if(s!=scope){check(s>scope,"story order");story=std::make_unique<Story>(s);scope=s;previous=0;}
            check(line>previous,"sequence");previous=line;
            if(op=='F'){story->add(line,f);++facts;}
            else if(op=='Q'){
                auto t=std::chrono::steady_clock::now();
                auto a=story->answer(f,line);
                if(a){check(story->verify(f,line,*a),"proof failed");++verified;}
                ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count());
                ++queries;std::cout<<s<<'\t'<<line<<'\t';
                if(a)std::cout<<a->value<<'\t'<<a->line;else std::cout<<"-\t0";
                std::cout<<'\n';
            }else throw std::runtime_error("op");
        }
        check(std::cin.eof(),"input");check(!ns.empty(),"no queries");
        std::sort(ns.begin(),ns.end());
        std::cerr<<"facts="<<facts<<" queries="<<queries<<" verified="<<verified<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

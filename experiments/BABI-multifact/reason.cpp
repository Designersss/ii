#include <bits/stdc++.h>
#include "../R04-4/events.hpp"
namespace evd{
#define main evidence_original_main
#include "../R07-1/evidence.cpp"
#undef main
}
struct Result{std::string value;unsigned item,move;bool operator==(const Result&)const=default;};
void check(bool b,const char* s){if(!b)throw std::runtime_error(s);}
struct World{
    Memory entities;ii::events::Events events{entities};evd::Memory evidence;
    std::vector<unsigned> lines;std::map<unsigned,evd::U> ids;unsigned scope;
    explicit World(unsigned s):scope(s){
        for(auto op:{"M","T","D"})events.define(op,{"person","target"});
    }
    void add(unsigned line,char op,const std::string& x,const std::string& y){
        check(line>0&&line<evd::inf&&(lines.empty()||line>lines.back()),"order");
        check(op=='M'||op=='T'||op=='D',"op");
        auto a=entities.declare(Kind::Object,"person:"+x,x);
        auto b=entities.declare(Kind::Object,std::string(op=='M'?"place:":"item:")+y,y);
        events.record(std::to_string(line),{std::string(1,op),{a,b},ii::events::Interval{line,line}});
        auto src=evidence.source(std::to_string(scope)+":"+std::to_string(line));
        ids[line]=evidence.add({{line,scope},src,line,evd::inf,line,evd::inf,true});lines.push_back(line);
    }
    void retract(unsigned line,unsigned t){evidence.retract(ids.at(line),t);}
    bool live(unsigned line,unsigned t)const{
        return line<t&&evidence.verifies({line,scope},t,t,ids.at(line),true);
    }
    std::optional<Result> answer(const std::string& object,unsigned t)const{
        if(object=="-")return {};
        // Replay live events into temporal state; two source IDs retained.
        struct Pos{std::string place;unsigned source;};
        struct Item{std::string holder;std::optional<Pos> placed;unsigned source;};
        std::map<std::string,Pos> person;
        std::map<std::string,Item> items;
        for(auto line:lines){
            if(!live(line,t))continue;
            auto e=events.query(std::to_string(line)).value();
            auto x=entities.at(e.participants[0]).label,y=entities.at(e.participants[1]).label;
            if(e.action=="M")person[x]={y,line};
            else if(e.action=="T")items[y]={x,{},line};
            else{auto it=person.find(x);items[y]={"",it==person.end()?std::nullopt:std::optional<Pos>{it->second},line};}
        }
        auto it=items.find(object);if(it==items.end())return {};
        const auto& item=it->second;
        if(!item.holder.empty()){
            auto p=person.find(item.holder);if(p==person.end())return {};
            return Result{p->second.place,item.source,p->second.source};
        }
        if(!item.placed)return {};
        return Result{item.placed->place,item.source,item.placed->source};
    }
    bool verify(const std::string& object,unsigned t,const Result& z)const{
        // Independent backward search, no replay state. Recheck source identity and latest relevant observations.
        auto valid=[&](unsigned i){
            if(!live(i,t))return false;
            auto r=evidence.records.at(ids.at(i));
            return evidence.sources.at(r.source).locator==std::to_string(scope)+":"+std::to_string(i);
        };
        for(auto i=lines.rbegin();i!=lines.rend();++i){
            if(!valid(*i))continue;
            auto e=events.query(std::to_string(*i)).value();
            if(e.action=="M"||entities.at(e.participants[1]).label!=object)continue;
            if(*i!=z.item)return false;
            auto holder=e.participants[0];unsigned limit=e.action=="D"?*i:t;
            for(auto j=lines.rbegin();j!=lines.rend();++j){
                if(*j>=limit||!valid(*j))continue;
                auto m=events.query(std::to_string(*j)).value();
                if(m.action=="M"&&m.participants[0]==holder)
                    return *j==z.move&&entities.at(m.participants[1]).label==z.value;
            }
            return false;
        }
        return false;
    }
};
void controls(){
    World w(1);w.add(1,'M',"A","kitchen");w.add(2,'T',"A","book");w.add(3,'M',"A","office");
    check(w.answer("book",3)==Result{"kitchen",2,1},"history");
    auto old=w.answer("book",4);check(old==Result{"office",2,3}&&w.verify("book",4,*old),"carried");
    w.add(4,'D',"A","book");w.add(5,'M',"A","garden");
    check(w.answer("book",6)==Result{"office",4,3},"dropped");
    check(!w.verify("book",6,*old),"stale proof");
    check(!w.verify("book",6,{"garden",4,5}),"forged");
    w.retract(3,7);
    check(w.answer("book",7)==Result{"kitchen",4,1},"revision");
    check(w.answer("book",6)==Result{"office",4,3},"historical revision");
    check(!w.verify("book",7,{"office",4,3}),"withdrawn proof");
    check(w.verify("book",7,{"kitchen",4,1}),"fresh proof");
    World other(2);check(!other.answer("book",7),"scope");
    other.add(1,'T',"B","book");check(!other.answer("book",2),"missing location");
    check(!w.answer("unknown",7),"unknown");
    std::cerr<<"controls=12 PASS\n";
}
int main(){
    try{
        controls();std::unique_ptr<World> w;unsigned scope=0,previous=0,s,i;char op;std::string x,y;
        size_t facts=0,queries=0,verified=0;std::vector<long long> ns;
        while(std::cin>>s>>i>>op>>x>>y){
            if(s!=scope){check(s>scope,"scope order");w=std::make_unique<World>(s);scope=s;previous=0;}
            check(i>previous,"sequence");previous=i;
            if(op!='Q'){w->add(i,op,x,y);++facts;continue;}
            auto t=std::chrono::steady_clock::now();auto r=w->answer(x,i);
            if(r){check(w->verify(x,i,*r),"verify");++verified;}
            ns.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count());
            ++queries;std::cout<<s<<'\t'<<i<<'\t';if(r)std::cout<<r->value<<'\t'<<r->item<<'\t'<<r->move;else std::cout<<"-\t0\t0";std::cout<<'\n';
        }
        check(std::cin.eof()&&!ns.empty(),"input");std::sort(ns.begin(),ns.end());
        std::cerr<<"facts="<<facts<<" queries="<<queries<<" verified="<<verified<<" p50_p95_p99_ns="<<ns[ns.size()/2]<<'/'<<ns[ns.size()*95/100]<<'/'<<ns[ns.size()*99/100]<<'\n';
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

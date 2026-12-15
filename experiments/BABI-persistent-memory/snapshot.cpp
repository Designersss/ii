#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#include "native_embed.hpp"
using Store=std::map<unsigned,std::unique_ptr<Story>>;
constexpr size_t max_bytes=16*1024*1024,max_records=100000,max_scopes=10000;
uint64_t checksum(const std::string& s){
    uint64_t h=14695981039346656037ull;
    for(unsigned char c:s){h^=c;h*=1099511628211ull;}
    return h;
}
bool token(const std::string& s){
    return !s.empty()&&s.size()<=128&&s!="?"&&s!="*"&&
        std::all_of(s.begin(),s.end(),[](unsigned char c){return c>=33&&c<=126;});
}
Story& scope(Store& m,unsigned id){
    check(id>0&&id<evd::inf,"scope range");
    auto it=m.find(id);
    if(it==m.end()){check(m.size()<max_scopes,"scope limit");it=m.emplace(id,std::make_unique<Story>(id)).first;}
    return *it->second;
}
std::string wrap(const std::string& payload){
    std::ostringstream o;o<<"II-EVENT-1 "<<payload.size()<<' '<<checksum(payload)<<'\n'<<payload;return o.str();
}
std::string encode(const Store& m){
    size_t count=0;for(auto& [id,s]:m){(void)id;count+=s->lines.size();}
    check(count<=max_records&&m.size()<=max_scopes,"snapshot limit");
    std::ostringstream o;o<<m.size()<<' '<<count<<'\n';
    for(auto& [id,s]:m){
        o<<"S "<<id<<' '<<s->lines.size()<<'\n';
        for(auto line:s->lines){
            auto e=s->events.query(std::to_string(line));check(bool(e),"missing event");
            auto r=s->evidence.records.at(s->proofs.at(line));
            check(r.source<s->evidence.sources.size()&&s->evidence.sources[r.source].locator==std::to_string(id)+":"+std::to_string(line),"source locator");
            check(r.key==evd::Key{line,id}&&r.begin==line&&r.known==line&&r.end==evd::inf&&r.positive,"unsupported evidence");
            o<<"F "<<line<<' '<<r.withdrawn;
            for(auto p:e->participants){auto& x=s->entities.at(p).label;check(token(x),"token");o<<' '<<x;}
            o<<'\n';
        }
    }
    auto payload=o.str();check(payload.size()<=max_bytes,"size limit");return wrap(payload);
}
Store decode(const std::string& bytes){
    check(bytes.size()<=max_bytes+128,"size limit");
    auto nl=bytes.find('\n');check(nl!=std::string::npos,"header");
    std::istringstream h(bytes.substr(0,nl));std::string magic,extra;size_t len;uint64_t digest;
    check(bool(h>>magic>>len>>digest)&&!(h>>extra)&&magic=="II-EVENT-1","header");
    auto payload=bytes.substr(nl+1);
    check(len==payload.size()&&len<=max_bytes&&checksum(payload)==digest,"checksum or length");
    std::istringstream in(payload);size_t scopes,count;
    check(bool(in>>scopes>>count)&&scopes<=max_scopes&&count<=max_records,"counts");
    Store m;unsigned last=0;size_t seen=0;
    for(size_t i=0;i<scopes;++i){
        char op;unsigned id;size_t n;
        check(bool(in>>op>>id>>n)&&op=='S'&&id>last&&id<evd::inf&&n<=count-seen,"scope record");
        last=id;auto& s=scope(m,id);
        for(size_t j=0;j<n;++j){
            unsigned line,withdrawn;Frame f;
            check(bool(in>>op>>line>>withdrawn>>f[0]>>f[1]>>f[2])&&op=='F'&&line>0&&line<evd::inf&&withdrawn>=line,"event record");
            for(auto& x:f)check(token(x),"token");
            s.add(line,f);if(withdrawn!=evd::inf)s.retract(line,withdrawn);
        }
        seen+=n;
    }
    check(seen==count&&!(in>>extra),"trailing or count mismatch");
    check(encode(m)==bytes,"noncanonical snapshot");
    return m;
}
std::string read_bytes(const std::string& path){
    std::ifstream in(path,std::ios::binary|std::ios::ate);check(bool(in),"open snapshot");
    auto n=in.tellg();check(n>=0&&uint64_t(n)<=max_bytes+128,"snapshot size");
    std::string b(static_cast<size_t>(n),'\0');in.seekg(0);
    check(bool(in.read(b.data(),n)),"read snapshot");return b;
}
void save(const Store& m,const std::string& path){
    auto b=encode(m);auto tmp=path+".stage";
    {std::ofstream o(tmp,std::ios::binary|std::ios::trunc);check(bool(o),"open stage");o.write(b.data(),b.size());o.close();check(bool(o),"write stage");}
    std::filesystem::rename(tmp,path);
}
Store load(const std::string& path){return decode(read_bytes(path));}
void snapshot_controls(){
    Store m;auto& s=scope(m,1);s.add(1,{"A","book","B"});s.add(3,{"A","book","C"});s.retract(3,5);
    scope(m,2).add(1,{"A","book","D"});
    Frame q{"A","book","?"};auto b=encode(m);auto r=decode(b);
    check(encode(r)==b,"canonical");
    check(r.at(1)->answer(q,4)==Result{"C",3},"historical");
    check(r.at(1)->answer(q,5)==Result{"B",1},"withdrawal");
    check(!r.at(1)->verify(q,5,{"C",3}),"stale proof");
    check(r.at(2)->answer(q,5)==Result{"D",1},"isolation");
    check(r.at(1)->verify(q,4,{"C",3}),"proof");
    unsigned rejected=0;
    auto bad=[&](const std::string& z){try{auto tmp=decode(z);(void)tmp;}catch(const std::exception&){++rejected;}};
    auto changed=b;changed.back()='x';bad(changed);bad(b.substr(0,b.size()-1));bad(b+"x");
    bad(wrap("1 1\nS 1 1\nF 1 0 A book B\n"));
    bad(wrap("1 2\nS 1 2\nF 1 4294967295 A book B\nF 1 4294967295 A book C\n"));
    bad(wrap("10001 0\n"));bad(wrap("1 1\nS 1 1\nF 1 4294967295 ? book B\n"));
    check(rejected==7,"malformed controls");
    check(encode(m)==b,"unchanged live state");
    std::cerr<<"snapshot_controls=14 PASS malformed=7\n";
}
void frames(Store& m,bool build){
    char op;unsigned s,line;Frame f;size_t facts=0,queries=0,verified=0;unsigned last_s=0,last_line=0;
    while(std::cin>>op>>s>>line>>f[0]>>f[1]>>f[2]){
        check(s>0&&s<evd::inf&&line>0&&line<evd::inf,"frame bounds");
        if(s!=last_s){check(s>last_s,"scope order");last_s=s;last_line=0;}
        check(line>last_line,"line order");last_line=line;
        if(op=='F'){
            if(build){for(auto& x:f)check(token(x),"fact token");scope(m,s).add(line,f);}
            ++facts;
        }else if(op=='Q'){
            if(build)scope(m,s);
            auto it=m.find(s);std::optional<Result> a;
            if(it!=m.end())a=it->second->answer(f,line);
            if(a){check(it->second->verify(f,line,*a),"proof failed");++verified;}
            ++queries;std::cout<<s<<'\t'<<line<<'\t';
            if(a)std::cout<<a->value<<'\t'<<a->line;else std::cout<<"-\t0";
            std::cout<<'\n';
        }else throw std::runtime_error("op");
    }
    check(std::cin.eof(),"input");std::cerr<<"scopes="<<m.size()<<" facts="<<facts<<" queries="<<queries<<" verified="<<verified<<'\n';
}
int main(int argc,char** argv){
    try{
        check(argc>=2,"mode");std::string mode=argv[1];
        if(mode=="control"){snapshot_controls();return 0;}
        if(mode=="write"&&argc==3){Store m;frames(m,true);save(m,argv[2]);}
        else if(mode=="read"&&argc==3){auto m=load(argv[2]);frames(m,false);}
        else if(mode=="rewrite"&&argc==4){auto m=load(argv[2]);save(m,argv[3]);}
        else if(mode=="seed"&&argc==3){Store m;scope(m,1).add(1,{"A","book","B"});scope(m,1).add(3,{"A","book","C"});scope(m,2).add(1,{"A","book","D"});save(m,argv[2]);}
        else if(mode=="revise"&&argc==4){auto m=load(argv[2]);m.at(1)->retract(3,5);m.at(1)->add(6,{"A","book","E"});save(m,argv[3]);}
        else if(mode=="inspect"&&argc==3){
            auto m=load(argv[2]);Frame q{"A","book","?"};
            check(m.at(1)->answer(q,4)==Result{"C",3},"old history");
            check(m.at(1)->answer(q,5)==Result{"B",1},"retracted");
            check(m.at(1)->answer(q,7)==Result{"E",6},"new fact");
            check(m.at(2)->answer(q,7)==Result{"D",1},"other scope");
            check(!m.at(1)->verify(q,7,{"C",3}),"old proof");
            check(m.at(1)->verify(q,7,{"E",6}),"new proof");
            std::cerr<<"restart_revision_controls=6 PASS\n";
        }else throw std::runtime_error("arguments");
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

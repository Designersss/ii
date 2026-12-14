#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
using U=uint32_t; using B=uint8_t; using Bytes=std::vector<B>; using Key=std::pair<U,U>; using Val=std::vector<std::pair<U,B>>;
using Rows=std::map<Key,Val>; using Clock=std::chrono::steady_clock;
void req(bool b,const char* m){if(!b)throw std::runtime_error(m);}
void put(Bytes& a,U x){while(x>=128){a.push_back(B((x&127)|128));x>>=7;}a.push_back(B(x));}
U get(const Bytes& a,size_t& i){uint64_t x=0;for(unsigned s=0;s<35;s+=7){req(i<a.size(),"truncated");B b=a[i++];x|=uint64_t(b&127)<<s;if(b<128){req(x<=UINT32_MAX,"overflow");return U(x);}}throw std::runtime_error("varint");}
void write_word(Bytes& a,U x){for(int i=0;i<4;i++)a.push_back(B(x>>(8*i)));}
U word(const Bytes& a,size_t i){req(i+4<=a.size(),"word");return U(a[i])|(U(a[i+1])<<8)|(U(a[i+2])<<16)|(U(a[i+3])<<24);}
const std::string meta="source=q-maze/wikidatatools;commit=7d61c432ab14f78faad67be10ec2df175c2476f4;blob=322f559a20adc5de01a1457c3944966ecfdeb323;projection=P31,P279,P361,P527;mask=source-file;Wikidata CC0;synthetic copies marked separately in header";
struct Store{
 Bytes a; U mode=0,n=0; size_t base=0;
 Store(Bytes b):a(std::move(b)){mode=word(a,0);n=word(a,4);base=12+word(a,8);req(base<=a.size(),"header");}
 static Store build(const Rows& rows,U mode,U copies){Bytes a;write_word(a,mode);write_word(a,0);const auto m=meta+";copies="+std::to_string(copies);write_word(a,U(m.size()));a.insert(a.end(),m.begin(),m.end());Bytes idx,data;U n=0;
 if(!mode){for(const auto& [k,vs]:rows)for(auto [o,b]:vs){write_word(idx,k.first);write_word(idx,k.second);write_word(idx,o);idx.push_back(b);++n;}}
 else{auto it=rows.begin();while(it!=rows.end()){U p=it->first.first;auto end=rows.upper_bound({p,UINT32_MAX});U block=mode; // adaptive: cap scanning at 8, choose per-property smallest serialized candidate
 if(mode==99){size_t best=SIZE_MAX;for(U candidate:{1u,2u,4u,8u}){size_t cost=0;auto q=it;while(q!=end){cost+=12;U old=q->first.second;for(U j=0;j<candidate&&q!=end;++j,++q){Bytes tmp;put(tmp,q->first.second-old);old=q->first.second;put(tmp,U(q->second.size()));U prev=0;for(auto [o,b]:q->second){put(tmp,o-prev);prev=o;tmp.push_back(b);}cost+=tmp.size();}}if(cost<best){best=cost;block=candidate;}}}
 while(it!=end){U old=it->first.second;write_word(idx,p);write_word(idx,old);write_word(idx,U(data.size()));++n;for(U j=0;j<block&&it!=end;++j,++it){put(data,it->first.second-old);old=it->first.second;put(data,U(it->second.size()));U prev=0;for(auto [o,b]:it->second){put(data,o-prev);prev=o;data.push_back(b);}}}}}
 for(int i=0;i<4;i++){a[4+i]=B(n>>(8*i));}
 a.insert(a.end(),idx.begin(),idx.end());a.insert(a.end(),data.begin(),data.end());return Store(std::move(a));}
 Key key(U i)const{size_t j=base+size_t(i)*(mode?12:13);return {word(a,j),word(a,j+4)};}
 U lower(Key k,bool upper)const{U lo=0,hi=n;while(lo<hi){U mid=lo+(hi-lo)/2;auto v=key(mid);if(v<k||(upper&&v==k))lo=mid+1;else hi=mid;}return lo;}
 Val query(Key k)const{Val out;if(!mode){for(U i=lower(k,false);i<n&&key(i)==k;++i){size_t j=base+size_t(i)*13;out.emplace_back(word(a,j+8),a[j+12]);}return out;}
 U i=lower(k,true);if(!i||key(--i).first!=k.first)return out;U s=key(i).second;size_t d=base+size_t(n)*12,pos=d+word(a,base+size_t(i)*12+8),end=i+1<n?d+word(a,base+size_t(i+1)*12+8):a.size();req(pos<=end&&end<=a.size(),"offset");while(pos<end){s+=get(a,pos);U count=get(a,pos),o=0;for(U j=0;j<count;++j){o+=get(a,pos);req(pos<end,"mask");B b=a[pos++];if(s==k.second)out.emplace_back(o,b);}if(s>=k.second)return out;}return out;}
};
Rows load(U copies){std::ifstream f("sample.tsv");req(bool(f),"input file");std::string s,p,o;Rows rows;std::vector<std::tuple<U,U,U>> source;std::set<U> ids;while(f>>s>>p>>o){U a=U(std::stoul(s.substr(1))),b=U(std::stoul(p.substr(1))),c=U(std::stoul(o.substr(1)));source.emplace_back(b,a,c);ids.insert(a);ids.insert(c);}std::map<U,U> code;for(U id:ids)code.emplace(id,U(code.size()+1));for(auto [b,a,c]:source)for(U i=0;i<copies;i++){uint64_t x=copies==1?a:uint64_t(code.at(a))+uint64_t(i)*ids.size(),y=copies==1?c:uint64_t(code.at(c))+uint64_t(i)*ids.size();req(x<UINT32_MAX&&y<UINT32_MAX,"copy range");rows[{b,U(x)}].emplace_back(U(y),1);}for(auto& [k,v]:rows){std::sort(v.begin(),v.end());v.erase(std::unique(v.begin(),v.end()),v.end());}return rows;}
int main(int argc,char** argv){try{U copies=argc>1?U(std::stoul(argv[1])):1;U mode=argc>2?U(std::stoul(argv[2])):99;auto rows=load(copies);size_t facts=0;std::vector<Key> keys;for(auto& [k,v]:rows){facts+=v.size();keys.push_back(k);}auto t=Clock::now();auto store=Store::build(rows,mode,copies);auto build=std::chrono::duration<double,std::milli>(Clock::now()-t).count();std::ofstream f("snapshot.bin",std::ios::binary);f.write(reinterpret_cast<const char*>(store.a.data()),store.a.size());f.close();std::ifstream in("snapshot.bin",std::ios::binary);Bytes disk((std::istreambuf_iterator<char>(in)),{});Store reopened(std::move(disk));req(reopened.a==store.a,"file");for(auto& [k,v]:rows)req(reopened.query(k)==v,"roundtrip group");std::mt19937 rng(70663);std::vector<Key> queries;for(int i=0;i<20000;++i){Key k=keys[rng()%keys.size()];if(i%2)k.second=UINT32_MAX;queries.push_back(k);}std::vector<long long> lat;uint64_t sum=0;for(auto k:queries){auto start=Clock::now();auto got=reopened.query(k);lat.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());auto it=rows.find(k);req(got==(it==rows.end()?Val{}:it->second),"query");sum+=got.size();}std::sort(lat.begin(),lat.end());std::array<double,5> batch{};for(auto& ms:batch){uint64_t check=0;auto start=Clock::now();for(auto k:queries)check+=reopened.query(k).size();ms=std::chrono::duration<double,std::milli>(Clock::now()-start).count();req(check==sum,"batch");}std::sort(batch.begin(),batch.end());std::cout<<"copies="<<copies<<" mode="<<mode<<" facts="<<facts<<" groups="<<rows.size()<<" bytes="<<reopened.a.size()<<" build_ms="<<build<<" batch_ms="<<batch[2]<<" p50_ns="<<lat[10000]<<" p95_ns="<<lat[19000]<<" p99_ns="<<lat[19800]<<" checks=20000 checksum="<<sum<<" PASS\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}

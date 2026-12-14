#define main historical_main
#include "core.cpp"
#undef main
int main(){try{
 size_t n;req(bool(cin>>n),"count");for(size_t k=0;k<n;++k){string name;cin>>name;ObsList train(22),val(8);for(auto&[x,y]:train)cin>>x>>y;for(auto&[x,y]:val)cin>>x>>y;req(bool(cin),"input");Core core;auto start=C::now();auto r=core.learn(name,train,val,false);auto ns=chrono::duration_cast<chrono::nanoseconds>(C::now()-start).count();core.save("native.snapshot");cout<<name<<' '<<ns<<' '<<filesystem::file_size("native.snapshot")<<' '<<r.status;for(int j=0;j<64;++j){I x;req(bool(cin>>x),"test input");auto s=C::now();auto y=r.id?core.recall(name,x):optional<I>{};cout<<' '<<(y?to_string(*y):"NA")<<' '<<chrono::duration_cast<chrono::nanoseconds>(C::now()-s).count();}cout<<'\n';}filesystem::remove("native.snapshot");return 0;
}catch(const exception&e){cerr<<e.what()<<'\n';return 1;}}

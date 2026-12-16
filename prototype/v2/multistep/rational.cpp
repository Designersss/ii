#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <numeric>
#include <stdexcept>
#include <cstdint>
using I=__int128_t;
constexpr I B=1000000000000LL;
struct Invalid{};struct Limit{};struct Unresolved{};
void require(bool v){if(!v)throw Invalid{};}
I abs128(I n){return n<0?-n:n;}
I gcd(I a,I b){a=abs128(a);b=abs128(b);while(b){I c=a%b;a=b;b=c;}return a;}
struct V{I n,d;bool boolean=false;};
V rat(I n,I d){if(!d)throw Unresolved{};if(d<0){d=-d;n=-n;}I g=gcd(n,d);n/=g;d/=g;if(abs128(n)>B||d>B)throw Unresolved{};return {n,d,false};}
std::string repr(V v){if(v.boolean)return v.n?"true":"false";return std::to_string(int64_t(v.n))+"/"+std::to_string(int64_t(v.d));}
std::string run(const std::string& line){
 try{
 require(line.size()<=8192);std::istringstream in(line);unsigned count,budget;
 require(bool(in>>count>>budget)&&count>0&&count<=32&&budget<=1000);
 std::vector<V> r;std::vector<std::string> trace;
 for(unsigned i=0;i<count;++i){
  if(!budget)throw Limit{};
  --budget;
  std::string op;require(bool(in>>op));V v{};
  if(op=="literal"){int64_t n,d;require(bool(in>>n>>d));v=rat(n,d);}
  else{
   unsigned a,b;require(bool(in>>a>>b)&&a<i&&b<i);
   V x=r[a],y=r[b];require(!x.boolean&&!y.boolean);
   if(op=="add")v=rat(x.n*y.d+y.n*x.d,x.d*y.d);
   else if(op=="subtract")v=rat(x.n*y.d-y.n*x.d,x.d*y.d);
   else if(op=="multiply")v=rat(x.n*y.n,x.d*y.d);
   else if(op=="divide")v=rat(x.n*y.d,x.d*y.n);
   else if(op=="greater")v={x.n*y.d>y.n*x.d,1,true};
   else throw Invalid{};
  }
  r.push_back(v);trace.push_back(repr(v));
 }
 std::string extra;require(!(in>>extra));
 std::string out="bound_result";for(auto& t:trace)out+="\t"+t;return out;
 }catch(Invalid&){return "invalid";}catch(Limit&){return "budget";}catch(Unresolved&){return "unresolved";}
}
int main(){std::string line;while(std::getline(std::cin,line)&&line!="exit")std::cout<<run(line)<<'\n';}

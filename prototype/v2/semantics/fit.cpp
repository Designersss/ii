#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
struct Row{uint16_t y;std::vector<uint16_t> f;};
constexpr unsigned H=32768;
int main(int argc,char** argv){
 try{
 if(argc!=5)throw std::runtime_error("fit INPUT CLASSES OUTPUT EPOCHS");
 int C=std::stoi(argv[2]),epochs=std::stoi(argv[4]);if(C<2||C>64||epochs<1||epochs>12)throw std::runtime_error("bounds");
 std::ifstream in(argv[1],std::ios::binary);if(!in)throw std::runtime_error("input");
 std::vector<Row> rows;
 uint16_t y,n;
 while(in.read(reinterpret_cast<char*>(&y),2)){
  if(!in.read(reinterpret_cast<char*>(&n),2)||!n||n>128||y>=C)throw std::runtime_error("row");
  Row r{y,std::vector<uint16_t>(n)};
  if(!in.read(reinterpret_cast<char*>(r.f.data()),2*n))throw std::runtime_error("features");
  for(auto a:r.f)if(a>=H)throw std::runtime_error("feature");
  rows.push_back(std::move(r));
 }
 if(!in.eof()||rows.empty())throw std::runtime_error("data");
 std::vector<float> w(H*C),acc(H*C,.1f),z(C);
 std::vector<size_t> ix(rows.size());std::iota(ix.begin(),ix.end(),0);
 std::mt19937 rng(2026121521u);
 for(int e=0;e<epochs;++e){
  std::shuffle(ix.begin(),ix.end(),rng);double loss=0;size_t correct=0;
  for(auto i:ix){
   auto& r=rows[i];std::fill(z.begin(),z.end(),0);float scale=1/std::sqrt(float(r.f.size()));
   for(auto f:r.f)for(int c=0;c<C;++c)z[c]+=w[f*C+c]*scale;
   correct+=int(std::max_element(z.begin(),z.end())-z.begin())==r.y;
   float m=*std::max_element(z.begin(),z.end()),sum=0;for(auto& x:z){x=std::exp(x-m);sum+=x;}
   for(auto& x:z)x/=sum;
   loss-=std::log(std::max(1e-20f,z[r.y]));z[r.y]-=1;
   for(auto f:r.f)for(int c=0;c<C;++c){auto k=f*C+c;float g=z[c]*scale;acc[k]+=g*g;w[k]-=.12f*g/std::sqrt(acc[k]);}
  }
  std::cout<<"classes="<<C<<" epoch="<<e+1<<" rows="<<rows.size()<<" loss="<<loss/rows.size()<<" train_acc="<<double(correct)/rows.size()<<std::endl;
 }
 std::ofstream out(argv[3],std::ios::binary);out.write(reinterpret_cast<const char*>(w.data()),w.size()*sizeof(float));if(!out)throw std::runtime_error("output");
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}

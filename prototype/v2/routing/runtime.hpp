#pragma once
#include <memory>
#include <fstream>
#include <iterator>
#include <cstdint>
extern "C" {
 void* ii_policy_load(const uint8_t*,size_t);
 uint32_t ii_policy_choose(const void*,uint32_t,uint64_t,uint64_t);
 void ii_policy_free(void*);
}
namespace hybrid {
using Handle=std::unique_ptr<void,decltype(&ii_policy_free)>;
inline Handle load(const char* path){
 std::ifstream in(path,std::ios::binary|std::ios::ate);
 req(bool(in),"policy open");
 auto size=in.tellg();req(size>0&&size<=65536,"policy size");in.seekg(0);
 std::string bytes(static_cast<size_t>(size),'\0');
 req(bool(in.read(bytes.data(),static_cast<std::streamsize>(size))),"policy read");
 Handle p(ii_policy_load(reinterpret_cast<const uint8_t*>(bytes.data()),bytes.size()),ii_policy_free);
 req(bool(p),"policy invalid");return p;
}
inline bool learned(const void* p,U property,size_t f,size_t b){
 return ii_policy_choose(p,property,f,b)==1;
}
inline bool reverse(const void*,U,size_t,size_t){return true;}
}

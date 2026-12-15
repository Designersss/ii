#include "compose_frozen.hpp"
int main(){std::string line;size_t n=0,parsed=0;while(std::getline(std::cin,line)){++n;auto d=compose(line,{{1,5},{}},2);parsed+=d.status==Status::Parsed;}std::cout<<"previous_r09_2 lines="<<n<<" parsed="<<parsed<<"\n";return parsed?1:0;}

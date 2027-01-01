#include "Vtile.h"
#include <iostream>
int main(){
 Vtile d;
 uint64_t v[17],line=0;
 while(std::cin>>v[0]){
   ++line;
   for(int i=1;i<17;i++) if(!(std::cin>>v[i]))return 2;
   d.rst=v[0];d.pause=v[1];d.cmd_valid=v[2];d.in_valid=v[3];d.out_ready=v[4];
   d.m1=v[5];d.n1=v[6];d.k1=v[7];d.mode=v[8];d.shift=v[9];d.a=v[10];d.b=v[11];
   d.clk=0;d.eval();
   uint64_t got[]={d.cmd_ready,d.in_ready,d.out_valid,d.last,d.data};
   for(int i=0;i<4+v[14];i++)if(got[i]!=v[12+i]){
      std::cerr<<"row "<<line<<" field "<<i<<" expected "<<v[12+i]<<" got "<<got[i]<<"\n";return 1;
   }
   d.clk=1;d.eval();
 }
 if(!line||!std::cin.eof())return 3;
 std::cout<<"PASS N="<<SIZE<<" rows="<<line<<"\n";
}

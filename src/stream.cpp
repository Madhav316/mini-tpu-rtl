#include "Vtile.h"
#include <iostream>
Vtile d;
void tick(){d.clk=1;d.eval();d.clk=0;d.eval();}
int main(){
 d.rst=1;tick();d.rst=0;d.pause=0;d.out_ready=1;d.eval();
 int m,n,k,mode,shift;
 while(std::cin>>m>>n>>k>>mode>>shift){
   if(!d.cmd_ready)return 1;
   d.m1=m-1;d.n1=n-1;d.k1=k-1;d.mode=mode;d.shift=shift;
   d.cmd_valid=1;tick();d.cmd_valid=0;d.in_valid=1;
   for(int i=0;i<k;i++){
     if(!d.in_ready || !(std::cin>>d.a>>d.b)) return 2;
     tick();
   }
   d.in_valid=0;
   for(int i=0;i<k+15;i++) tick();
   for(int i=0;i<64;i++){
     if(!d.out_valid||d.last!=(i==63))return 3;
     std::cout<<int32_t(d.data)<<" ";
     tick();
   }
   std::cout<<"\n";
 }
}

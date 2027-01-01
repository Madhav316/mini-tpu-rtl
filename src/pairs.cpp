#include "Vmac.h"
#include <cstdio>
#include <cstdint>
int main(){
 Vmac u;
 int count=0;
 for(int a=-128;a<=127;a++)for(int b=-128;b<=127;b++)
 for(uint32_t c:{0u,0x7fffffffu,0x80000000u,0xffffffffu}){
   u.a=a&255;u.b=b&255;u.acc=c;u.eval();
   if(u.next_sum!=c+uint32_t(a*b))return 1;
   count++;
 }
 printf("PASS 65536 operand pairs x 4 seeds = %d MAC checks\n",count);
}

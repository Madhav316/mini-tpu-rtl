#include "Vtile.h"
#include <random>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <algorithm>
constexpr int D=SIZE;
Vtile dut;
std::mt19937 rng(817);
long long cases=0,words=0,holds=0,aborts=0;
int phase,m,n,k,mode,sh;
void check(bool ok){
 if(!ok){fprintf(stderr,"FAIL N=%d shape=%d,%d,%d op=%d shift=%d cycle=%d\n",D,m,n,k,mode,sh,phase);exit(1);}
}
void tick(){
 dut.clk=1; dut.eval(); dut.clk=0; dut.eval();
}
void reset(){
 dut.rst=1;dut.eval();check(!dut.cmd_ready&&!dut.in_ready&&!dut.out_valid);
 tick();dut.rst=0;dut.pause=0;dut.eval();check(dut.cmd_ready);
}
void test(int cut=-1,int extreme=0){
 int ref[D][D]={};
 uint64_t a[64]={},b[64]={};
 for(int p=0;p<k;p++){
   int x[D],y[D];
   for(int i=0;i<D;i++){
     x[i]=extreme?-128:int(rng()%256)-128;
     y[i]=extreme?(extreme>0?-128:127):int(rng()%256)-128;
     a[p]|=uint64_t(x[i]&255)<<(8*i);
     b[p]|=uint64_t(y[i]&255)<<(8*i);
   }
   for(int i=0;i<m;i++)for(int j=0;j<n;j++)ref[i][j]+=x[i]*y[j];
 }
 dut.m1=m-1;dut.n1=n-1;dut.k1=k-1;dut.mode=mode;dut.shift=sh;
 int first=k+2+k+2*D-2;
 int limit=first+D*D;
 for(phase=0;phase<limit;){
   if(phase==cut){reset();aborts++;return;}
   bool load=phase>0&&phase<=k,send=phase>=first;
   unsigned r=cut>=0?0xff:rng();
   dut.pause=(r&7)==0;
   dut.cmd_valid=(r&24)!=0;
   dut.in_valid=(r&96)!=0;
   dut.out_ready=(r&384)!=0;
   if(load){dut.a=a[phase-1];dut.b=b[phase-1];}
   else {dut.a=0;dut.b=0;}
   dut.eval();
   check(dut.cmd_ready==(!phase&&!dut.pause));
   check(dut.in_ready==(load&&!dut.pause));
   check(dut.out_valid==send);
   check(dut.last==(phase==limit-1));
   if(send){
     int q=phase-first;
     int64_t z=ref[q/D][q%D];
     if(mode&1) z=std::max<int64_t>(0,z);
     if(mode&2){
       int64_t div=1LL<<sh;
       z=(z+(z<0?-1:1)*(div/2))/div;
       z=std::clamp<int64_t>(z,-128,127);
     }
     check(dut.data==uint32_t(z));
   }
   bool go=send?dut.out_ready:(!dut.pause&&(phase==0?dut.cmd_valid:load?dut.in_valid:true));
   tick();
   if(go){words+=send;phase++;}else holds++;
   if(phase>0){dut.mode=3-mode;dut.shift=31-sh;dut.m1=0;dut.n1=0;dut.k1=0;}
 }
 dut.pause=0;dut.eval();check(dut.cmd_ready&&!dut.out_valid);
 cases++;
}
int main(){
 reset();
 m=n=D;k=64;mode=sh=0;
 int bound=2*k+2*D+D*D;
 for(int c=0;c<bound;c++)test(c);
 words=0;
 test(-1,1);test(-1,-1);
 for(m=1;m<=D;m++)for(n=1;n<=D;n++)for(k=1;k<=64;k++)
 for(mode=0;mode<4;mode++)for(sh=0;sh<32;sh++)test();
 printf("PASS N=%d configuration_bins=%lld extrema=2 words=%lld holds=%lld aborts=%lld\n",D,cases-2,words,holds,aborts);
}

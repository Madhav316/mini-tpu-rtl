#include "Vburst_plan.h"
#include <cassert>
#include <cstdio>

int main(){
    Vburst_plan p;
    int bins=0;
    for(int offset=0;offset<4096;offset+=8){
        for(int length=1;length<=128;length++){
            p.src=offset; p.dst=0x4000+offset;
            p.read_beats=p.write_beats=length;
            p.eval();
            int expected=0;
            while(expected<length && expected<16 &&
                  (offset+8*expected)/4096==offset/4096) expected++;
            assert(p.legal && p.read_count==expected && p.write_count==expected);
            bins++;
        }
    }
    auto check=[&](unsigned a,unsigned b,int n,int m,bool ok){
        p.src=a;p.dst=b;p.read_beats=n;p.write_beats=m;p.eval();
        assert(p.legal==ok);
    };
    for(int reverse=0;reverse<2;reverse++){
        auto both=[&](unsigned a,unsigned b,int n,int m,bool ok){
            if(reverse) check(b,a,m,n,ok); else check(a,b,n,m,ok);
        };
        both(0xfffffff8,0,1,1,true);
        both(0xfffffff8,0,2,1,false);
        both(0,8,1,1,true);
        both(0,8,2,1,false);
        both(0,0,1,1,false);
        both(1,16,1,1,false);
        both(0,16,0,1,false);
    }
    check(4088,8192,128,8,true);
    assert(p.read_count==1 && p.write_count==8);
    std::printf("PASS page_length_bins=%d directed=15\n",bins);
}

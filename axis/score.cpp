#include "Vaxis_tile.h"
#include <iostream>
#include <cstdlib>
#include <cstdint>
int main(){
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    Vaxis_tile d;
    uint64_t rst,valid,input,last,ready,exp_ready,exp_valid,output,tail,err;
    uint64_t cycles=0,stall=0,packets=0,errors=0,resets=0;
    uint64_t old_input=0,old_output=0;
    bool old_last=false,old_tail=false,rx=false,tx=false;
    auto check=[&](bool condition,const char* msg){
        if(!condition){
            std::cerr<<"N="<<SIZE<<" cycle="<<cycles<<" "<<msg
                     <<" expected="<<output<<" got="<<d.m_axis_tdata<<"\n";
            std::exit(1);
        }
    };
    while(std::cin>>rst){
        if(rst==2) break; // Explicit end marker catches short vector streams.
        if(!(std::cin>>valid>>input>>last>>ready>>exp_ready>>exp_valid>>output>>tail>>err)) return 2;
        ++cycles;
        d.clk=0; d.rst=rst; d.s_axis_tvalid=valid; d.s_axis_tlast=last;
        d.s_axis_tdata=input; d.m_axis_tready=ready; d.eval();
        check(d.s_axis_tready==exp_ready,"request ready");
        check(d.m_axis_tvalid==exp_valid,"response valid");
        check(d.m_axis_tlast==tail,"response TLAST");
        if(!rst) check(d.frame_error==err,"error pulse");
        if(exp_valid) check(d.m_axis_tdata==output,"response data");
        if(rx&&!rst) check(valid&&input==old_input&&last==old_last,"source stability");
        if(tx&&!rst) check(d.m_axis_tvalid&&d.m_axis_tdata==old_output&&
                            d.m_axis_tlast==old_tail,"response stability");
        rx=!rst&&valid&&!d.s_axis_tready;
        tx=!rst&&d.m_axis_tvalid&&!ready;
        old_input=input; old_last=last; old_output=d.m_axis_tdata; old_tail=d.m_axis_tlast;
        stall+=tx; packets+=tail&&ready; errors+=err; resets+=rst;
        d.clk=1; d.eval();
    }
    check(rst==2 && cycles>0 && stall>0 && errors>0,"incomplete stimulus");
    std::cout<<"PASS N="<<SIZE<<" cycles="<<cycles<<" packets="<<packets
             <<" output_waits="<<stall<<" errors="<<errors<<" resets="<<resets<<"\n";
}

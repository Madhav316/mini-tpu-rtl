#include "Vcontrol.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>

Vcontrol d;
int cycles=0, writes=0, reads=0, jobs=0;
#define CHECK(x) do { if(!(x)){std::fprintf(stderr,"cycle %d failed %s\n",cycles,#x); std::exit(1);} } while(0)
void tick(){
    d.eval();
    if(d.job_valid && d.job_ready) jobs++;
    d.clk=1; d.eval(); d.clk=0; d.eval(); cycles++;
}
void reset(){
    d.rst=1; d.eval();
    CHECK(!d.s_awready&&!d.s_wready&&!d.s_bvalid&&!d.s_arready&&!d.s_rvalid&&!d.job_valid);
    tick(); d.rst=0; d.eval();
    CHECK(d.s_awready && d.s_wready && d.s_arready && !d.s_rvalid && !d.s_bvalid && !d.job_valid);
}
void send(int addr,uint32_t data,int strb,int order){
    CHECK(d.s_awready && d.s_wready && !d.s_bvalid);
    d.s_awaddr=addr; d.s_wdata=data; d.s_wstrb=strb;
    d.s_awvalid=order!=2; d.s_wvalid=order!=1;
    tick();
    if(order){
        d.s_awvalid=d.s_wvalid=0;
        if(order==1) d.s_awaddr=255;
        else {d.s_wdata=~data; d.s_wstrb=0;}
        for(int i=0;i<3;i++){
            CHECK(!d.s_bvalid && d.s_awready==(order==2) && d.s_wready==(order==1));
            tick();
        }
        d.s_awvalid=order==2; d.s_wvalid=order==1; tick();
    }
    d.s_awvalid=d.s_wvalid=0; d.s_awaddr=255; d.s_wdata=~data; d.s_wstrb=0;
    CHECK(!d.s_bvalid && !d.s_awready && !d.s_wready);
}
void response(int code){
    for(int i=0;i<5;i++){
        CHECK(d.s_bvalid && d.s_bresp==code && !d.s_awready && !d.s_wready);
        tick();
    }
    d.s_bready=1; tick(); d.s_bready=0;
    CHECK(!d.s_bvalid); writes++;
}
void wr(int addr,uint32_t data,int st=15,int order=0,int code=0){
    send(addr,data,st,order); tick(); response(code);
}
void rd(int addr,uint32_t expected,int code=0){
    CHECK(d.s_arready);
    d.s_araddr=addr; d.s_arvalid=1; tick(); d.s_arvalid=0; d.s_araddr=255;
    for(int i=0;i<4;i++){
        CHECK(d.s_rvalid && d.s_rdata==expected && d.s_rresp==code && !d.s_arready);
        tick();
    }
    d.s_rready=1; tick(); d.s_rready=0;
    CHECK(!d.s_rvalid); reads++;
}
void accept(){
    CHECK(d.job_valid); d.job_ready=1; tick(); d.job_ready=0;
    CHECK(!d.job_valid);
}
int main(){
    reset();
    std::mt19937 rng(316);
    for(int addr:{8,12,16}){
        uint32_t expected=0;
        for(int order=0;order<3;order++)for(int mask=0;mask<16;mask++){
            uint32_t x=rng();
            for(int byte=0;byte<4;byte++)if(mask&(1<<byte)){
                uint32_t m=255u<<(8*byte);
                expected=(expected&~m)|(x&m);
            }
            wr(addr,x,mask,order); rd(addr,expected);
        }
    }
    reset();
    wr(3,1,15,2,2); rd(255,0,2); rd(4,0);
    wr(0,1,0); rd(4,0);
    wr(0,2,15,0,2); rd(4,4);
    wr(4,4,2); rd(4,4); wr(4,4); rd(4,0);
    wr(8,7); wr(0,1,1,1,2); rd(4,4);
    wr(8,0x1000); wr(12,0x2000);
    wr(16,1<<19); wr(0,1,15,2,2);
    if(SIZE==4){ wr(16,4); wr(0,1,15,0,2); wr(16,32); wr(0,1,15,0,2); }
    uint32_t cmd=0x7ffc0u+(SIZE-1)*9;
    wr(16,cmd); wr(0,1,1,2); rd(4,1);
    wr(8,0x3000); wr(12,0x4000); wr(16,0);
    wr(0,1,15,0,2); rd(4,5);
    CHECK(d.job_valid && d.job_src==0x1000 && d.job_dst==0x2000 &&
          d.job_header==((1ULL<<56)|cmd));
    accept(); wr(4,4); rd(4,1);
    wr(0,1,1,1,2); rd(4,5);
    // Read at W1C commit sees the old status, even while completion arrives.
    send(4,6,1,0); d.s_araddr=4; d.s_arvalid=1; d.job_done=1;
    tick(); d.job_done=0; d.s_arvalid=0; response(0);
    CHECK(d.s_rvalid && d.s_rdata==5 && !d.s_rresp);
    d.s_rready=1; tick(); d.s_rready=0;
    rd(4,2); wr(4,2); rd(4,0);
    wr(0,1); accept(); d.job_error=d.job_done=1; tick();
    d.job_error=d.job_done=0; rd(4,4);
    // Reset discards incomplete writes, pending responses and descriptors.
    d.s_awvalid=1; tick(); d.s_awvalid=0; reset();
    d.s_wvalid=1; tick(); d.s_wvalid=0; reset();
    send(0,1,1,0); d.s_arvalid=1; tick(); d.s_arvalid=0;
    CHECK(d.job_valid && d.s_bvalid && d.s_rvalid); reset();
    wr(0,1); accept(); reset(); d.job_done=1; tick(); d.job_done=0;
    rd(4,0); rd(8,0); rd(12,0); rd(16,0);
    CHECK(jobs==3);
    std::printf("PASS N=%d strobe_order_bins=144 writes=%d reads=%d jobs=%d cycles=%d\n",
                SIZE,writes,reads,jobs,cycles);
}

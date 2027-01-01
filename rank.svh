wire invariant = state==IDLE || state==SEND ||
 (state==LOAD && addr<=kr) || (state==PRIME && addr==0) ||
 (state==RUN && t<=kr+2*N-2 && addr==6'(t+1));
wire [8:0] rank = state==IDLE ? 0 :
 state==LOAD ? 2*kr+2*N+1+N*N-addr :
 state==PRIME ? kr+2*N+N*N :
 state==RUN ? kr+2*N-1+N*N-t : N*N-idx;
wire service = state==LOAD ? !pause && in_valid :
               state==SEND ? out_ready : !pause;
reg pre_inv,pre_reset,pre_busy,pre_service,pre_accept;
reg [8:0] old_rank,initial_rank;
always @(posedge clk) begin
 pre_inv<=invariant;
 pre_reset<=rst;
 pre_busy<=state!=IDLE;
 pre_service<=service;
 pre_accept<=cmd_ready && cmd_valid;
 old_rank<=rank;
 initial_rank<=2*k1+2*N+1+N*N;
end
always @* begin
 if(pre_reset) assert(invariant && state==IDLE);
 if(pre_inv && !pre_reset) begin
   assert(invariant);
   if(pre_busy) assert(rank==old_rank-pre_service);
   else assert(rank==(pre_accept?initial_rank:0));
 end
 if(invariant) assert((rank==0)==(state==IDLE));
end

always @* begin
 assert(cmd_ready == (!pause && !rst && state==IDLE));
 assert(in_ready == (!pause && !rst && state==LOAD));
 assert(out_valid == (!rst && state==SEND));
 assert(last == (!rst && state==SEND && idx==N*N-1));
 assert(clear == (rst || (state==IDLE && !pause && cmd_valid)));
 assert(advance == (!rst && !pause && state==RUN));
end
always @(posedge clk) begin
 if(!$past(clear)) assert({mr,nr,kr,op,sh}==$past({mr,nr,kr,op,sh}));
 if(!$past(rst) && $past(state==RUN && !pause)) begin
   assert((state==SEND)==($past(t)==$past(kr)+2*N-2));
 end
 if(!$past(rst) && $past(state==SEND && !out_ready))
   assert(state==SEND && idx==$past(idx));
end

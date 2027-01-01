always @(posedge clk) begin
 if($past(rst)) assert(state==IDLE);
 if(!$past(rst)) begin
   if($past(state==IDLE)) begin
     if($past(cmd_valid && cmd_ready)) begin
       assert(state==LOAD && addr==0);
       assert({mr,nr,kr,op,sh}==$past({m1,n1,k1,mode,shift}));
     end else assert(state==IDLE);
   end
   if($past(state==LOAD)) begin
     if(!$past(in_valid && in_ready)) assert(state==LOAD && addr==$past(addr));
     else if($past(addr==kr)) assert(state==PRIME && addr==0);
     else assert(state==LOAD && addr==$past(addr)+1'b1);
   end
   if($past(state==PRIME)) begin
     if($past(pause)) assert(state==PRIME && addr==$past(addr));
     else assert(state==RUN && t==0 && addr==1);
   end
   if($past(state==RUN)) begin
     if($past(pause)) assert(state==RUN && t==$past(t) && addr==$past(addr));
     else if($past(t==7'(kr)+7'(2*N-2))) assert(state==SEND && idx==0);
     else assert(state==RUN && t==$past(t)+1'b1 && addr==$past(addr)+1'b1);
   end
   if($past(state==SEND)) begin
     if(!$past(out_ready)) assert(state==SEND && idx==$past(idx));
     else if($past(&idx)) assert(state==IDLE);
     else assert(state==SEND && idx==$past(idx)+1'b1);
   end
 end
end

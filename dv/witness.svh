// Reach stalled SEND, abort it, then consume a fresh command through last.
(* keep *) reg [2:0] milestone;
always @(posedge clk) begin
 if (rst) milestone <= (milestone==1 && state==SEND) ? 2 : 0;
 else case(milestone)
   0: if (out_valid && !out_ready) milestone <= 1;
   1: if (out_ready) milestone <= 0;
   2: if (cmd_ready && cmd_valid) milestone <= 3;
   3: if (state==RUN && pause) milestone <= 4;
   4: if (out_valid && last && out_ready && pause) milestone <= 5;
 endcase
end

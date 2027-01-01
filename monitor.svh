assert property (@(posedge clk) rst |=> state==IDLE);
assert property (@(posedge clk) rst |-> !(cmd_ready||in_ready||out_valid||last));
assert property (@(posedge clk) out_valid && !out_ready |=>
                 rst || (out_valid && $stable({last,data})));
assert property (@(posedge clk) !rst && cmd_valid && !cmd_ready |=>
                 rst || (cmd_valid && $stable({m1,n1,k1,mode,shift})));
assert property (@(posedge clk) !rst && in_valid && !in_ready |=>
                 rst || (in_valid && $stable({a,b})));
assert property (@(posedge clk) !rst && state==RUN |->
                 t<=kr+2*N-2 && addr==6'(t+1));
assert property (@(posedge clk) !rst && state==LOAD |-> addr<=kr);
assert property (@(posedge clk) out_valid && last && out_ready |=> state==IDLE);
for(genvar g=0;g<N*N;g++) begin
 wire signed [31:0] probe=sums[g];
 reg [31:0] previous;
 always @(posedge clk) previous<=probe;
 assert property (@(posedge clk) clear |=> probe==0);
 assert property (@(posedge clk) !clear && !advance |=> probe==previous);
 assert property (@(posedge clk) out_valid |-> probe>=-1040384 && probe<=1048576);
end

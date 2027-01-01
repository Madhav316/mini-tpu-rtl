// Insert inside rows[i]. Each delay must store its own preceding stage.
always @* begin
 assert(da[0]==((i<=mr && t<=kr) ? qa[8*i+:8] : 8'd0));
 assert(db[0]==((i<=nr && t<=kr) ? qb[8*i+:8] : 8'd0));
 assert(x[i][0]==da[i] && y[0][i]==db[i]);
end
for(genvar dref=1;dref<=i;dref=dref+1) begin: delay_check
 reg [15:0] expected;
 always @(posedge clk)
  expected <= discard ? 0 : step_run ? {da[dref-1],db[dref-1]} :
                                       {da[dref],db[dref]};
 always @* assert({da[dref],db[dref]}==expected);
end

// In the PE scope, abstract the MAC result *only*. Its connection is
// checked in assemble.py, its signed operation by mac_check.
(* anyseq *) wire [31:0] arbitrary_mac;
wire [47:0] observed = {x[i][j+1],y[i+1][j],sums[i*N+j]};
reg [47:0] expected_cell;
always @(posedge clk)
 expected_cell <= discard ? 0 : step_run ?
                  {x[i][j],y[i][j],arbitrary_mac} : observed;
always @* begin
 assert(observed==expected_cell);
 assert(sum==sums[i*N+j]);
end

// One arbitrary ghost slot per command, independent of RAM initialization.
(* anyconst *) reg [5:0] slot;
reg [16*N-1:0] accepted;
reg fresh;
always @(posedge clk)
 if (rst || (cmd_valid && cmd_ready)) fresh <= 0;
 else if (in_valid && in_ready && addr==slot) begin
   fresh <= 1;
   accepted <= {a,b};
 end
wire active = state==PRIME || state==RUN || state==SEND;
wire required_slot = (state==LOAD && slot<addr) || (active && slot<=kr);
wire slot_ok = !required_slot ||
               (fresh && {bankA[slot],bankB[slot]}==accepted);
wire read_ok = !(state==RUN && t=={1'b0,slot} && slot<=kr) ||
               (fresh && {qa,qb}==accepted);
reg obligation;
always @(posedge clk)
 obligation <= rst || (invariant && slot_ok && read_ok);
always @* if (obligation) assert(slot_ok && read_ok);

(* anyconst *) reg [5:0] watch;
wire [16*N-1:0] word_at_watch={bankA[watch],bankB[watch]};
always @(posedge clk) begin
 if($past(state==LOAD && !pause && !rst && in_valid && addr==watch))
   assert(word_at_watch==$past({a,b}));
 else assert(word_at_watch==$past(word_at_watch));
 if($past(!rst && !pause && (state==PRIME || state==RUN))) begin
   if($past(addr==watch)) assert({qa,qb}==$past(word_at_watch));
 end else assert({qa,qb}==$past({qa,qb}));
end

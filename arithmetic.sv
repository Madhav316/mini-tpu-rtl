module mac_check(input signed [7:0] x,y,input [31:0] c);
 wire [31:0] z;
 mac u(x,y,c,z);
 wire signed [15:0] prod=x*y;
 wire signed [31:0] widened=prod;
 always @* assert(z==c+widened);
endmodule
module post_check(input signed [31:0] raw,input [4:0] sh,input [1:0] op);
 wire [31:0] data;
 // INSERT
 wire signed [32:0] val=(op[0] && raw<0)?0:$signed(raw);
 wire [32:0] absval=val<0?-val:val;
 wire [32:0] q=(absval>>sh)+((sh!=0)?absval[sh-1]:1'b0);
 wire signed [33:0] restored=val<0?-$signed({1'b0,q}):$signed({1'b0,q});
 wire signed [33:0] sat=restored < -128 ? -128 : restored > 127 ? 127 : restored;
 always @* assert(data==(op[1]?sat[31:0]:val[31:0]));
endmodule

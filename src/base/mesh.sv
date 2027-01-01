// One skewed boundary vector per enabled edge. Clear between tiles.
module mesh(input logic clk,clear,step,input logic [63:0] west,north,
            output wire [2047:0] result);
wire signed [7:0] a[0:7][0:8], b[0:8][0:7];
for(genvar i=0;i<8;i++) begin: row
  assign a[i][0]=west[8*i+:8];
  assign b[0][i]=north[8*i+:8];
  for(genvar j=0;j<8;j++) begin: col
    logic signed [7:0] x,y;
    logic signed [31:0] sum;
    wire signed [15:0] product=$signed(a[i][j])*$signed(b[i][j]);
    always_ff @(posedge clk)
      if(clear) begin x<=0; y<=0; sum<=0; end
      else if(step) begin
        x<=a[i][j]; y<=b[i][j];
        sum<=sum+{{16{product[15]}},product};
      end
    assign a[i][j+1]=x;
    assign b[i+1][j]=y;
    assign result[32*(8*i+j)+:32]=sum;
  end
end
endmodule

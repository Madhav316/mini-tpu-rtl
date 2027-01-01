// N=4 or 8. Shape and K encoded minus one. All channels synchronous.
module mac(input signed [7:0] a,b,input signed [31:0] acc, output signed [31:0] next_sum);
  wire signed [15:0] p=a*b;
  assign next_sum=acc+{{16{p[15]}},p};
endmodule

module tile #(parameter integer N=8, localparam integer W=$clog2(N))(
 input wire clk,rst,pause,cmd_valid,in_valid,out_ready,
 input wire [W-1:0] m1,n1,input wire [5:0] k1,
 input wire [1:0] mode, // bit 0 ReLU, bit 1 shift and clamp
 input wire [4:0] shift,
 input wire [8*N-1:0] a,b,
 output wire cmd_ready,in_ready,out_valid,last,
 output wire signed [31:0] data);
 localparam IDLE=0, LOAD=1, PRIME=2, RUN=3, SEND=4;
 reg [2:0] state;
 reg [W-1:0] mr,nr;
 reg [5:0] kr,addr;
 reg [6:0] t;
 reg [2*W-1:0] idx;
 reg [1:0] op;
 reg [4:0] sh;
 wire en=!rst&&!pause;
 assign cmd_ready=en && state==IDLE;
 assign in_ready=en && state==LOAD;
 // Output transfers remain live during compute pause.
 assign out_valid=!rst && state==SEND;
 assign last=out_valid && (&idx);
 wire advance=en && state==RUN;
 wire clear=rst || (cmd_ready && cmd_valid);
 (* ram_style="block" *) reg [N*8-1:0] bankA[0:63],bankB[0:63];
 reg [N*8-1:0] qa,qb;
 always @(posedge clk) begin
   if(in_ready && in_valid) begin bankA[addr]<=a; bankB[addr]<=b; end
   if(en && (state==PRIME || state==RUN)) begin qa<=bankA[addr]; qb<=bankB[addr]; end
 end
 always @(posedge clk)
   if(rst) state<=IDLE;
   else case(state)
    IDLE: if(cmd_ready && cmd_valid) begin
      mr<=m1; nr<=n1; kr<=k1; op<=mode; sh<=shift;
      addr<=0; state<=LOAD;
    end
    LOAD: if(in_ready && in_valid) begin
      addr<=addr+1'b1;
      if(addr==kr) begin addr<=0; state<=PRIME; end
    end
    PRIME: if(en) begin addr<=1; t<=0; state<=RUN; end
    RUN: if(en) begin
      addr<=addr+1'b1; t<=t+1'b1;
      if(t==7'(kr)+7'(2*N-2)) begin state<=SEND; idx<=0; end
    end
    SEND: if(out_ready) begin idx<=idx+1'b1; if(last) state<=IDLE; end
    default: state<=IDLE;
   endcase

 wire [7:0] x[0:N-1][0:N],y[0:N][0:N-1];
 wire [31:0] sums[0:N*N-1];
 for(genvar i=0;i<N;i=i+1) begin: rows
   wire [7:0] da[0:i],db[0:i];
   assign da[0]=(t<={1'b0,kr} && mr>=W'(i)) ? qa[8*i+:8] : 0;
   assign db[0]=(t<={1'b0,kr} && nr>=W'(i)) ? qb[8*i+:8] : 0;
   for(genvar d=0;d<i;d=d+1) begin: skew
     reg [7:0] u,v;
     always @(posedge clk)
       if(clear) begin u<=0; v<=0; end
       else if(advance) begin u<=da[d]; v<=db[d]; end
     assign da[d+1]=u; assign db[d+1]=v;
   end
   assign x[i][0]=da[i]; assign y[0][i]=db[i];
   for(genvar j=0;j<N;j=j+1) begin: cols
     reg [7:0] h,v;
     reg [31:0] sum;
     wire [31:0] ns;
     mac unit(x[i][j],y[i][j],sum,ns);
     always @(posedge clk)
       if(clear) begin h<=0; v<=0; sum<=0; end
       else if(advance) begin h<=x[i][j]; v<=y[i][j]; sum<=ns; end
     assign x[i][j+1]=h; assign y[i+1][j]=v;
     assign sums[i*N+j]=sum;
   end
 end
 wire signed [31:0] raw=sums[idx];
 wire signed [31:0] act=(op[0] && raw[31]) ? 32'sd0 : raw;
 wire [31:0] mag=act[31] ? -act : act;
 wire [31:0] rounded=(mag+((32'd1<<sh)>>1))>>sh;
 wire signed [31:0] quant=act[31] ? (rounded>128 ? -32'sd128 : -$signed(rounded)) :
                                  (rounded>127 ? 32'sd127 : $signed(rounded));
 assign data=op[1] ? quant : act;
endmodule

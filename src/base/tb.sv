module tb;
bit clk,clear,step;
logic [63:0] west,north;
wire [2047:0] result;
logic [2047:0] prev,expected;
mesh dut(.*);
integer f,n,t,cycles,holds;
task tick;
  #1 clk=1; #1 clk=0;
endtask
initial begin
 f=$fopen("vectors.txt","r");
 if(f==0) $fatal;
 for(n=0;n<104;n++) begin
   clear=1; step=0; tick(); clear=0;
   if(result!==0) $fatal;
   if($fscanf(f,"%d %h",cycles,expected)!=2) $fatal;
   for(t=0;t<cycles;t++) begin
     if($fscanf(f,"%h %h %d",west,north,step)!=3) $fatal;
     prev=result; tick();
     if(!step) begin holds++; if(result!==prev) $fatal; end
   end
   for(int i=0;i<64;i++)
     if(result[32*i+:32]!==expected[32*i+:32])
       $fatal(1,"tile %d lane %d",n,i);
 end
 $display("PASS %0d tiles, %0d lanes, %0d holds",n,n*64,holds);
 $finish;
end
endmodule

// AXI4-Lite slave, one outstanding write and one independent read.
// Addresses are local byte offsets within a 256-byte peripheral window.
module control #(parameter integer N=8) (
    input wire clk, rst,
    input wire [7:0] s_awaddr, s_araddr,
    input wire s_awvalid, s_wvalid, s_bready, s_arvalid, s_rready,
    input wire [31:0] s_wdata,
    input wire [3:0] s_wstrb,
    output wire s_awready, s_wready, s_arready, s_bvalid, s_rvalid,
    output reg [1:0] s_bresp, s_rresp,
    output reg [31:0] s_rdata,
    output wire job_valid,
    output reg [31:0] job_src, job_dst,
    output wire [63:0] job_header,
    input wire job_ready, job_done, job_error
);
    localparam [7:0] START=0, STATUS=4, SRC=8, DST=12, CMD=16;
    reg have_addr, have_data, bvalid, rvalid;
    reg [7:0] addr;
    reg [31:0] value, mask, src, dst, command;
    reg [18:0] fields;
    reg pending, active, done, error;
    wire busy=pending || active;
    wire [31:0] bits=value & mask;
    wire legal=command[31:19]==0 && !(N==4 && (command[2] || command[5]))
               && src[2:0]==0 && dst[2:0]==0;
    assign job_header={8'h01,37'b0,fields};
    assign job_valid=!rst && pending;
    assign s_awready=!rst && !have_addr && !bvalid;
    assign s_wready=!rst && !have_data && !bvalid;
    assign s_arready=!rst && !rvalid;
    assign s_bvalid=!rst && bvalid;
    assign s_rvalid=!rst && rvalid;

    always @(posedge clk) begin
        if(rst) begin
            have_addr<=0; have_data<=0; bvalid<=0; rvalid<=0;
            pending<=0; active<=0; done<=0; error<=0;
            src<=0; dst<=0; command<=0;
        end else begin
            if(s_awready && s_awvalid) begin addr<=s_awaddr; have_addr<=1; end
            if(s_wready && s_wvalid) begin
                value<=s_wdata; have_data<=1;
                for(integer i=0;i<4;i=i+1) mask[8*i+:8]<={8{s_wstrb[i]}};
            end
            if(s_bready) bvalid<=0;
            if(have_addr && have_data) begin
                have_addr<=0; have_data<=0; bvalid<=1; s_bresp<=0;
                case(addr)
                    SRC: src<=(src & ~mask) | bits;
                    DST: dst<=(dst & ~mask) | bits;
                    CMD: command<=(command & ~mask) | bits;
                    STATUS: begin
                        if(bits[1]) done<=0;
                        if(bits[2]) error<=0;
                    end
                    START: if(bits!=0) begin
                        if(bits!=1 || busy || !legal) begin
                            s_bresp<=2; error<=1;
                        end else begin
                            job_src<=src; job_dst<=dst; fields<=command[18:0];
                            pending<=1; done<=0; error<=0;
                        end
                    end
                    default: s_bresp<=2;
                endcase
            end
            if(pending && job_ready) begin pending<=0; active<=1; end
            // Terminal events take priority over simultaneous software clears.
            if(active && (job_error || job_done)) begin
                active<=0;
                if(job_error) error<=1;
                else done<=1;
            end
            if(s_rready) rvalid<=0;
            if(s_arvalid && s_arready) begin
                rvalid<=1; s_rresp<=0;
                case(s_araddr)
                    START: s_rdata<=0;
                    STATUS: s_rdata<={29'b0,error,done,busy};
                    SRC: s_rdata<=src;
                    DST: s_rdata<=dst;
                    CMD: s_rdata<=command;
                    default: begin s_rdata<=0; s_rresp<=2; end
                endcase
            end
        end
    end
endmodule

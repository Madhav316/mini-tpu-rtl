// Pure combinational descriptor preflight and first-burst sizing.
// Latch legal at launch. Re-evaluate each count independently as its pointer advances.
module burst_plan(
    input wire [31:0] src,dst,
    input wire [7:0] read_beats,write_beats,
    output wire legal,
    output wire [4:0] read_count,write_count
);
    wire [32:0] src_limit={1'b0,src}+{22'b0,read_beats,3'b0};
    wire [32:0] dst_limit={1'b0,dst}+{22'b0,write_beats,3'b0};
    assign legal=(src[2:0]==0 && dst[2:0]==0 &&
                  read_beats!=0 && write_beats!=0 &&
                  src_limit<=33'h100000000 && dst_limit<=33'h100000000 &&
                  (src_limit<={1'b0,dst} || dst_limit<={1'b0,src}));
    function automatic [4:0] chunk(input [8:0] offset,input [7:0] remaining);
        reg [9:0] room;
        reg [4:0] capped;
        begin
            room=10'd512-{1'b0,offset};
            capped=remaining>16 ? 5'd16 : remaining[4:0];
            chunk=room<{5'b0,capped} ? room[4:0] : capped;
        end
    endfunction
    assign read_count=chunk(src[11:3],read_beats);
    assign write_count=chunk(dst[11:3],write_beats);
endmodule

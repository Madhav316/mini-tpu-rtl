// Full-width beats only. One request in flight. See axis/README.md.
module axis_tile #(parameter integer N=8, localparam integer W=$clog2(N)) (
    input wire clk, rst,
    input wire [63:0] s_axis_tdata,
    input wire s_axis_tvalid, s_axis_tlast,
    output wire s_axis_tready,
    output wire [63:0] m_axis_tdata,
    output wire m_axis_tvalid, m_axis_tlast,
    input wire m_axis_tready,
    output reg frame_error
);
    localparam [2:0] HEADER=0, FIRST=1, SECOND=2, RESULT=3, DROP=4;
    reg [2:0] state;
    reg [5:0] remaining;
    reg [63:0] saved_a;
    wire cmd_ready, in_ready, out_valid, out_ready, out_last;
    wire [31:0] scalar;
    wire [63:0] d=s_axis_tdata;
    wire legal=(d[63:56]==8'h01 && d[55:19]==0 && (N==8 || !(d[2] || d[5])));
    wire payload=(state==FIRST || state==SECOND);
    wire pair_end=(N==4 || state==SECOND);
    wire expected_last=pair_end && remaining==0;
    assign s_axis_tready=!rst && ((state==HEADER && cmd_ready) ||
                                 (payload && in_ready) || state==DROP);
    wire take=s_axis_tvalid && s_axis_tready;
    wire bad=take && ((state==HEADER && (!legal || s_axis_tlast)) ||
                      (payload && s_axis_tlast!=expected_last));
    wire issue=take && state==HEADER && !bad;
    wire put=take && payload && pair_end && !bad;
    wire [8*N-1:0] a_word=N==4 ? d[8*N-1:0] : saved_a[8*N-1:0];
    wire [8*N-1:0] b_word=d[63 -: 8*N];

    // Abort on the cycle AFTER detecting bad input. This avoids a ready/reset
    // loop. DROP can consume garbage while the core is being cleared.
    tile #(.N(N)) core (
        .clk(clk), .rst(rst || frame_error), .pause(1'b0),
        .cmd_valid(issue), .cmd_ready(cmd_ready),
        .m1(d[0+:W]), .n1(d[3+:W]), .k1(d[11:6]),
        .mode(d[13:12]), .shift(d[18:14]),
        .a(a_word), .b(b_word), .in_valid(put), .in_ready(in_ready),
        .out_valid(out_valid), .out_ready(out_ready), .last(out_last), .data(scalar)
    );
    axis_pack packer (
        .clk(clk), .rst(rst), .valid(out_valid && state==RESULT),
        .ready(out_ready), .word(scalar), .last(out_last),
        .data(m_axis_tdata), .offer(m_axis_tvalid), .eop(m_axis_tlast),
        .accept(m_axis_tready)
    );
    always @(posedge clk) begin
        if(rst) begin
            state<=HEADER;
            frame_error<=0;
        end else begin
            frame_error<=bad;
            if(bad) state<=s_axis_tlast ? HEADER : DROP;
            else case(state)
                HEADER: if(issue) begin remaining<=d[11:6]; state<=FIRST; end
                FIRST,SECOND: if(take) begin
                    if(!pair_end) begin saved_a<=d; state<=SECOND; end
                    else if(expected_last) state<=RESULT;
                    else begin remaining<=remaining-1'b1; state<=FIRST; end
                end
                RESULT: if(m_axis_tvalid && m_axis_tready && m_axis_tlast) state<=HEADER;
                DROP: if(take && s_axis_tlast) state<=HEADER;
                default: state<=HEADER;
            endcase
        end
    end
endmodule

// Each pair is registered before exposure. No combinational TREADY to TVALID path.
module axis_pack (
    input wire clk,rst,valid,last,accept,
    input wire [31:0] word,
    output wire ready,offer,eop,
    output reg [63:0] data
);
    reg half_full,full,tail;
    assign ready=!rst && !full;
    assign offer=!rst && full;
    assign eop=offer && tail;
    always @(posedge clk) begin
        if(rst) begin half_full<=0; full<=0; end
        else if(full) begin
            if(accept) full<=0;
        end else if(valid) begin
            half_full<=!half_full;
            if(half_full) begin
                data[63:32]<=word;
                full<=1;
                tail<=last;
            end else data[31:0]<=word;
        end
    end
`ifdef FORMAL
    // History registers, combinational assertions evaluated at the next frame.
    reg past_valid=0, was_reset, stalled, low, high, sent;
    reg [63:0] prev_data;
    reg [31:0] prev_word;
    reg prev_tail,prev_last;
    always @(posedge clk) begin
        past_valid<=1;
        was_reset<=rst;
        stalled<=offer && !accept;
        sent<=offer && accept;
        low<=valid && ready && !half_full;
        high<=valid && ready && half_full;
        prev_data<=data;
        prev_tail<=tail;
        prev_last<=last;
        prev_word<=word;
    end
    always @* begin
        assert(!(ready && offer));
        if(rst) assert(!offer && !ready && !eop);
        if(past_valid) begin
            if(was_reset) assert(!full && !half_full);
            if(stalled) assert(full && data==prev_data && tail==prev_tail);
            if(sent) assert(!full);
            if(low) assert(!full && half_full && data[31:0]==prev_word);
            if(high) assert(full && !half_full && tail==prev_last &&
                            data=={prev_word,prev_data[31:0]});
        end
    end
`endif
endmodule

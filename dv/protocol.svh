// One transaction step from an arbitrary legal cut.
reg [2:0] phase;
reg [6:0] beats, updates;
reg [2*W:0] emitted;
reg [2*W+12:0] config_ref;
reg check_next;
wire issue = !rst && !pause && state==IDLE && cmd_valid;
wire load_fire = !rst && !pause && state==LOAD && in_valid;
always @(posedge clk) begin
 check_next <= rst || invariant;
 phase <= state;
 config_ref <= {mr,nr,kr,op,sh};
 beats <= addr;
 updates <= t;
 emitted <= idx;
 if (rst) phase <= IDLE;
 else case (state)
   IDLE: if (issue) begin
     phase <= LOAD;
     config_ref <= {m1,n1,k1,mode,shift};
     beats <= 0;
   end
   LOAD: if (load_fire) begin
     beats <= addr+7'd1;
     if (addr+7'd1 == kr+7'd1) phase <= PRIME;
   end
   PRIME: if (!pause) begin phase <= RUN; updates <= 0; end
   RUN: if (!pause) begin
     updates <= t+1;
     if (t+1 == kr+2*N-1) begin phase <= SEND; emitted <= 0; end
   end
   SEND: if (out_ready) begin
     emitted <= idx+1;
     if (idx+1==N*N) phase <= IDLE;
   end
 endcase
end
always @* begin
 assert(cmd_ready==(!rst && !pause && state==IDLE));
 assert(in_ready==(!rst && !pause && state==LOAD));
 assert(out_valid==(!rst && state==SEND));
 assert(last==(out_valid && idx==N*N-1));
 if (check_next) begin
   assert(state==phase);
   if (phase!=IDLE) assert({mr,nr,kr,op,sh}==config_ref);
   if (phase==LOAD) assert(beats==addr);
   if (phase==RUN) assert(updates==t);
   if (phase==SEND) assert(emitted==idx);
 end
end

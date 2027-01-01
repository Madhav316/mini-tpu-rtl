# Run from extracted folder. Out-of-context, no board I/O.
set n 8
if {$argc} {set n [lindex $argv 0]}
if {$n ni {4 8}} {error "Expected 4 or 8"}
read_verilog -sv tile.sv
synth_design -top tile -part xc7z007sclg400-1 -generic N=$n -mode out_of_context
create_clock -period 10.0 [get_ports clk]
report_utilization -hierarchical -file util$n.rpt
opt_design
place_design
route_design
report_timing_summary -report_unconstrained -file timing$n.rpt
report_route_status -file route$n.rpt

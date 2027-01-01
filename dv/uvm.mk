SIM := verilator
COCOTB_TOPLEVEL := tile
COCOTB_TEST_MODULES := tile_test
export PYTHONPATH := $(CURDIR)/dv:$(PYTHONPATH)
VERILOG_SOURCES := $(CURDIR)/src/tile.sv
SIM_BUILD := build/uvm$(N)
COCOTB_RESULTS_FILE := $(SIM_BUILD)/results.xml
COMPILE_ARGS += -GN=$(N) -Wno-UNSIGNED -CFLAGS -std=c++20
BUILD_ARGS += -j 2
include $(shell cocotb-config --makefiles)/Makefile.sim

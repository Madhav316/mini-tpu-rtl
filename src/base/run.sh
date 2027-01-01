#!/bin/bash
set -eu
cd "$(dirname "$0")"
source env.sh
verilator --version
verilator --binary -CFLAGS -std=c++20 --top-module tb mesh.sv tb.sv -j 2 > build.log
python3 model.py
obj_dir/Vtb

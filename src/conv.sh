#!/bin/bash
set -eu
source env.sh
verilator -cc --exe --build -j 2 -Wno-UNSIGNED --top tile --Mdir objstream -CFLAGS -std=c++20 tile.sv stream.cpp >stream.log
python3 conv.py

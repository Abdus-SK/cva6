#!/bin/bash
# build.sh <name> <verilator sources/options...> : build a model into obj_<name>
export PATH="$PATH:$HOME/FYP/tools/oss/bin"
cd "$HOME/FYP/fyp/quartus/swaprun/sim"; n=$1; shift
rm -rf obj_$n; verilator $(cat common.opt) "$@" tb_top.sv "$PWD/tb.cpp" -Mdir obj_$n -o sim > build_$n.log 2>&1 || { grep -m10 '^%Error' build_$n.log; tail -5 build_$n.log; exit 1; }
echo "built $n"

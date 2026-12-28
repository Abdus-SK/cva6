#!/bin/bash
# Reference model: the CVA6 SystemVerilog sources as they are (repo config, all features).
cd "$HOME/FYP/fyp/quartus/swaprun/sim"; R="$HOME/FYP/fyp/cva6"
INC=(); for d in core/include vendor/pulp-platform/common_cells/include vendor/pulp-platform/common_cells/src vendor/pulp-platform/axi/include common/local/util core/cache_subsystem/hpdcache/rtl/include core/cache_subsystem/hpdcache/rtl/src/utils/ecc; do INC+=("-I$R/$d"); done
F=(); while read -r f; do [ -n "$f" ] && F+=("$R/$f"); done < ../orig/conv1/files-in.txt
./build.sh ref -DVERILATOR "${INC[@]}" "${F[@]}"

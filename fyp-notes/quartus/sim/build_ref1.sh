#!/bin/bash
# Reference model: the CVA6 SystemVerilog sources as they are (repo config, all features).
cd "$HOME/FYP/fyp/quartus/swaprun/sim"; R="$HOME/FYP/fyp/cva6"
INC=(); for d in core/include vendor/pulp-platform/common_cells/include vendor/pulp-platform/common_cells/src vendor/pulp-platform/axi/include common/local/util core/cache_subsystem/hpdcache/rtl/include core/cache_subsystem/hpdcache/rtl/src/utils/ecc; do INC+=("-I$R/$d"); done
F=(); while read -r f; do [ -n "$f" ] && { case $f in *cv64a6_imafdc_sv39_config_pkg.sv) F+=("$PWD/refsrc/ref1-src/cv64a6_imafdc_sv39_config_pkg.sv");; *) F+=("$R/$f");; esac; }; done < ../orig/conv1/files-in.txt
./build.sh ref1 -DVERILATOR "${INC[@]}" "${F[@]}"

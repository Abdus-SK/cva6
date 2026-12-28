#!/bin/bash
set -euo pipefail
cd /home/claude/sim/conv1; R=/home/claude/src/cva6; S=/home/claude/src/cva6/fyp-notes/quartus; SV2V=/home/claude/sim/tool/sv2v-Linux/sv2v
python3 $S/strip-translate.py $R files-in.txt stripped
CFG=stripped/core/include/cv64a6_imafdc_sv39_config_pkg.sv; cp /home/claude/sim/ref1-src/cv64a6_imafdc_sv39_config_pkg.sv $CFG
grep Fpga $CFG
INC=(); for d in core/include vendor/pulp-platform/common_cells/include vendor/pulp-platform/common_cells/src vendor/pulp-platform/axi/include common/local/util core/cache_subsystem/hpdcache/rtl/include core/cache_subsystem/hpdcache/rtl/src/utils/ecc; do INC+=("-I$R/$d"); done
mapfile -t F < stripped/files.txt
/usr/bin/time -v $SV2V +RTS -c -s -RTS -DFPGA_TARGET_ALTERA -DSYNTHESIS -DVERILATOR "${INC[@]}" --top=cva6 "${F[@]}" > raw.tmp 2> sv2v.time; mv raw.tmp raw.v
echo sv2v done
python3 $S/check_nrmax.py raw.v > nrmax.txt; grep -q 'problems: 0$' nrmax.txt
python3 $S/fold-consts.py raw.v folded.v
python3 $S/fix-quartus.py folded.v fixed.v $R/core/include/config_pkg.sv
python3 $S/cfg-value.py fixed.v cfg_value.txt
python3 $S/fold-consts.py fixed.v altera.tmp --cfg cfg_value.txt
python3 $S/cfg-value.py altera.tmp cfg_check.txt; cmp cfg_value.txt cfg_check.txt
mv altera.tmp cva6_cv64_altera.v; echo CONVERTED

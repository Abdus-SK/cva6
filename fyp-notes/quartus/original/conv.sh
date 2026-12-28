#!/bin/bash
# sv2v conversion of the UNTRIMMED cv64a6_imafdc_sv39 (only change: FpgaEn=1; FpgaAlteraEn stays 0).
set -euo pipefail
W="$HOME/FYP/fyp/quartus/swaprun"; R="$HOME/FYP/fyp/cva6"; S="$R/fyp-notes/quartus"; SV2V="$HOME/sv2v-Linux/sv2v"
cd "$W/orig"
tar xzf "$W/noalt/cva6-sim-test.tar.gz" --no-same-owner conv1/files-in.txt
python3 $S/strip-translate.py $R conv1/files-in.txt stripped
CFG=stripped/core/include/cv64a6_imafdc_sv39_config_pkg.sv
cp $R/core/include/cv64a6_imafdc_sv39_config_pkg.sv $CFG
sed -i "s/FpgaEn: bit'(0)/FpgaEn: bit'(1)/" $CFG; grep Fpga $CFG
INC=(); for d in core/include vendor/pulp-platform/common_cells/include vendor/pulp-platform/common_cells/src vendor/pulp-platform/axi/include common/local/util core/cache_subsystem/hpdcache/rtl/include core/cache_subsystem/hpdcache/rtl/src/utils/ecc; do INC+=("-I$R/$d"); done
mapfile -t F < stripped/files.txt
$SV2V +RTS -c -s -RTS -DFPGA_TARGET_ALTERA -DSYNTHESIS -DVERILATOR "${INC[@]}" --top=cva6 "${F[@]}" > raw.tmp; mv raw.tmp raw.v
echo sv2v done
python3 $S/check_nrmax.py raw.v > nrmax.txt; grep -q 'problems: 0$' nrmax.txt
python3 $S/fold-consts.py raw.v folded.v
python3 $S/fix-quartus.py folded.v fixed.v $R/core/include/config_pkg.sv
python3 $S/cfg-value.py fixed.v cfg_value.txt
python3 $S/fold-consts.py fixed.v altera.tmp --cfg cfg_value.txt
python3 $S/cfg-value.py altera.tmp cfg_check.txt; cmp cfg_value.txt cfg_check.txt
mv altera.tmp conv.v; echo CONVERTED

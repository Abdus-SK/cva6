#!/bin/bash
set -euo pipefail
W="$HOME/FYP/fyp/quartus/swaprun/ara_syn"; A="$HOME/FYP/fyp/ara/hardware"
cd "$A"
./bender script flist-plus -t rtl -t synthesis -t cv64a6_imafdcv_sv39 -t tech_cells_generic_include_tc_sram -t tech_cells_generic_include_tc_clk -t exclude_first_pass_decoder --define NR_LANES=2 --define VLEN=256 --define ARIANE_ACCELERATOR_PORT=1 > "$W/flist.txt"
cd "$W"
mapfile -t ARGS < <(grep -v '^$' flist.txt | sed -e 's/^+define+/-D/' -e 's/^+incdir+/-I/')
ulimit -s unlimited
sed -i "s|$A/src/|$W/src/|" flist.txt
mapfile -t ARGS < <(grep -v "^$" flist.txt | sed -e "s/^+define+/-D/" -e "s/^+incdir+/-I/")
"$HOME/sv2v-Linux/sv2v" +RTS -c -s -RTS -DSYNTHESIS -DVERILATOR "${ARGS[@]}" ara_fit_top.sv --top=ara_fit_top -w conv.v
echo CONVERTED

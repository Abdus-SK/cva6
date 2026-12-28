#!/bin/bash
# one.sh <model> : pass/fail list
cd "$HOME/FYP/fyp/quartus/swaprun/sim"
for b in tests/*.bin; do n=$(basename $b .bin); th=0x$(riscv64-elf-nm tests/$n.elf | awk '$3=="tohost"{print $1}')
  lim=300000; case $n in bench-*) lim=5000000;; esac
  echo "$n $(timeout 600 obj_$1/sim $b $th 0 - $lim 2>&1 >/dev/null)"; done > pf_$1.txt
echo "$1: $(grep -c PASS pf_$1.txt) of $(wc -l < pf_$1.txt) pass"; grep -v PASS pf_$1.txt | cut -c1-100

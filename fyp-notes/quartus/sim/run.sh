#!/bin/bash
# run.sh <ref> <dut> <seed> <tag> : every program on both models, compare results, cycles and bus traces
cd "$HOME/FYP/fyp/quartus/swaprun/sim"; ref=$1; dut=$2; seed=$3; out=res_$4; rm -rf $out; mkdir $out
for b in tests/*.bin; do n=$(basename $b .bin); th=0x$(riscv64-elf-nm tests/$n.elf | awk '$3=="tohost"{print $1}')
  lim=300000; case $n in bench-*) lim=5000000;; esac
  for d in $ref $dut; do timeout 600 obj_$d/sim $b $th $seed $out/$n.$d.tr $lim +verilator+rand+reset+2 +verilator+seed+7 > $out/$n.$d.out 2> $out/$n.$d.res; done
  r=$(awk '/cycles=/{print $NF}' $out/$n.$ref.res); c=$(awk '/cycles=/{print $NF}' $out/$n.$dut.res)
  rc=$(grep -o 'cycles=[0-9]*' $out/$n.$ref.res); dc=$(grep -o 'cycles=[0-9]*' $out/$n.$dut.res)
  if cmp -s $out/$n.$ref.tr $out/$n.$dut.tr; then m=same; rm -f $out/$n.$ref.tr $out/$n.$dut.tr; else m=DIFF; fi
  echo "$n ref=$r dut=$c trace=$m ref_$rc dut_$dc"
done > $out/summary.txt
s=$out/summary.txt
echo "programs=$(wc -l <$s) ref_pass=$(grep -c 'ref=PASS' $s) dut_pass=$(grep -c 'dut=PASS' $s) trace_same=$(grep -c trace=same $s)"
grep -v 'ref=PASS dut=PASS trace=same' $s | head -20

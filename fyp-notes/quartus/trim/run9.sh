#!/usr/bin/env bash
# Ninth run: the working CPU (FpgaAlteraEn=0, passes the instruction tests in simulation): synthesis, place and route, timing.
set -euo pipefail
W="$HOME/FYP/fyp/quartus/swaprun"; Q="$HOME/altera_lite/25.1std/quartus/bin"
cd "$W/fit3"; [ -s "$W/noalt/cva6_noalt_fix5.v" ]
exec > >(tee -a ../run9.log) 2>&1
printf 'PROJECT_REVISION = "b"\n' > b.qpf
printf '%s\n' 'set_global_assignment -name FAMILY "Cyclone V"' 'set_global_assignment -name DEVICE 5CSXFC6D6F31C6' \
  'set_global_assignment -name TOP_LEVEL_ENTITY cva6_fit_top' \
  "set_global_assignment -name SYSTEMVERILOG_FILE $W/noalt/cva6_noalt_fix5.v" \
  'set_global_assignment -name VERILOG_FILE cva6_fit_top.v' 'set_global_assignment -name SDC_FILE b.sdc' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to irq_i*' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to ipi_i' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to time_irq_i' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to debug_req_i' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to noc_req_o*' \
  'set_instance_assignment -name VIRTUAL_PIN ON -to noc_resp_i*' \
  'set_global_assignment -name NUM_PARALLEL_PROCESSORS 4' 'set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files' > b.qsf
for step in map fit sta; do
  echo "$(date +%T) start quartus_$step"; t=$SECONDS; rc=0
  timeout -k 30 12h "$Q/quartus_$step" b > $step.log 2>&1 || rc=$?
  echo "quartus_$step rc=$rc time=$((SECONDS-t))s"
  if [ $rc != 0 ]; then grep -E "^Error" $step.log | head -8 | cut -c1-200; break; fi
done
[ -f output_files/b.sta.rpt ] && "$Q/quartus_sta" -t paths.tcl > paths.log 2>&1 || true
echo; cat output_files/b.fit.summary 2>/dev/null || true
grep -A8 "; Slow 1100mV 85C Model Fmax Summary" output_files/b.sta.rpt 2>/dev/null || true
grep -E "clock port is fed" fit.log sta.log | head -2 | cut -c1-160 || true
grep -E "^; -?[0-9]+\.[0-9]+ +;" paths.txt | head -5 | cut -c1-220 || true
echo "$(date +%T) DONE"

#!/bin/bash
# map.sh <verilog> : Quartus synthesis of the converted Ara; errors printed
cd "$HOME/FYP/fyp/quartus/swaprun/ara_syn"
sed -i "s/SYSTEMVERILOG_FILE .*/SYSTEMVERILOG_FILE $1/" a.qsf
systemd-run --user --wait --collect --unit=fyp-aramap -p MemoryMax=12G -p OOMScoreAdjust=500 -p WorkingDirectory=$PWD -p StandardOutput=truncate:$PWD/map.log -p StandardError=inherit systemd-inhibit --what=sleep:idle $HOME/altera_lite/25.1std/quartus/bin/quartus_map a >/dev/null 2>&1
echo "quartus_map rc=$?"; grep -E '^Error' map.log | head -6 | cut -c1-300

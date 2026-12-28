#!/bin/bash
# run.sh <block>... : map then fit, one block at a time, 1 h limit per block (map + fit together)
cd "$(dirname "$0")"; Q=$HOME/altera_lite/25.1std/quartus/bin
for b in "$@"; do
  s=$(date +%s)
  systemd-run --user --wait --collect --unit=fyp-blk -p MemoryMax=11G -p OOMScoreAdjust=500 -p RuntimeMaxSec=3600 -p WorkingDirectory=$PWD/$b -p StandardOutput=truncate:$PWD/$b/run.log -p StandardError=inherit systemd-inhibit --what=sleep:idle bash -c "$Q/quartus_map $b && $Q/quartus_fit $b" >/dev/null 2>&1
  echo "$(date +%T) $b rc=$? $(( $(date +%s)-s ))s" | tee -a queue.log
done
echo QUEUE DONE | tee -a queue.log

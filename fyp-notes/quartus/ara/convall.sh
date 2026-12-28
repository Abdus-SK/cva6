#!/bin/bash
# sv2v + the CVA6 Quartus fixes (fix E disabled), in a memory-capped unit
cd "$HOME/FYP/fyp/quartus/swaprun/ara_syn"; S=$HOME/FYP/fyp/cva6/fyp-notes/quartus
systemd-run --user --wait --collect --unit=fyp-arasv -p MemoryMax=11G -p OOMScoreAdjust=500 -p StandardOutput=truncate:$PWD/conv.log -p StandardError=inherit bash $PWD/conv.sh >/dev/null 2>&1 || { grep -m5 -i error conv.log; exit 1; }
python3 $S/fold-consts.py conv.v folded.v >/dev/null && python3 fix-quartus-ara.py folded.v fixed.v $HOME/FYP/fyp/cva6/core/include/config_pkg.sv | tail -2

#!/bin/bash
# Elaborate fixed.v with Verilator to get each block's parameter values (blk/ara.xml, used by make.py).
cd "$(dirname "$(readlink -f "$0")")/.."
export VERILATOR_ROOT=$HOME/FYP/tools/verilator-v5.008
python3 -I -c "
import textwrap
with open('blk/split.v','w') as o:
    for l in open('fixed.v'):
        if len(l)>8000 and '\"' not in l: l='\n'.join(textwrap.wrap(l,2000,break_long_words=False,break_on_hyphens=False))+'\n'
        o.write(l)
"
# Verilator will not take these widths as constants; with 2 lanes the value is 1 (parameter read-out only)
sed -i 's|cf_math_pkg_idx_width(NrLanes / 2)|1|g' blk/split.v
ulimit -s unlimited
$VERILATOR_ROOT/bin/verilator --xml-only -Wno-fatal --no-timing --top-module ara_fit_top --xml-output blk/ara.xml blk/split.v

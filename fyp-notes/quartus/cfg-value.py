#!/usr/bin/env python3
"""Compute the 17,270-bit CVA6Cfg value of the top module, exactly as the converted Verilog
defines it (build_config(cva6_cfg) of the selected *_config_pkg), using Icarus Verilog.
Usage: cfg-value.py cva6_cv64_altera.v cfg_value.txt     (needs iverilog: sudo pacman -S iverilog)
Writes '<width> <hex value>' and prints a few decoded fields as a sanity check."""
import re, sys, os, subprocess, tempfile
src, out = sys.argv[1:3]
lines = open(src).read().split('\n')
s = next(i for i, l in enumerate(lines) if l.startswith('module cva6 ('))
hdr_end = next(i for i in range(s, len(lines)) if lines[i].startswith(');'))
e = next(i for i in range(hdr_end, len(lines)) if re.match(r'\tparameter \[\d+:0\] CVA6Cfg =', lines[i]))
body = [l for l in lines[hdr_end+1:e+1] if not re.match(r'\t(input|output|inout)\b', l)]
d = tempfile.mkdtemp()
with open(os.path.join(d, 'cfgdump.v'), 'w') as f:
    f.write('module cfgdump;\n' + '\n'.join(body) +
            '\n\tinitial begin $display("%0d", $bits(CVA6Cfg)); $display("%h", CVA6Cfg); end\nendmodule\n')
subprocess.run(['iverilog', '-g2012', '-o', os.path.join(d, 'cfg'), os.path.join(d, 'cfgdump.v')], check=True)
res = subprocess.run(['vvp', '-n', os.path.join(d, 'cfg')], check=True, capture_output=True, text=True).stdout.split()
open(out, 'w').write(res[0] + ' ' + res[1] + '\n')
V, W = int(res[1], 16), int(res[0])
print(f'CVA6Cfg: {W} bits written to {out}')
print('XLEN', (V >> (W - 32)) & 0xffffffff, ' VLEN', (V >> (W - 64)) & 0xffffffff, ' PLEN', (V >> (W - 96)) & 0xffffffff)

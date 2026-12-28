#!/usr/bin/env python3
"""ariane_regfile_fpga (FpgaAlteraEn path): both write-port blocks drive one read_after_write[k],
which Quartus rejects (error 10028). Give each write port its own flag: read_after_write[j][k].
Usage: fix-regfile.py in.v out.v"""
import re, sys
t = open(sys.argv[1]).read()
a = t.index('\nmodule ariane_regfile_fpga (')
b = t.index('\nendmodule', a)
m = t[a:b]
def sub(old, new, n):
    global m
    if m.count(old) != n: sys.exit(f'ERROR: expected {n} of "{old}", found {m.count(old)}')
    m = m.replace(old, new)
sub("reg [NR_READ_PORTS - 1:0] read_after_write;", "reg [(32'h2 * NR_READ_PORTS) - 1:0] read_after_write;", 1)
sub("read_after_write[k] <=", "read_after_write[(j * NR_READ_PORTS) + k] <=", 2)
sub("(read_after_write[k] ?", "(read_after_write[(j * NR_READ_PORTS) + k] ?", 1)
open(sys.argv[2], 'w').write(t[:a] + m + t[b:])
print('fixed: read_after_write is now one flag per write port and read port')

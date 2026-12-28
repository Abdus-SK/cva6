#!/usr/bin/env python3
"""fix-rams.py for FpgaAlteraEn=0.
sv2v flattens multi-dimensional memories, so Quartus builds them from flip-flops.
Restore the three affected modules to forms Quartus recognises as block/MLAB RAM:
  SyncSpRamBeNx64     byte-enabled cache RAM  (Altera branch of the original source)
  SyncDpRam_ind_r_w   instruction-queue FIFO RAM (original unpacked array)
  ariane_regfile_fpga one unpacked 32-word array per write port (applied after fix-regfile.py)
Usage: fix-rams.py in.v out.v"""
import re, sys
src = open(sys.argv[1]).read()

def die(m): sys.exit('ERROR: ' + m)

def module(name):
    m = re.search(r'^module ' + name + r' \(.*?^endmodule$', src, re.S | re.M)
    if not m: die('module not found: ' + name)
    return m[0]

def body(name, old, new, n=1):
    if old.count(new[0] if False else old) == 0: die(name)

def sub(text, old, new, n):
    if text.count(old) != n: die(f'expected {n} of "{old}", found {text.count(old)}')
    return text.replace(old, new)

def swap_body(name, marker, new_body):
    global src
    m = module(name)
    at = m.index(marker)
    src = src.replace(m, m[:at] + new_body + 'endmodule')

# ---- cache RAM
swap_body('SyncSpRamBeNx64', '\tlocalparam DATA_BYTES = 8;', '''\tlogic [63:0] RdData_DN;
\tlogic [63:0] RdData_DP;
\tlogic [7:0][7:0] Mem_DP [0:DATA_DEPTH - 1];
\talways_ff @(posedge Clk_CI) begin
\t\tif (CSel_SI) begin
\t\t\tif (WrEn_SI) begin
''' + ''.join(f'\t\t\t\tif (BEn_SI[{b}]) Mem_DP[Addr_DI][{b}] <= WrData_DI[{8*b+7}:{8*b}];\n' for b in range(8)) + '''\t\t\tend
\t\t\tRdData_DN <= Mem_DP[Addr_DI];
\t\tend
\tend
\tgenerate
\t\tif (OUT_REGS > 0) begin : g_outreg
\t\t\talways_ff @(posedge Clk_CI or negedge Rst_RBI)
\t\t\t\tif (Rst_RBI == 1'b0) RdData_DP <= 0;
\t\t\t\telse RdData_DP <= RdData_DN;
\t\tend
\t\telse begin : g_oureg_byp
\t\t\tassign RdData_DP = RdData_DN;
\t\tend
\tendgenerate
\tassign RdData_DO = RdData_DP;
''')

# ---- FIFO RAM
swap_body('SyncDpRam_ind_r_w', '\tfunction automatic', '''\t(* ramstyle = "mlab" *) reg [DATA_WIDTH - 1:0] mem [0:DATA_DEPTH - 1];
\talways @(posedge Clk_CI) begin
\t\tif (WrEn_SI)
\t\t\tmem[WrAddr_DI] <= WrData_DI;
\t\tRdData_DO = mem[RdAddr_DI];
\tend
''')

# ---- register file
old = module('ariane_regfile_fpga')
m = old
m = sub(m, "\treg [(32 * DATA_WIDTH) - 1:0] mem [0:32'h2 - 1];\n", '', 1)
m = sub(m, "localparam j = _gv_j_4;\n", "localparam j = _gv_j_4;\n\t\t\t(* ramstyle = \"mlab, no_rw_check\" *) reg [DATA_WIDTH - 1:0] mem [0:31];\n", 1)
m = sub(m, "mem[j][waddr_i[j * 5+:5] * DATA_WIDTH+:DATA_WIDTH] <=", "mem[waddr_i[j * 5+:5]] <=", 1)
m = sub(m, "mem_read_sync[j][k * DATA_WIDTH+:DATA_WIDTH] = mem[j][raddr_i[k * 5+:5] * DATA_WIDTH+:DATA_WIDTH];",
           "mem_read_sync[j][k * DATA_WIDTH+:DATA_WIDTH] = mem[raddr_i[k * 5+:5]];", 1)
# FpgaAlteraEn=0: the read is the asynchronous arm of the constant choice
m, n = re.subn(r"(assign mem_read\[j\]\[k \* DATA_WIDTH\+:DATA_WIDTH\] = )\(1'h0 \? .*;", r"\1mem[raddr_i[k * 5+:5]];", m)
if n != 1: die('asynchronous read line not found')
a = m.index('\tinitial begin : sv2v_autoblock_'); b = m.index('\tinitial _sv2v_0 = 0;')
m = m[:a] + m[b:]                        # zero initialisation; block RAM powers up as zero
src = src.replace(old, m)

# ---- asynchronous FIFO RAM (used instead of SyncDpRam_ind_r_w when FpgaAlteraEn=0)
old = module('AsyncDpRam')
at = old.index('\tfunction automatic')
src = src.replace(old, old[:at] + '''\t(* ramstyle = "mlab" *) reg [DATA_WIDTH - 1:0] mem [0:DATA_DEPTH - 1];
\talways @(posedge Clk_CI)
\t\tif (WrEn_SI)
\t\t\tmem[WrAddr_DI] <= WrData_DI;
\tassign RdData_DO = mem[RdAddr_DI];
endmodule''')
open(sys.argv[2], 'w').write(src)
print('restored RAM forms: SyncSpRamBeNx64, SyncDpRam_ind_r_w, AsyncDpRam, ariane_regfile_fpga')

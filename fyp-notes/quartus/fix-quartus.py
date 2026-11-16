#!/usr/bin/env python3
"""Fix the three Verilog patterns in sv2v output that Quartus Prime Lite rejects
(Quartus errors 10170 and 10221 on cva6_cv64_altera.v). Run after fold-consts.py.
  A. Empty generate branch 'begin ; end' -> the lone ';' line is removed (an empty begin/end is legal).
  B. Width written with signals, from sv2v's byte-swap helper:
       (((E) + N) >= (E) ? (((E) + N) - (E)) + 1 : ((E) - ((E) + N)) + 1)   is always N+1
     -> replaced by (N+1) so the width is a constant.
  C. Function declared inside a generate block (Quartus: 'generate loop cannot contain Function
     Declarations') -> moved to module level, just before 'endmodule'. A localparam of the
     enclosing generate block used by the function is replaced by its definition.
     The script stops with an error if a function uses any other non-module-level name.
  D. sv2v left a few config fields as 'CVA6Cfg.PtLevels' (a field name on a flat bit-vector, which
     Quartus reads as a hierarchical name). They are rewritten as the bit-slice sv2v uses everywhere
     else, e.g. CVA6Cfg[16074-:32]; positions are computed from cva6_cfg_t in config_pkg.sv and
     the script checks the total width equals the CVA6Cfg parameter width in the file.
  E. Generate branches 'if (EnableAccelerator) begin ... end' are emptied. They contain code for the
     Ara vector accelerator port that sv2v could not convert (members of a 1-bit signal), and they are
     never built when EnableAccelerator = RVV = 0. The script stops if the file's CVA6ConfigVExtEn
     is not 0.
The hardware described does not change.
Usage: fix-quartus.py in.v out.v path/to/core/include/config_pkg.sv"""
import re, sys
src, dst, cfgpkg = sys.argv[1:4]
lines = open(src).read().split('\n')
# ---- D: layout of cva6_cfg_t
pkg = open(cfgpkg).read()
end = pkg.index('} cva6_cfg_t;'); start = pkg.rindex('typedef struct packed', 0, end)
nrmax = int(re.search(r'localparam\s+NrMaxRules\s*=\s*(\d+)', pkg).group(1))
WT = {'int':32,'copro_type_t':32,'noc_type_e':32,'bp_type_t':1,'cache_type_t':3,'vm_mode_t':4,'bit':1,'logic':1}
fields = []
for raw in pkg[pkg.index('{', start)+1:end].split(';'):
    l = re.sub(r'//.*', '', raw).strip()
    if not l: continue
    fname = l.split()[-1]; t = l[:-len(fname)].strip(); w = WT[t.split()[0]]
    for a, b in re.findall(r'\[([^\]:]+):([^\]]+)\]', t):
        w *= eval(a.replace('NrMaxRules', str(nrmax))) - eval(b) + 1
    fields.append((fname, w))
total = sum(w for _, w in fields); msb = total - 1; LAY = {}
for fname, w in fields: LAY[fname] = (msb, w); msb -= w
widths = set(re.findall(r'parameter \[(\d+):0\] CVA6Cfg\b', '\n'.join(lines)))
if widths != {str(total - 1)}: sys.exit(f'ERROR: cva6_cfg_t is {total} bits but CVA6Cfg parameters are {widths}')
FLD = re.compile(r'(?<![\w.$])CVA6Cfg\.(\w+)')
nD, used = 0, set()
def dsub(m):
    global nD
    f = m.group(1); hi, w = LAY[f]; nD += 1; used.add(f)
    return f'CVA6Cfg[{hi}]' if w == 1 else f'CVA6Cfg[{hi}-:{w}]'
for i, l in enumerate(lines):
    if 'CVA6Cfg.' in l: lines[i] = FLD.sub(dsub, l)
# ---- E: empty the EnableAccelerator branches (dead when RVV = 0)
txt = '\n'.join(lines)
if not re.search(r'cva6_config_pkg_CVA6ConfigVExtEn = 0;', txt):
    sys.exit('ERROR: CVA6ConfigVExtEn is not 0 in this file; fix E would remove live accelerator code')
acc = LAY['EnableAccelerator'][0]
IFACC = re.compile(r'^(\t+)if \(CVA6Cfg\[' + str(acc) + r'\]\) begin(\s*:\s*\w+)?\s*$')
out, nE, nEl, i = [], 0, 0, 0
while i < len(lines):
    m = IFACC.match(lines[i])
    if m:
        j = i + 1
        while not re.match(m.group(1) + r'end\s*$', lines[j]): j += 1
        out.append(lines[i]); out.append(lines[j]); nE += 1; nEl += j - i - 1; i = j + 1; continue
    out.append(lines[i]); i += 1
lines = out
# ---- B
WID = re.compile(r'\(\((?P<E>\([^()]+\)) \+ (?P<N>\d+)\) >= (?P=E) \? \(\((?P=E) \+ (?P=N)\) - (?P=E)\) \+ 1 : \((?P=E) - \((?P=E) \+ (?P=N)\)\) \+ 1\)')
nB = 0
for i, l in enumerate(lines):
    if '>=' in l and '?' in l:
        new, k = WID.subn(lambda m: f'({int(m.group("N")) + 1})', l)
        if k: lines[i] = new; nB += k
# ---- A
out, nA = [], 0
BEGIN = re.compile(r'.*\bbegin(\s*:\s*\w+)?\s*$')
for i, l in enumerate(lines):
    if l.strip() == ';' and out and BEGIN.match(out[-1]) and i + 1 < len(lines) and re.match(r'\s*end\b', lines[i+1]):
        nA += 1; continue
    out.append(l)
lines = out
# ---- C
KEY = set('function automatic input output reg wire integer signed unsigned begin end endfunction for if else case endcase default'.split())
res, nC, i = [], 0, 0
mod_start = None
pending = {}          # name -> text lines (for current module)
while i < len(lines):
    l = lines[i]
    if l.startswith('module '): mod_start = len(res); pending = {}
    if l.startswith('endmodule'):
        for name, body in pending.items(): res.extend(body)
        pending = {}
    m = re.match(r'(\t{2,})function\b.*?(\w+);\s*$', l)
    if m and mod_start is not None:
        ind = m.group(1); name = m.group(2)
        j = i
        while not re.match(ind + r'endfunction\b', lines[j]): j += 1
        body = lines[i:j+1]
        # names declared inside the function
        local = {name} | set(re.findall(r'(?:input|reg|integer)\b[^;]*?(\w+)\s*;', '\n'.join(body)))
        ids = set(re.findall(r'(?<![\w$.])([A-Za-z_]\w*)', '\n'.join(body))) - KEY - local
        # module-level declarations so far (one tab indentation) and ports
        modtext = res[mod_start:]
        modlevel = set()
        for t in modtext:
            mm = re.match(r'\t(?:parameter|localparam|input|output|inout|wire|reg)\b.*?(\w+)\s*(=|;)', t)
            if mm: modlevel.add(mm.group(1))
        subst = {}
        for name2 in ids - modlevel:
            # look backwards for a localparam definition in an enclosing (less indented) generate block
            d = None
            for t in reversed(res[mod_start:]):
                mm = re.match(r'(\t+)localparam\b[^=]*?\b' + name2 + r'\s*=\s*(.*);\s*$', t)
                if mm and len(mm.group(1)) < len(ind): d = mm.group(2); break
            if d is None: sys.exit(f'ERROR: function {name} uses {name2}, which is not module-level; not moved')
            dids = set(re.findall(r'(?<![\w$.])([A-Za-z_]\w*)', d)) - KEY
            if not dids <= modlevel: sys.exit(f'ERROR: {name2} = {d} in {name} depends on non-module names')
            subst[name2] = '(' + d + ')'
        newbody = []
        for t in body:
            for a, b in subst.items(): t = re.sub(r'(?<![\w$.])' + a + r'\b', b, t)
            newbody.append('\t' + t[len(ind):])
        if name in pending and pending[name] != newbody: sys.exit(f'ERROR: two different functions named {name}')
        pending[name] = newbody; nC += 1
        print(f'moved function {name} to module level' + (f' (replaced {", ".join(subst)})' if subst else ''))
        i = j + 1; continue
    res.append(l); i += 1
open(dst, 'w').write('\n'.join(res))
print(f'D: {nD} CVA6Cfg.<field> -> bit-slices ({", ".join(f"{f}={LAY[f][0]}-:{LAY[f][1]}" for f in sorted(used))})')
print(f'E: {nE} EnableAccelerator branches emptied ({nEl} dead lines; EnableAccelerator = RVV = 0)')
print(f'A: {nA} empty-branch ";" removed   B: {nB} signal-based widths -> constants   C: {nC} functions moved')

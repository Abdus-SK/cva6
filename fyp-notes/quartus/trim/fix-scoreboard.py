#!/usr/bin/env python3
"""Replace run-time-computed positions in the scoreboard with a choice among its 8 fixed entries.
  mem_q[(IDX * 443) + OFF -: W]  (read)  -> function: case (IDX) 0..7 on constant slices
  mem_n[(IDX * 443) + OFF -: W] = v;     -> for e in 0..7: if (IDX == e) mem_n[e*443 + OFF -: W] = v;
An IDX outside 0..7 writes nothing, as before. Only module scoreboard_* is changed.
Usage: fix-scoreboard.py in.v out.v"""
import re, sys
t = open(sys.argv[1]).read()
a = t.index('\nmodule scoreboard_') ; b = t.index('\nendmodule', a)
m = t[a:b]
N, S = 8, 443
STRIDE = " * (32'd443)"

def close(s, i):            # index of the ']' matching the '[' at i
    d = 0
    for j in range(i, len(s)):
        d += {'[': 1, ']': -1}.get(s[j], 0)
        if d == 0: return j
    sys.exit('ERROR: unbalanced brackets')

def parse(inner):
    """-> (idx expression, offset, width, direction) or None for a constant index"""
    if STRIDE not in inner: return None
    pre, post = inner.split(STRIDE, 1)
    if post.startswith('+:'):                                   # IDX * 443+:3 + (32'd440)
        mm = re.fullmatch(r"\+:3 \+ \(32'd440\)", post)
        if not mm: sys.exit('ERROR: unexpected form ' + inner)
        idx, off, w, d = pre, 0, 443, '+'
    else:                                                       # (IDX * 443) + (32'dOFF)[-:W]
        mm = re.fullmatch(r"\) \+ \(32'd(\d+)\)(?:-:(?:\(32'd(\d+)\)|32'h([0-9a-fA-F]+)))?", post)
        if not mm or not pre.startswith('('): sys.exit('ERROR: unexpected form ' + inner)
        idx, off = pre[1:], int(mm[1])
        w = int(mm[2]) if mm[2] else int(mm[3], 16) if mm[3] else 1
        d = '-'
    if re.fullmatch(r'i', idx.strip()): return None             # genvar / unrolled loop constant
    return idx, off, w, d

def slice_(name, e, off, w, d):
    lo = e * S + off
    if w == 1: return f'{name}[{lo}]'
    return f'{name}[{lo + w - 1}:{lo}]' if d == '+' else f'{name}[{lo}:{lo - w + 1}]'

def reads(s):               # rewrite every variable-index read of mem_q / mem_n inside s
    out, i = '', 0
    for mm in re.finditer(r'\bmem_[qn]\[', s):
        if mm.start() < i: continue
        j = close(s, mm.end() - 1)
        p = parse(s[mm.end():j])
        if not p: continue
        idx, off, w, d = p
        widths.add(w)
        vec = ', '.join(slice_(mm[0][:-1], e, off, w, d) for e in range(N - 1, -1, -1))
        out += s[i:mm.start()] + f'sel8_{w}({{{vec}}}, {reads(idx)})'
        i = j + 1
    return out + s[i:]

widths, nw, out = set(), 0, []
for line in m.split('\n'):
    mm = re.match(r'(\s*)(mem_[qn]|mem_q)\[', line)
    if mm:
        j = close(line, mm.end() - 1)
        p = parse(line[mm.end():j])
        rest = line[j + 1:]
        am = re.match(r'\s*(<=|=)(?!=)\s*(.*);\s*$', rest)
        if p and am:
            ind, name = mm[1], mm[2]
            idx, off, w, d = p
            idx, rhs, op = reads(idx), reads(am[2]), am[1]
            v = '_ws' if op == '<=' else '_wc'
            out.append(f'{ind}begin\n{ind}for ({v} = 0; {v} < {N}; {v} = {v} + 1)')
            lo = f'({v} * {S}) + {off}'
            tgt = f'{name}[{lo}]' if w == 1 else f'{name}[{lo}{d}:{w}]'
            out.append(f'{ind}\tif (({idx}) == {v}) {tgt} {op} {rhs};\n{ind}end')
            nw += 1
            continue
    out.append(reads(line))
m = '\n'.join(out)
funcs = '\tinteger _wc;\n\tinteger _ws;\n'
for w in sorted(widths):
    funcs += (f'\tfunction automatic [{w-1}:0] sel8_{w};\n\t\tinput [{8*w-1}:0] v;\n\t\tinput [31:0] idx;\n'
              f'\t\tcase (idx)\n' + ''.join(f"\t\t\t32'd{e}: sel8_{w} = v[{e*w+w-1}:{e*w}];\n" for e in range(8)) +
              f"\t\t\tdefault: sel8_{w} = {{{w}{{1'bx}}}};\n\t\tendcase\n\tendfunction\n")
mark = '\treg [3543:0] mem_n;\n'
if m.count(mark) != 1: sys.exit('ERROR: mem_n declaration not found')
m = m.replace(mark, mark + funcs)
left = [x for x in re.finditer(r'\bmem_[qn]\[', m) if parse(m[x.end():close(m, x.end()-1)])]
if left: sys.exit('ERROR: variable positions left: %d' % len(left))
open(sys.argv[2], 'w').write(t[:a] + m + t[b:])
print(f'rewrote {nw} writes; read selectors for widths {sorted(widths)}')

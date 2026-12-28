#!/usr/bin/env python3
"""Same rewrite as fix-scoreboard.py for the D-cache write buffer and the store buffer:
a run-time-computed position NAME[(IDX * STRIDE) + REST] becomes a choice among the fixed entries.
  read  -> function: case (IDX) 0..N-1 on constant slices
  write -> for e in 0..N-1: if (IDX == e) NAME[(e*STRIDE) + REST] = rhs;
An IDX outside 0..N-1 writes nothing, as before. Usage: fix-buffers.py in.v out.v"""
import re, sys
TARGETS = [('wt_dcache_wbuffer', {'wbuffer_q': (214, 8), 'wbuffer_d': (214, 8)}),
           ('store_buffer', {n: (140, 4) for n in ('speculative_queue_q', 'speculative_queue_n',
                                                   'commit_queue_q', 'commit_queue_n')})]
LOOPVARS = {'i', 'j', 'k'}

def die(msg): sys.exit('ERROR: ' + msg)

def match(s, i, o, c):                  # index of the bracket closing the one at i
    d = 0
    for j in range(i, len(s)):
        d += (s[j] == o) - (s[j] == c)
        if d == 0: return j
    die('unbalanced: ' + s[i:i+80])

def drop_const_ternary(s):              # ((32'dA) >= 0 ? X : Y) is always X: sv2v's range direction test
    while True:
        m = re.search(r"\(\(32'd\d+\) >= 0 \? ", s)
        if not m: return s
        end = match(s, m.start(), '(', ')')
        body = s[m.end():end]
        d = 0
        for j, ch in enumerate(body):
            d += (ch in '([') - (ch in ')]')
            if d == 0 and body[j:j+3] == ' : ': break
        else: die('ternary without ":" ' + s[m.start():end+1])
        s = s[:m.start()] + '(' + body[:j] + ')' + s[end+1:]

def number(e):                          # evaluate a constant width such as (32'd53), 32'h8, 2
    e = re.sub(r"(\d+)'d(\d+)", r'\2', e)
    e = re.sub(r"(\d+)'h([0-9a-fA-F]+)", lambda m: str(int(m[2], 16)), e)
    if not re.fullmatch(r'[\d\s()+*-]+', e): die('width is not constant: ' + e)
    return eval(e)

def top_level_range(s):                 # position of a +: or -: that is outside all brackets
    d = 0
    for j, ch in enumerate(s):
        d += (ch in '([') - (ch in ')]')
        if d == 0 and s[j:j+2] in ('+:', '-:'): return j
    return None

def parse(inner, stride):
    """-> (idx, rest, direction, width) or None for a constant index"""
    inner = drop_const_ternary(inner)
    r = top_level_range(inner)
    base, d, w = (inner, '', 1) if r is None else (inner[:r], inner[r], number(inner[r+2:]))
    lead = "(32'd0) + ("             # form (32'd0) + (IDX * STRIDE): same as (IDX * STRIDE)
    if base.startswith(lead): base = base[len(lead)-1:]
    m = re.search(r" \* \(32'd%d\)" % stride, base)
    if not m: die('no stride %d in index: %s' % (stride, inner))
    pre, post = base[:m.start()], base[m.end():]
    opens = 0
    while pre.startswith('(') and pre.count('(') > pre.count(')'):
        pre = pre[1:]; opens += 1
    idx = pre.strip()
    if idx in LOOPVARS or re.fullmatch(r'\(?_gv_\w+\)?', idx): return None
    rest = post
    for _ in range(opens):               # drop the ')' that closed the dropped '('
        k = 0; depth = 0
        for k, ch in enumerate(rest):
            if ch == '(': depth += 1
            elif ch == ')':
                if depth == 0: break
                depth -= 1
        rest = rest[:k] + rest[k+1:]
    rest = rest.strip()
    if rest and not rest.startswith('+'): die('unexpected form: ' + inner)
    if idx.count('(') != idx.count(')'): die('unbalanced index: ' + inner)
    return idx, rest, d, w

def ref(name, e, stride, rest, d, w):
    lo = f'({e} * {stride}) {rest}'.rstrip()
    return f'{name}[{lo}]' if not d else f'{name}[{lo}{d}:{w}]'

src = open(sys.argv[1]).read()
for prefix, names in TARGETS:
    mm = re.search(r'^module ' + prefix + r'(?:_[0-9A-F]{5})* \(.*?^endmodule$', src, re.S | re.M)
    if not mm: die('module not found: ' + prefix)
    mod = mm[0]
    NAME = re.compile(r'\b(' + '|'.join(names) + r')\[')
    widths, nw, nr, uid = set(), 0, 0, 0

    def variable(name, inner):
        if not re.search(r" \* \(32'd%d\)" % names[name][0], inner): return None
        return parse(inner, names[name][0])

    def reads(s):
        global nr
        out, i = '', 0
        for m in NAME.finditer(s):
            if m.start() < i: continue
            j = match(s, m.end() - 1, '[', ']')
            p = variable(m[1], s[m.end():j])
            if not p: continue
            idx, rest, d, w = p
            S, N = names[m[1]]
            widths.add((N, w)); nr += 1
            vec = ', '.join(ref(m[1], e, S, rest, d, w) for e in range(N - 1, -1, -1))
            out += s[i:m.start()] + f'sel{N}_{w}({{{vec}}}, {reads(idx)})'
            i = j + 1
        return out + s[i:]

    out = []
    for line in mod.split('\n'):
        m = re.match(r'(\s*)(?:if \(.*\) )?', line)
        w0 = NAME.match(line, len(line) - len(line.lstrip()))
        if w0 and not re.match(r'\s*(wire|reg|input|output)\b', line):
            j = match(line, w0.end() - 1, '[', ']')
            am = re.match(r'\s*(<=|=)(?!=)\s*(.*);\s*$', line[j+1:])
            p = variable(w0[1], line[w0.end():j]) if am else None
            if p:
                ind = line[:len(line) - len(line.lstrip())]
                idx, rest, d, w = p
                S, N = names[w0[1]]
                uid += 1; nw += 1; v = f'_e{uid}'
                out += [f'{ind}begin : _wr{uid}', f'{ind}\tinteger {v};',
                        f'{ind}\tfor ({v} = 0; {v} < {N}; {v} = {v} + 1)',
                        f'{ind}\t\tif (({reads(idx)}) == {v}) {ref(w0[1], v, S, rest, d, w)} {am[1]} {reads(am[2])};',
                        f'{ind}end']
                continue
        out.append(reads(line))
    mod = '\n'.join(out)
    funcs = ''
    for N, w in sorted(widths):
        funcs += (f'\tfunction automatic [{w-1}:0] sel{N}_{w};\n\t\tinput [{N*w-1}:0] v;\n\t\tinput [31:0] idx;\n\t\tcase (idx)\n'
                  + ''.join(f"\t\t\t32'd{e}: sel{N}_{w} = v[{e*w+w-1}:{e*w}];\n" for e in range(N))
                  + f"\t\t\tdefault: sel{N}_{w} = {{{w}{{1'bx}}}};\n\t\tendcase\n\tendfunction\n")
    decl = [m for m in re.finditer(r'^\treg [^\n]*?\b(?:' + '|'.join(names) + r')\b[^\n]*;\n', mod, re.M)]
    if len(decl) != len(names): die('declarations not found in ' + prefix)
    at = max(m.end() for m in decl)
    mod = mod[:at] + funcs + mod[at:]
    src = src[:mm.start()] + mod + src[mm.end():]
    print(f'{prefix}: rewrote {nw} writes and {nr} reads')
open(sys.argv[2], 'w').write(src)

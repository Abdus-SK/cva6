#!/usr/bin/env python3
"""Shrink sv2v output by doing its constant arithmetic in advance.
Usage:
  fold-consts.py in.v out.v                       (pass 1, right after sv2v)
  fold-consts.py in.v out.v --cfg cfg_value.txt   (pass 2, after fix-quartus.py)

Pass 1: every *config_pkg_NrMaxRules name -> 16 (check_nrmax.py proves each one is always
        set to config_pkg::NrMaxRules = 16).
--cfg : every slice of a CVA6Cfg parameter, e.g. CVA6Cfg[17107-:32] or x_CVA6Cfg[16467],
        is replaced by its value from cfg_value.txt (written by cfg-value.py), as a sized
        unsigned literal such as 32'h10 or 1'h0 (not inside a function that declares its own
        local variable of that name, like build_config's input CVA6Cfg). Before that, the script checks that every
        [17269:0] *CVA6Cfg parameter of every module instance is passed down by name from the
        top-level CVA6Cfg (so all of them hold the same value).
Both:   every bracket group (...) that contains only constants and + - * / % < <= > >= == !=
        && || ! ?: is evaluated and replaced by its value, kept in brackets. Verilog's
        width and signed/unsigned rules are respected: a group is folded only if no step
        goes negative or overflows its width (so the result cannot depend on context);
        unsigned results stay sized (e.g. (32'd64)). A bracket that belongs to a call or
        port, like f(...) or .X(...), is never touched. Same for an index like [A + B-:W].
The hardware described does not change."""
import re, sys
args = sys.argv[1:]
cfgfile = None
if '--cfg' in args:
    k = args.index('--cfg'); cfgfile = args[k+1]; del args[k:k+2]
src, dst = args
NAME = re.compile(r'(?<![.\w$])\w*config_pkg_NrMaxRules\b(?!\s*=(?!=))')
TOK = re.compile(r"\s*(\d+'[sS]?[dDhHbB][0-9a-fA-F_]+|\d+|>=|<=|==|!=|&&|\|\||[-+*/%<>?:()!])")
LIT = re.compile(r"(\d+)'([sS]?)([dDhHbB])([0-9a-fA-F_]+)$")
class Bad(Exception): pass
def ok(v, w, s):
    return v is None or (0 <= v < (1 << (w - 1 if s else w)))
def evaluate(text):
    toks = TOK.findall(text)
    if ''.join(toks).replace(' ', '') != text.replace(' ', ''): raise Bad
    pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def take():
        if pos[0] >= len(toks): raise Bad
        t = toks[pos[0]]; pos[0] += 1; return t
    def mk(v, w, s):  # value None = poisoned (wrapped/negative); type still tracked
        return (v if ok(v, w, s) else None, w, s)
    def prim():
        t = take()
        if t == '(':
            r = cond()
            if take() != ')': raise Bad
            return r
        if t == '-':
            v, w, s = prim(); return mk(None if v is None else -v, w, s)
        if t == '!':
            v, w, s = prim(); return (None if v is None else int(v == 0), 1, False)
        if t.isdigit(): return mk(int(t), 32, True)
        m = LIT.match(t)
        if m:
            w = int(m.group(1)); base = {'d':10,'h':16,'b':2}[m.group(3).lower()]
            return mk(int(m.group(4).replace('_',''), base), w, bool(m.group(2)))
        raise Bad
    def binop(a, b, f):
        (va, wa, sa), (vb, wb, sb) = a, b
        w, s = max(wa, wb), sa and sb
        if va is None or vb is None: return (None, w, s)
        return mk(f(va, vb), w, s)
    def mul():
        r = prim()
        while peek() in ('*', '/', '%'):
            op = take(); b = prim()
            if op == '*': r = binop(r, b, lambda x, y: x * y)
            elif b[0] == 0: r = (None, max(r[1], b[1]), r[2] and b[2])
            else: r = binop(r, b, (lambda x, y: x // y) if op == '/' else (lambda x, y: x % y))
        return r
    def add():
        r = mul()
        while peek() in ('+', '-'):
            op = take(); b = mul()
            r = binop(r, b, (lambda x, y: x + y) if op == '+' else (lambda x, y: x - y))
        return r
    def cmp(r, b, f):
        if r[0] is None or b[0] is None: return (None, 1, False)
        return (int(f(r[0], b[0])), 1, False)
    def rel():
        r = add()
        while peek() in ('<', '<=', '>', '>='):
            op = take(); b = add()
            r = cmp(r, b, {'<': lambda x, y: x < y, '<=': lambda x, y: x <= y,
                           '>': lambda x, y: x > y, '>=': lambda x, y: x >= y}[op])
        return r
    def eq():
        r = rel()
        while peek() in ('==', '!='):
            op = take(); b = rel()
            r = cmp(r, b, (lambda x, y: x == y) if op == '==' else (lambda x, y: x != y))
        return r
    def land():
        r = eq()
        while peek() == '&&':
            take(); b = eq(); r = cmp(r, b, lambda x, y: bool(x) and bool(y))
        return r
    def lor():
        r = land()
        while peek() == '||':
            take(); b = land(); r = cmp(r, b, lambda x, y: bool(x) or bool(y))
        return r
    def cond():
        c = lor()
        if peek() == '?':
            take(); a = cond()
            if take() != ':': raise Bad
            b = cond()
            w, s = max(a[1], b[1]), a[2] and b[2]
            if c[0] is None: return (None, w, s)
            v = a[0] if c[0] else b[0]
            return mk(v, w, s)
        return c
    r = cond()
    if pos[0] != len(toks) or r[0] is None: raise Bad
    return r
def lit(r):
    v, w, s = r
    if s and w == 32: return str(v)
    return f"{w}'{'s' if s else ''}d{v}"
CHARS = set("0123456789abcdefABCDEF'sSdDhHbB_ +-*/%<>=!?:&|()")
def fold(s):
    pairs, stack = {}, []
    for i, ch in enumerate(s):
        if ch == '(': stack.append(i)
        elif ch == ')' and stack: pairs[stack.pop()] = i
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch == '(' and i in pairs:
            j = pairs[i]
            prev = s[i-1] if i else ' '
            inner = s[i+1:j]
            if not (prev.isalnum() or prev in "_$#@'.") and set(inner) <= CHARS and any(c.isdigit() for c in inner):
                try:
                    out.append('(' + lit(evaluate(inner)) + ')'); i = j + 1; continue
                except (Bad, IndexError, ValueError):
                    pass
        out.append(ch); i += 1
    return ''.join(out)
IDX = re.compile(r"\[([0-9a-fA-F'sSdDhHbB_ +*/%()\-]+?)(?=-:|\+:|\]|:)")
def fold_idx(m):
    try:
        v = evaluate(m.group(1))[0]
        return '[' + str(v)
    except (Bad, IndexError, ValueError):
        return m.group(0)
# ---- optional: CVA6Cfg values
CFGSLICE = None
if cfgfile:
    total, hexval = open(cfgfile).read().split()[:2]
    total = int(total); V = int(hexval, 16)
    text = open(src).read()
    # check: every [total-1:0] *CVA6Cfg parameter is always passed down by name from a parent's one
    params = {}
    mod = None; cur = None; insts = []; bad = 0
    for line in text.split('\n'):
        if line.startswith('module '): mod = re.match(r'module (\w+)', line).group(1); params.setdefault(mod, set()); continue
        if line.startswith('endmodule'): mod = None; continue
        if mod is None: continue
        s = line[:400]
        m = re.match(r'\s*parameter \[' + str(total-1) + r':0\] (\w*CVA6Cfg)\b', s)
        if m: params[mod].add(m.group(1)); continue
        if cur is None:
            m = re.match(r'\t+(\w+) #\($', s)
            if m: cur = [mod, m.group(1), {}]; continue
            m = re.match(r'\t+(\w+) (\w+)\($', s)
            if m: insts.append((mod, m.group(1), {}))
        else:
            m = re.match(r'\s*\.(\w+)\(([^()]*)\)', s)
            if m: cur[2][m.group(1)] = m.group(2); continue
            if re.match(r'\s*\) \w+', s): insts.append(tuple(cur)); cur = None
    for parent, child, ov in insts:
        for p in params.get(child, ()):
            if ov.get(p) not in params.get(parent, ()):
                bad += 1; print('CFG NOT PASSED BY NAME:', parent, '->', child, p, ov.get(p))
    if 'CVA6Cfg' not in params.get('cva6', ()): sys.exit('ERROR: top module cva6 has no CVA6Cfg parameter')
    if bad: sys.exit(f'ERROR: {bad} CVA6Cfg parameters not passed down by name; --cfg not applied')
    names = set().union(*params.values())
    print(f'cfg check: {len(names)} CVA6Cfg parameter names, {len(insts)} instances, all passed down by name')
    CFGSLICE = re.compile(r'(?<![.\w$])(' + '|'.join(sorted(names, key=len, reverse=True)) + r')\[([^\[\]:]+?)(?:(-:|\+:|:)([^\[\]:]+?))?\]')
    del text
def cval(t):
    v, w, s = evaluate(t.strip()); return v
SHADOW = set()     # names re-declared locally inside the current function (e.g. build_config's input CVA6Cfg)
DECL = re.compile(r'^\s+(?:input|output|inout|reg|wire|integer)\b[^;]*?\b(\w+)\s*;')
def cfgsub(m):
    if m.group(1) in SHADOW: return m.group(0)
    try:
        a = cval(m.group(2))
        if m.group(3) is None: hi, w = a, 1
        elif m.group(3) == '-:': hi, w = a, cval(m.group(4))
        elif m.group(3) == '+:': w = cval(m.group(4)); hi = a + w - 1
        else: hi, w = a, a - cval(m.group(4)) + 1
    except (Bad, IndexError, ValueError):
        return m.group(0)          # index is not a constant: leave it (not counted)
    if not (0 < w and 0 <= hi - w + 1 and hi < total): return m.group(0)
    global nsub
    nsub += 1
    v = (V >> (hi - w + 1)) & ((1 << w) - 1)
    return f"{w}'h{v:x}"
before = after = nsub = 0
infunc = False
with open(src) as fi, open(dst, 'w') as fo:
    for line in fi:
        before += len(line)
        if 'NrMaxRules' in line: line = NAME.sub('16', line)
        if re.match(r'\s*function\b', line): SHADOW.clear(); infunc = True
        elif re.match(r'\s*endfunction\b', line): SHADOW.clear(); infunc = False
        elif infunc:
            dm = DECL.match(line)
            if dm: SHADOW.add(dm.group(1))
        for _ in range(60):
            new = line
            if CFGSLICE is not None and 'CVA6Cfg[' in new:
                new = CFGSLICE.sub(cfgsub, new)
            new = IDX.sub(fold_idx, fold(new)) if '(' in new or '[' in new else new
            if new == line: break
            line = new
        after += len(line); fo.write(line)
if CFGSLICE is not None: print(f'{nsub:,} CVA6Cfg slices replaced by their values')
print(f'{before:,} -> {after:,} bytes')

import re, sys, collections
f = sys.argv[1]
mod = None
decl = collections.defaultdict(dict)      # module -> {name: 'param'|'local:<val>'}
insts = []                                # (parent, child, set(overrides), {ovr: value})
P = re.compile(r'\s*(parameter|localparam)\b[^=]*?\b(\w*config_pkg_NrMaxRules)\s*=\s*([^;]*);')
cur = None
with open(f) as fh:
    for line in fh:
        if line.startswith('module '):
            mod = re.match(r'module (\w+)', line).group(1); continue
        if line.startswith('endmodule'): mod = None; continue
        if mod is None: continue
        s = line[:300]
        m = P.match(s)
        if m: decl[mod][m.group(2)] = (m.group(1), m.group(3)); continue
        if cur is None:
            m = re.match(r'\t+(\w+) #\($', s)
            if m: cur = [mod, m.group(1), {}]; continue
            m = re.match(r'\t+(\w+) (\w+)\($', s)
            if m and m.group(1) not in ('module','function','task','always','assign','if','for','case','begin'):
                insts.append((mod, m.group(1), {}))
        else:
            m = re.match(r'\s*\.(\w+)\(([^()]*)\)', s)
            if m: cur[2][m.group(1)] = m.group(2); continue
            if re.match(r'\s*\) \w+', s): insts.append(tuple(cur)); cur = None
mods_with = {m for m in decl if any(k=='parameter' for k,_ in decl[m].values())}
print('modules declaring overridable NrMaxRules params:', len(mods_with))
print('localparam values:', collections.Counter(v for m in decl for k,v in decl[m].values() if k=='localparam'))
bad = 0
for parent, child, ov in insts:
    if child not in decl: continue
    for name,(kind,_) in decl[child].items():
        if kind != 'parameter': continue
        if name not in ov: bad += 1; print('NOT OVERRIDDEN', parent, '->', child, name); continue
        src = ov[name]
        if src not in decl[parent]: bad += 1; print('UNKNOWN SOURCE', parent, child, name, src)
print('instances checked:', len(insts), 'problems:', bad)
print('top cva6 decls:', decl.get('cva6'))

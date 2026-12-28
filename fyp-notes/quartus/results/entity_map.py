#!/usr/bin/env python3
# Per-block ALUTs/registers/DSP from Quartus synthesis reports, side by side: entity_map.py a.map.rpt b.map.rpt
import sys,re
def read(p):
    L=open(p,errors='replace').read().split('\n')
    i=next(k for k,l in enumerate(L) if l.startswith('; Analysis & Synthesis Resource Utilization by Entity'))
    hdr=None; out={}; stack=[]
    for l in L[i+1:]:
        if l.startswith('; Compilation Hierarchy Node'): hdr=[c.strip() for c in l.split(';')[1:-1]]; continue
        if not hdr: continue
        if not l.startswith(';'):
            if l.startswith('+') : continue
            break
        c=l.split(';')[1:-1]; name=c[0]; d=(len(name)-len(name.lstrip())-1)//3
        short=re.sub(r'_[0-9A-F]{5}_[0-9A-F]{5}','',name.strip().lstrip('|')).split(':')[-1].rstrip('|')
        stack[d:]=[short]
        if d>3: continue
        g=lambda k: int(c[next(n for n,h in enumerate(hdr) if h.startswith(k))].strip().split(' (')[0])
        out['/'.join(stack[:d+1])]=(d,short,g('Combinational ALUTs'),g('Dedicated Logic Registers'),g('DSP'))
    return out
a,b=read(sys.argv[1]),read(sys.argv[2])
keys=list(a)+[k for k in b if k not in a]
print(f"{'block':52} {'orig ALUT':>9} {'trim ALUT':>9} {'orig reg':>8} {'trim reg':>8} {'orig DSP':>8} {'trim DSP':>8}")
for k in keys:
    x=a.get(k); y=b.get(k); d,s=(x or y)[:2]
    f=lambda r,i: str(r[i]) if r else '-'
    print(f"{('  '*d+s)[:52]:52} {f(x,2):>9} {f(y,2):>9} {f(x,3):>8} {f(y,3):>8} {f(x,4):>8} {f(y,4):>8}")

#!/usr/bin/env python3
# Per-block table from a Quartus fit report: entity.py output_files/b.fit.rpt [max_depth]
import sys,re
L=open(sys.argv[1],errors='replace').read().split('\n'); depth=int(sys.argv[2]) if len(sys.argv)>2 else 2
i=next(k for k,l in enumerate(L) if l.startswith('; Fitter Resource Utilization by Entity'))
hdr=None
print(f"{'block':60} {'ALMs':>9} {'ALUTs':>9} {'regs':>8} {'M10K':>5} {'DSP':>4}")
for l in L[i+1:]:
    if l.startswith('; Compilation Hierarchy Node'):
        hdr=[c.strip() for c in l.split(';')[1:-1]]; continue
    if not hdr or not l.startswith(';'):
        if hdr and l.startswith('Note'): break
        continue
    c=l.split(';')[1:-1]
    name=c[0]; d=(len(name)-len(name.lstrip())-1)//3
    if d>depth: continue
    g=lambda k: c[next(n for n,h in enumerate(hdr) if h.startswith(k))].strip().split(' (')[0]
    short=re.sub(r'_[0-9A-F]{5}_[0-9A-F]{5}','',name.strip().lstrip('|')).split(':')[-1]
    print(f"{('  '*d+short)[:60]:60} {g('ALMs needed'):>9} {g('Combinational ALUTs'):>9} {g('Dedicated Logic Registers'):>8} {g('M10Ks'):>5} {g('DSP Blocks'):>4}")

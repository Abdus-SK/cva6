# Simulator-only preparation: break very long lines and drop dead zero-width statements. usage: in out
import sys,re
out=[]
for l in open(sys.argv[1]):
    l=re.sub(r"_sv2v_strm_[0-9A-F]+_out\[0\+:\((32|32'd64)\) % 8\] = _sv2v_strm_[0-9A-F]+_inp\[_sv2v_strm_[0-9A-F]+_idx\+:\((32|32'd64)\) % 8\];",';',l)
    if len(l)>4000:
        assert '"' not in l and '//' not in l
        cur=[];n=0
        for tok in l.rstrip('\n').split(' '):
            cur.append(tok);n+=len(tok)+1
            if n>2000: out.append(' '.join(cur)+'\n');cur=[];n=0
        out.append(' '.join(cur)+'\n')
    else: out.append(l)
open(sys.argv[2],'w').write(''.join(out))

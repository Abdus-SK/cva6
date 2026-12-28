import re,glob,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def g(f,k):
    try: m=re.search(r'^\s*[;]?\s*%s\s*[:;]\s*([^;\n]+)'%re.escape(k),open(f).read(),re.M)
    except FileNotFoundError: return '-'
    return m.group(1).strip() if m else '-'
for b in sys.argv[1:] or sorted(d for d in os.listdir('.') if os.path.isdir(d)):
    ms,fs=f'{b}/output_files/{b}.map.summary',f'{b}/output_files/{b}.fit.summary'
    print(b,'| map: est ALMs',g(f'{b}/output_files/{b}.map.rpt','Estimate of Logic utilization (ALMs needed)'),'| regs',g(ms,'Total registers'),'| bits',g(ms,'Total block memory bits'),'| DSP',g(ms,'Total DSP Blocks'))
    print(b,'| fit:',g(fs,'Fitter Status')[:12],'| ALMs',g(fs,'Logic utilization (in ALMs)'),'| regs',g(fs,'Total registers'),'| M10K',g(fs,'Total RAM Blocks'),'| DSP',g(fs,'Total DSP Blocks'),'| vpins',g(fs,'Total virtual pins'))

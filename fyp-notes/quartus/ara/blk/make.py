# One Quartus project per Ara block: fixed.v with that module's parameter defaults set to the
# values it gets inside Ara (read from blk/ara.xml), all ports but the clock as virtual pins.
import re, os, xml.etree.ElementTree as ET
root=ET.parse('blk/ara.xml').getroot()
src=open('fixed.v').read()
blocks=dict(vrf='vector_regfile_', lane_seq='lane_sequencer_', op_req='operand_requester_', op_queues='operand_queues_stage_',
  sequencer='ara_sequencer_', dispatcher='ara_dispatcher_', vldu='vldu_', vstu='vstu_', addrgen='addrgen_', vlsu='vlsu_',
  sldu='sldu_9C', masku='masku_81579', valu='valu_', vmfpu='vmfpu_', lane='lane$')
import sys
for b,pat in [(k,blocks[k]) for k in (sys.argv[1:] or blocks)]:
    m=next(m for m in root.iter('module') if re.match(pat,m.get('origName')))
    name=m.get('origName')
    vals={v.get('origName') or v.get('name'): v.find('const').get('name') for v in m.findall('var') if v.get('param')=='true'}
    mm=re.search(r'^module %s\b.*?^endmodule'%name, src, re.M|re.S); body=mm.group(0)
    for p,c in vals.items():
        body,n=re.subn(r'^(\s*parameter\b[^\n=]*?\b%s\s*=)[^\n]*;'%re.escape(p), lambda x:x.group(1)+' '+c+';', body, flags=re.M)
        assert n==1,(b,p,n)
    os.makedirs('blk/'+b,exist_ok=True)
    open(f'blk/{b}/{b}.v','w').write(src[:mm.start()]+body+src[mm.end():])
    nofn=re.sub(r'^\s*function\b.*?^\s*endfunction','',body,flags=re.M|re.S)
    ports=re.findall(r'^\s*(?:input|output)\b[^;\n]*?(\w+);',nofn,re.M)
    q=['set_global_assignment -name FAMILY "Cyclone V"','set_global_assignment -name DEVICE 5CSXFC6D6F31C6',
       f'set_global_assignment -name TOP_LEVEL_ENTITY {name}',f'set_global_assignment -name SYSTEMVERILOG_FILE {b}.v',
       'set_global_assignment -name SDC_FILE ../../a.sdc','set_global_assignment -name NUM_PARALLEL_PROCESSORS 4',
       'set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files']
    q+=[f'set_instance_assignment -name VIRTUAL_PIN ON -to {p}*' for p in ports if p!='clk_i']
    open(f'blk/{b}/{b}.qsf','w').write('\n'.join(q)+'\n'); open(f'blk/{b}/{b}.qpf','w').write(f'PROJECT_REVISION = "{b}"\n')
    print(b,name,len(vals),'params',len(ports),'ports')

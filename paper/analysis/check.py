import re,json,glob
R='/home/claude/orion2809/oscc/docs/portability/'; old=''.join(open(R+f).read() for f in ('MANUSCRIPT.md','SUPPLEMENT.md','PAPER_NUMBERS.md','CONFIRMATION.md','evidence/scale_effect.txt'))
new=''
for f in glob.glob('/home/user/an/r*.json')+glob.glob('/home/user/an/cloud_confirm.json'): new+=open(f).read()
nums=lambda t:set(re.findall(r'\d+\.\d+',t)); O=nums(old); Nw=[float(x) for x in nums(new)]
s=open('/mnt/project-files/oscc-paper/source/MANUSCRIPT.src.md').read(); s=s.split('## References')[0]
for i,l in enumerate(s.split('\n'),1):
    for m in re.finditer(r'\d+\.\d+',l):
        x=m.group(); d=len(x.split('.')[1])
        if x in O: continue
        hit=any(round(v,d)==float(x) for v in Nw)
        print(('new ' if hit else 'MISSING'),i,x,'…'+l[max(0,m.start()-45):m.end()+15])

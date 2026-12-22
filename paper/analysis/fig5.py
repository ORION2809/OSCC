import json,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt,numpy as np
INK,INK2,GRID,AXIS="#191919","#666666","#e7e7e7","#c2c2c2"; BLUE,OR="#257de0","#f47230"
plt.rcParams.update({"font.family":["DejaVu Sans"],"font.size":7.5,"text.color":INK,"axes.labelcolor":INK2,"xtick.color":INK2,"ytick.color":INK2,"axes.edgecolor":AXIS,"axes.linewidth":.6})
b=json.load(open('/home/user/an/r11full.json')); N=['10','20','40','80','160']
P=[('cptac','CPTAC, normal'),('T sinai normal against OSCC','SinaiU-OMP, normal'),('alexandria 100x','Alexandria 100×, normal'),('gumed, non-tumour against carcinoma','Gdańsk, non-neoplastic'),('T gumed benign','Gdańsk, benign tumours'),('T sinai normal and benign lesions against OSCC','SinaiU-OMP, normal and benign')]
fig,ax=plt.subplots(2,3,figsize=(7.1,4.6),sharex=True,sharey=True)
for a,(k,t) in zip(ax.flat,P):
    v=b[k]; n=[m for m in N if m in v['by_n']]; x=[N.index(m) for m in n]
    a.fill_between(x,[v['by_n'][m][1] for m in n],[min(1,v['by_n'][m][2]) for m in n],color=OR,alpha=.15,lw=0)
    a.axhline(v['method'],color=INK2,ls=(0,(4,3)),lw=1.2,zorder=2)
    for c,y in ((OR,[v['by_n'][m][0] for m in n]),(BLUE,[v['fused'][m] for m in n])): a.plot(x,y,color=c,lw=2,marker='o',ms=6,mec='white',mew=1.1,zorder=3)
    a.set_title(t,loc='left',fontsize=8,color=INK); a.set_ylim(.6,1.01); a.set_xlim(-.3,4.3); a.set_xticks(range(5),N); a.tick_params(length=0); a.grid(axis='y',color=GRID,lw=.6); a.set_axisbelow(True)
    for s in ('top','right'): a.spines[s].set_visible(False)
fig.supxlabel('labelled images of the target laboratory (half carcinoma)',fontsize=8,color=INK2); fig.supylabel('AUROC',fontsize=8,color=INK2)
from matplotlib.lines import Line2D
fig.legend(handles=[Line2D([],[],color=OR,lw=2,marker='o',ms=6,mec='white',label='local labels only (band: 5th to 95th percentile)'),Line2D([],[],color=BLUE,lw=2,marker='o',ms=6,mec='white',label='local labels + label-free ensemble'),Line2D([],[],color=INK2,lw=1.2,ls=(0,(4,3)),label='label-free method')],loc='upper center',ncol=3,frameon=False,fontsize=7.5)
fig.tight_layout(rect=(.01,.01,1,.94))
for e in ('png','pdf'): fig.savefig('/mnt/project-files/oscc-paper/source/figures/fig_labels.'+e,dpi=220)

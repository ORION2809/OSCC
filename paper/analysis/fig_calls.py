"""Figure 2 of the paper: share of images called carcinoma, by diagnosis (R25 and R27 results; the same figures as Tables S50 and S51)."""
import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
matplotlib.rcParams['font.family']='sans-serif'; matplotlib.rcParams['font.sans-serif']=['Liberation Sans','DejaVu Sans']; matplotlib.rcParams['pdf.fonttype']=42
H=Path(__file__).resolve().parent; a=json.load(open(H/'results/r25a.json'))['R25']; b=json.load(open(H/'results/r25b.json'))['R27']
BL,OR,GR,INK,MU='#2a78d6','#eb6834','#8a8a86','#1f1f1d','#5f5f5b'
P=[('T sinai','SinaiU-OMP (threshold from ten normal images)',[('carcinoma','Carcinoma (sensitivity)'),None,('ameloblastoma (plexiform)','Ameloblastoma'),('pleomorphic adenoma','Pleomorphic adenoma'),('odontogenic keratocyst','Odontogenic keratocyst'),None,('normal','Normal tissue')]),
   ('T gumed','Gdańsk (threshold from ten non-neoplastic slides)',[('carcinoma','Carcinoma (sensitivity)'),None,('benign jaw tumour','Benign odontogenic or jaw tumor'),('benign salivary tumour','Benign salivary gland tumor'),('other benign tumour','Other benign tumor'),('papilloma','Papilloma'),None,('other non-tumour lesion','Other non-neoplastic lesion'),('inflamed tonsil or throat','Inflamed tonsil or pharynx'),('cyst','Cyst')])]
fig,ax=plt.subplots(2,1,figsize=(7,5.6),dpi=300,gridspec_kw={'height_ratios':[7,10]},sharex=True)
for x,(k,t,L) in zip(ax,P):
    y=0; tk=[]; lb=[]
    for r in L:
        if r is None: y+=.45; continue
        q,n=r; v=b[k][q]; m,lo,hi=[100*z for z in v['normal or non-neoplastic']]
        x.plot([lo,hi],[y,y],color=BL,lw=2,solid_capstyle='round',zorder=2)
        x.plot(100*a[f'{k}, indomain'][q][0],y+.27,'s',ms=5,color=GR,zorder=3,mec='white',mew=.6,clip_on=False)
        x.plot(100*a[f'{k}, pooled_st'][q][0],y-.27,'D',ms=5,color=OR,zorder=3,mec='white',mew=.6,clip_on=False)
        x.plot(m,y,'o',ms=7.5,color=BL,zorder=4,mec='white',mew=.8,clip_on=False)
        x.text(103.5,y,f'{m+1e-9:.0f}%',va='center',ha='left',fontsize=8,color=INK)
        tk.append(y); lb.append(f"{n}  ·  {v['images']}"+(f"/{v['cases']}" if k=='T gumed' else '')); y+=1
    x.set_yticks(tk,lb,fontsize=8,color=INK); x.set_ylim(y-.45,-.6); x.set_xlim(0,100); x.set_xticks(range(0,101,20)); x.tick_params(length=0,labelsize=8,colors=INK); x.xaxis.set_tick_params(labelbottom=True)
    x.grid(axis='x',color='#e4e4e0',lw=.6); x.set_axisbelow(True)
    for s in x.spines.values(): s.set_visible(False)
    x.set_title(t,fontsize=9,loc='left',color=INK,fontweight='bold',pad=5)
ax[1].set_xlabel('images called carcinoma, %',fontsize=8.5,color=MU)
h=[plt.Line2D([],[],marker='o',color=BL,lw=2,ms=7,mec='white'),plt.Line2D([],[],marker='D',color=OR,lw=0,ms=5.5,mec='white'),plt.Line2D([],[],marker='s',color=GR,lw=0,ms=5.5,mec='white')]
fig.legend(h,['label-free method (line: 95% interval)','pooled classifier with self-training','in-domain model'],loc='upper center',ncol=3,frameon=False,fontsize=8,bbox_to_anchor=(.5,1.0),handletextpad=.5,columnspacing=1.8)
fig.subplots_adjust(left=.305,right=.94,top=.915,bottom=.075,hspace=.25)
for e in('png','pdf'): fig.savefig(H.parent/f'source/figures/fig_calls.{e}')

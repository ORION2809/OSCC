import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch as F
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Liberation Sans','DejaVu Sans'],'pdf.fonttype':42})
INK,INK2,AX='#191919','#555555','#c2c2c2'
R=[("DEVELOPMENT, EACH LABORATORY LEFT OUT IN TURN",None,None,None),
("Rahman","1,224 images","30 duplicates or images under both labels","1,194: 100× 85 / 436; 400× 190 / 483"),
("ORCHID","14,705 images","11,882 beyond 20 random images\nper patient","2,823: normal 280, OSMF 579 / 1,964"),
("TCGA","791 frozen-section slides","580 not selected (see legend)\n6 without enough tissue tiles","205: 35 / 170 (74 of the mouth)"),
("NDB-UFES","237 images","89 leukoplakia with dysplasia (Table S30)","148: fine 28 / 46; coarse 29 / 45"),
("OCDC","1,020 patches","137 with less than a quarter tumor\n(Table S34)","883: 569 / 314"),
("Alexandria, first part","542 images at 400×","none","542: 480 / 62"),
("PRE-SPECIFIED TESTS, SCORED ONCE",None,None,None),
("Alexandria, remainder","1,236 images","none","100×: 424 / 421\n400×: 391 further carcinomas"),
("CPTAC","390 slides","209 not marked tumor or normal\n1 with too little tissue","180: 69 / 111 (53 of the mouth)"),
("SinaiU-OMP","300 images","9 without an estimable resolution","291: normal 71, benign 124 / 96"),
("Gdańsk catalog","566 slides","121 other malignancies","445: non-neoplastic 126, benign 168 / 151\n(27 of the mouth)")]
fig=plt.figure(figsize=(7.4,6.6)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,100); ax.set_ylim(0,100); ax.axis('off')
X=((18,17),(39,28),(71,28))
for (x,w),h in zip(X,("Available","Left out before scoring","Analyzed: non-malignant / carcinoma")): ax.text(x,96.5,h,fontsize=8,fontweight='bold',color=INK,va='center')
y=92
for n,a,b,c in R:
    if a is None: y-=1.2; ax.text(1.5,y,n,fontsize=7.4,color=INK2,va='center',fontweight='bold'); y-=6; continue
    ax.text(1.5,y,n.replace(', ',',\n'),fontsize=8.4,va='center',color=INK,fontweight='bold')
    for (x,w),t,fc,ec in zip(X,(a,b,c),('#ffffff','#f3f3f3','#e6f0fc'),(AX,'#f3f3f3','#84b9f3')):
        ax.add_patch(F((x,y-2.9),w,5.8,boxstyle='round,pad=0,rounding_size=0.8',fc=fc,ec=ec,lw=.8)); ax.text(x+1,y,t,fontsize=7.3,va='center',color=INK,linespacing=1.25)
    for x0,x1 in((35,39),(67,71)): ax.annotate('',(x1-.4,y),(x0+.4,y),arrowprops=dict(arrowstyle='-|>',color=INK2,lw=.8,mutation_scale=7))
    y-=7.5
for e in('png','pdf'): fig.savefig(f'/mnt/project-files/oscc-paper/source/figures/fig_flow.{e}',dpi=300)
print(y)

import numpy as np, json
z=np.load('/home/user/repo/docs/portability/evidence/confirm_cobra_scores.npz'); cls,fam,dx=z['cls'],z['family'],z['diagnosis']
G={'scc':cls=='carcinoma','benign':cls=='benign','adnexal':fam=='adnexal','epidermal':fam=='epidermal','nn':cls=='non-neoplastic','ifk':dx=='inverted follicular keratosis','sebK':dx=='seborrheic keratosis'}
arms={'A':z['A'],'B':z['B'],'C':z['C'],'D':z['D'],'in':z['trained_inside']}; nn=np.flatnonzero(G['nn']); out={}
for t in (.05,.10,.15):
    print('nn share',t)
    for a,s in arms.items():
        c=s>np.quantile(s[nn],1-t); print('  ',a,{k:round(100*c[m].mean(),1) for k,m in G.items()})
print('90% sens')
for a,s in arms.items(): c=s>=np.quantile(s[G['scc']],.1); print('  ',a,{k:round(100*c[m].mean(),1) for k,m in G.items()})
# c: decomposition of interval width
rng=np.random.default_rng(0); thr=lambda s,a:s[a].mean()+1.2816*s[a].std(ddof=1); n=len(cls); b=np.flatnonzero(G['benign'])
def d(a,j): return (arms['D'][j]>thr(arms['D'],a)).mean()-(arms['A'][j]>thr(arms['A'],a)).mean()
refs=[d(rng.choice(nn,10,replace=False),b) for _ in range(3000)]
fix=[d(nn,rng.choice(b,len(b))) for _ in range(3000)]
both=[d(rng.choice(nn,10,replace=False),rng.choice(b,len(b))) for _ in range(3000)]
for n_,v in(('refs only',refs),('slides only, all 80 refs',fix),('both',both)): print(n_,round(np.mean(v),3),np.percentile(v,[2.5,97.5]).round(3),'sd',round(np.std(v),3))
for k in (10,20,40): v=[d(rng.choice(nn,k,replace=False),rng.choice(b,len(b))) for _ in range(3000)]; print('n refs',k,np.percentile(v,[2.5,97.5]).round(3))
# d: where do groups lie
for a in 'AD':
    s=arms[a]; q=(np.argsort(np.argsort(s))+.5)/len(s); print(a,{k:np.percentile(100*q[m],[10,25,50,75,90,97]).round(0).tolist() for k,m in G.items()})

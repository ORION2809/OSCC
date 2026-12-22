# R2 R3 R4 R8 R9 (R1 separately) from base.pkl
import pickle,json,numpy as np,itertools,sys
from scipy.stats import rankdata
E='/home/claude/orion2809/oscc/docs/portability/evidence/'
d=pickle.load(open('base.pkl','rb')); rng=np.random.default_rng(0)
def auc(y,z):
    r=rankdata(z); p=y==1; n1=p.sum(); n0=len(y)-n1
    return (r[p].sum()-n1*(n1+1)/2)/(n1*n0)
def boot(y,g,zs,n=2000):
    # cases resampled within the class of their label mix: resample groups
    ug,inv=np.unique(g,return_inverse=True); idx=[np.flatnonzero(inv==i) for i in range(len(ug))]
    out=[]
    while len(out)<n:
        s=np.concatenate([idx[i] for i in rng.integers(0,len(ug),len(ug))])
        if y[s].min()==y[s].max(): continue
        out.append([auc(y[s],z[s]) for z in zs])
    return np.array(out)
R={}
print('R2/R8 method minus in-domain reference: point [95% CI], P(diff>-0.03); ref4 = all four views')
for k,v in d.items():
    y=v['y'];g=v['g']; ref=v['ref']; ok=~np.any([np.isnan(z) for z in ref],axis=0)
    y,g=y[ok],g[ok]; full=v['full'][ok]
    a=[auc(y,z[ok]) for z in ref[:2]]; b=int(np.argmax(a)); r1=ref[b][ok]
    r4=np.mean([rankdata(z[ok]) for z in ref],axis=0)
    bt=boot(y,g,[full,r1,r4,v['ens'][ok]],1000 if len(y)>1500 else 2000)
    q=lambda x:[round(float(t),3) for t in np.quantile(x,[.025,.975])]
    R[k]={'n':[int((y==0).sum()),int((y==1).sum())],'cases':int(len(np.unique(g))),'full':round(auc(y,full),4),'ref':round(a[b],4),'ref4':round(auc(y,r4),4),
      'diff':round(auc(y,full)-a[b],4),'diff_ci':q(bt[:,0]-bt[:,1]),'p_within':round(float((bt[:,0]-bt[:,1]>-0.03).mean()),3),'diff4':round(auc(y,full)-auc(y,r4),4),'diff4_ci':q(bt[:,0]-bt[:,2])}
    print(k.ljust(48),R[k],flush=True)
json.dump(R,open('r2_r8.json','w'),indent=1)

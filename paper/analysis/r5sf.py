import json,numpy as np
a=json.load(open('r11full.json')); f=json.load(open('r11full.json')); rng=np.random.default_rng(0)
LAB=lambda k: k.replace('T ','').split()[0].rstrip(',').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
MAIN=['rahman100','rahman400','orchid','orchid_osmf','tcga','ndbfine','ndbcoarse','alexandria400','ocdc','cptac','alexandria 100x','alexandria 400x','sinai, normal against OSCC','gumed, non-tumour against carcinoma']
BEN=['T sinai normal and benign lesions against OSCC','T gumed benign','T gumed all']
def ci(d,keys):
    L=sorted({LAB(k) for k in keys}); m=np.array([np.mean([d[k] for k in keys if LAB(k)==l]) for l in L]); c=np.array([sum(LAB(k)==l for k in keys) for l in L]); s=rng.integers(0,len(L),(10000,len(L)))
    return [round(float(np.mean([d[k] for k in keys])),3)]+[round(float(x),3) for x in np.quantile((m*c)[s].sum(1)/c[s].sum(1),[.025,.975])]
out={'nstar':{}}
for k in MAIN+BEN:
    n=[int(x) for x,v in a[k]['by_n'].items() if v[0]>=a[k]['method']-5e-4]; out['nstar'][k]=min(n) if n else '>%s'%max(map(int,a[k]['by_n'])); print(k[:40].ljust(42),round(a[k]['method'],3),out['nstar'][k],{x:round(v[0],3) for x,v in a[k]['by_n'].items()},'fused',{x:round(v,3) for x,v in f[k]['fused'].items()},'few(r11)',{x:round(v[0],3) for x,v in f[k]['by_n'].items()})
for nm,K0 in (('main',MAIN),('benign',BEN)):
  for n in ('10','20','40','80'):
    K=[k for k in K0 if n in f[k]['by_n']]
    if len(K)<3: continue
    r={'sets':len(K),'method':round(np.mean([f[k]['method'] for k in K]),3),'ensemble':round(np.mean([f[k]['ensemble'] for k in K]),3),'few':round(np.mean([f[k]['by_n'][n][0] for k in K]),3),'few_r5':round(np.mean([a[k]['by_n'][n][0] for k in K]),3),'fused':round(np.mean([f[k]['fused'][n] for k in K]),3),
       'fused-few':ci({k:f[k]['fused'][n]-f[k]['by_n'][n][0] for k in K},K),'fused-method':ci({k:f[k]['fused'][n]-f[k]['method'] for k in K},K),'few-method':ci({k:a[k]['by_n'][n][0]-a[k]['method'] for k in K},K),'pos fused>few':sum(f[k]['fused'][n]>f[k]['by_n'][n][0] for k in K),'pos fused>method':sum(f[k]['fused'][n]>f[k]['method'] for k in K)}
    out[nm+n]=r; print(nm,n,r)
json.dump(out,open('r5sumfull.json','w'),indent=1,default=float)

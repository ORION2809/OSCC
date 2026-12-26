import pickle,numpy as np,json
from scipy.stats import norm
def comp(a,b): return (a[:,None]>b[None]).astype(float)+.5*(a[:,None]==b[None])
def test(p1,p2,b1,b2):   # paired DeLong
    d=comp(p1,b1)-comp(p2,b2); v1,v0=d.mean(1),d.mean(0); se=np.sqrt(v1.var(ddof=1)/len(v1)+v0.var(ddof=1)/len(v0)); return d.mean(),se
R={}
rng=np.random.default_rng(0)
for name in('cobra','gumed'):
    y,kind,fam,g,out=pickle.load(open(f'few_{name}.pkl','rb')); 
    sets={'adnexal' if name=='cobra' else 'benign':(fam=='adnexal')&~y if name=='cobra' else ~y}
    if name=='gumed': print({k:int(((kind==k)&~y).sum()) for k in set(kind[~y])})
    for q,b in sets.items():
        for n in(2,4,8):
            e,j,m=out[n]; row=[]
            for N1,N0 in((25,25),(25,100),(40,40),(40,100),(60,60),(60,150),(100,100),(100,200)):
                k=0;low=[]
                for _ in range(600):
                    p=rng.choice(np.flatnonzero(y),N1); c=rng.choice(np.flatnonzero(b),N0); d,se=test(m[p],e[p],m[c],e[c]); k+=d-1.96*se>0
                row.append((N1,N0,round(k/600,2)))
            d,se=test(m[y],e[y],m[b],e[b]); print(name,q,n,'tiles diff %.3f se %.3f'%(d,se),row); R[f'{name} {n}']=dict(diff=round(d,3),power=row)
json.dump(R,open('power.json','w'))

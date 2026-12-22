"""R29, 10%: the five pre-specified settings with SinaiU-OMP in the version tested first."""
import json,numpy as np
ab=json.load(open('/home/claude/orion2809/oscc/docs/portability/evidence/ablation.json'))['cancer_a_tenth']; s=json.load(open('r29.json'))
DEV=['rahman100','rahman400','orchid','orchid_osmf','tcga','ndbfine','ndbcoarse','alexandria400','ocdc']; T=[k for k in ab if k not in DEV]; print(T)
x={k:(s['tenth'] if 'sinai' in k else ab[k]) for k in T}; L=np.array([k.split()[0].rstrip(',') for k in T]); f=lambda v:round(float(v),4)
P,PS='one pooled model, pooled standardisation','one pooled model, then frozen self-teaching'; out={'means':{n:f(np.mean([x[k][n] for k in T])) for n in(P,PS,'plain average','combination','frozen method','version 2')}}
for a,b in(('combination',P),('frozen method',P),('frozen method',PS),('frozen method','combination'),('combination','plain average')):
    d=np.array([x[k][a]-x[k][b] for k in T]); l=np.unique(L); m=np.array([d[L==q].mean() for q in l]); c=np.array([(L==q).sum() for q in l]); i=np.random.default_rng(0).integers(0,len(l),(10000,len(l))); bs=(m*c)[i].sum(1)/c[i].sum(1); out[f'{a} - {b}']=[f(d.mean()),*[f(q) for q in np.quantile(bs,[.025,.975])],int((d>0).sum())]
print(json.dumps(out,indent=0)); json.dump(out,open('r29b.json','w'),indent=1)

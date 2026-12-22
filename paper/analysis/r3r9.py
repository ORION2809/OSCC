import json,numpy as np,itertools
E='/home/claude/orion2809/oscc/docs/portability/evidence/'
a=json.load(open(E+'ablation.json')); u=json.load(open(E+'uda_baselines.json'))
LAB=lambda k: k.split()[0].rstrip(',').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
rng=np.random.default_rng(0); out={}
def cmp(name,A,B,keys):
    labs=sorted({LAB(k) for k in keys}); dif={k:A[k]-B[k] for k in keys}
    m=np.array([np.mean([dif[k] for k in keys if LAB(k)==l]) for l in labs])
    cnt=np.array([sum(LAB(k)==l for k in keys) for l in labs])
    pt=np.mean(list(dif.values())); s=rng.integers(0,len(labs),(10000,len(labs)))
    bs=(m*cnt)[s].sum(1)/cnt[s].sum(1)
    sg=np.array(list(itertools.product([1,-1],repeat=len(labs)))); p=(np.abs((sg*m).mean(1))>=abs(m.mean())-1e-12).mean()
    out[name]=dict(mean=round(pt,4),ci_labs=[round(x,4) for x in np.quantile(bs,[.025,.975])],p_signflip=round(float(p),3),labs=len(labs),sets=len(keys),positive=sum(v>0 for v in dif.values()),by_lab_mean=round(float(m.mean()),4))
    print(name.ljust(52),out[name])
for tag,x,ub in (('own share',a['as_it_is'],u['as_it_is']),('10%',a['cancer_a_tenth'],u['cancer_a_tenth'])):
    K=list(x); g=lambda n:{k:x[k][n] for k in K}; h=lambda n:{k:ub[k][n] for k in K if k in ub}
    print('==',tag,len(K),sorted({LAB(k) for k in K}))
    P='one pooled model, pooled standardisation'
    for n,A,B in (('ensemble - pooled',g('combination'),g(P)),('plain average - pooled',g('plain average'),g(P)),('weighted - plain average',g('combination'),g('plain average')),('full - ensemble',g('frozen method'),g('combination')),('full - pooled',g('frozen method'),g(P)),
      ('full - pooled+selftraining',g('frozen method'),g('one pooled model, then frozen self-teaching')),('anchored - ensemble',g('version 2'),g('combination')),('anchored - full',g('version 2'),g('frozen method')),('anchored - pooled',g('version 2'),g(P)),('full - T3A no filter',g('frozen method'),h('T3A, no filter')),('anchored - T3A no filter',g('version 2'),h('T3A, no filter')),('anchored - T3A M=20',g('version 2'),h('T3A, M = 20')),('ensemble - single mean',g('combination'),g('single experts, mean')),('ensemble - single best',g('combination'),g('single experts, highest'))):
        cmp(f'{tag}: {n}',A,B,K)
# R9 nested choice
p=json.load(open(E+'prevalence_dev.json')); cand=[c for c in next(iter(p.values()))['cells']['own']]
print(cand); print(json.dumps(next(iter(p.values())))[:0])
json.dump(out,open('r3.json','w'),indent=1)

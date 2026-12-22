import pickle,json,numpy as np,itertools
r=pickle.load(open('r67.pkl','rb')); a=json.load(open('/home/claude/orion2809/oscc/docs/portability/evidence/ablation.json')); u=json.load(open('/home/claude/orion2809/oscc/docs/portability/evidence/uda_baselines.json'))
LAB=lambda k: k.split()[0].rstrip(',').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
rng=np.random.default_rng(0); out={}
def cmp(A,B,K):
    labs=sorted({LAB(k) for k in K}); m=np.array([np.mean([A[k]-B[k] for k in K if LAB(k)==l]) for l in labs]); c=np.array([sum(LAB(k)==l for k in K) for l in labs])
    s=rng.integers(0,len(labs),(10000,len(labs))); bs=(m*c)[s].sum(1)/c[s].sum(1); return [round(float(x),3) for x in (np.mean([A[k]-B[k] for k in K]),*np.quantile(bs,[.025,.975]))]
for tag,src,ak,uk in (('own','own','as_it_is','as_it_is'),('tenth','tenth','cancer_a_tenth','cancer_a_tenth')):
    K=[k for k in a[ak]]; X={k:r[k][src] for k in K}
    rows={n:{k:X[k][n] for k in K} for n in X[K[0]]}
    for n in ('frozen method','version 2','one pooled model, pooled standardisation','combination'): rows['paper: '+n]={k:a[ak][k][n] for k in K}
    for n in ('T3A, M = 20','T3A, M = 100','T3A, no filter'): rows['pooled '+n]={k:u[uk][k][n] for k in K}
    print('==',tag,len(K)); out[tag]={}
    for n,v in rows.items():
        out[tag][n]={'mean':round(float(np.mean(list(v.values()))),4),'min':round(min(v.values()),3),'vs full':cmp(v,rows['paper: frozen method'],K),'vs anchored':cmp(v,rows['paper: version 2'],K)}; print(n.ljust(45),out[tag][n])
    out[tag]['by_set']={n:v for n,v in rows.items()}
json.dump(out,open('r7.json','w'),indent=1)
print({k:round(v,3) for k,v in out['tenth']['by_set']['t3a100|avg'].items()}); print({k:round(v,3) for k,v in out['own']['by_set']['t3a100|avg'].items()}); print({k:round(v,3) for k,v in out['tenth']['by_set']['t3anone|avg'].items()})
for k in r:
    if k.startswith('T'): print(k,{n:round(v,3) for n,v in r[k]['own'].items() if 'avg' in n or n=='raw|spec'})

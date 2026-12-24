import r39; from r39 import *
def job(q):
    n,t,seed=q; D=R[n]; i=np.arange(len(D['y'])); G=groups(n); rng=np.random.default_rng(seed); a=rng.choice(np.flatnonzero(G['nn']),10,replace=False)
    s=ens_anch(D,SETS[n],t,i,a,'raw','J'); ref=s[a].mean()+1.2816*s[a].std(ddof=1); c=mixpoint(s,.5); h=ref if ref>=c or not np.isfinite(c) else (ref+c)/2
    return a,s>h
if __name__=='__main__':
    for n in R:
        for t in('16','64'):
            if 'x'+t in R[n]: R[n]['x'+t]=[x.astype(float) for x in R[n]['x'+t]]
    for n,t in(('cobra','64'),('gumed','64'),('sinai','16')):
        with mp.get_context('fork').Pool(4) as p: res=p.map(job,[(n,t,k) for k in range(200)])
        D=R[n]; G=groups(n); g=D['g']; kd=np.asarray(D['kind']).astype(str); ar=arms(n,SETS[n]); sA=ar['A'][0]; sO=ar['D' if t=='64' else 'B'][0]; ref=lambda s,a:s>s[a].mean()+1.2816*s[a].std(ddof=1)
        if n=='cobra': G['adnexal']=D['family']=='adnexal'; G['epidermal']=D['family']=='epidermal'
        for k in np.unique(kd[G['benign']]): G['  '+k]=(kd==k)&G['benign']
        C=[(a,ref(sA,a),ref(sO,a),c) for a,c in res]; by={c:np.flatnonzero(g==c) for c in np.unique(g)}; cs=np.array(list(by)); rng=np.random.default_rng(0); bs={k:[] for k in G}
        for _ in range(2000):
            a,cA,cO,cN=C[rng.integers(len(C))]; i=np.concatenate([by[c] for c in rng.choice(cs,len(cs))]); i=i[~np.isin(i,a)]
            for k,w in G.items():
                j=i[w[i]]; bs[k].append([cA[j].mean(),cO[j].mean(),cN[j].mean()] if len(j) else [np.nan]*3)
        print('\n',n,'share called: A, old fix, new; new-A [CI]; new-old [CI]; old-A [CI]')
        for k,v in bs.items():
            v=100*np.array(v); d=lambda x:f"{np.nanmean(x):6.1f} [{np.nanpercentile(x,2.5):5.1f},{np.nanpercentile(x,97.5):5.1f}]"; print(f"{k[:34]:34s} {G[k].sum():4d} ",np.nanmean(v,0).round(1),d(v[:,2]-v[:,0]),d(v[:,2]-v[:,1]),d(v[:,1]-v[:,0]))

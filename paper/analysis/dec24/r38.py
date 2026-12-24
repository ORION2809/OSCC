import r37; from r37 import *
VAR={'s0':'rank','s1':'raw'}
def full(q):
    n,co,t,v,arm,share,seed=q; D=R[n]; y=D['y']; i=np.arange(len(y)); G0=groups(n); keep=G0['scc']|G0['benign']|G0['nn'] if n=='tissuenet' else np.ones(len(y),bool)
    if share: 
        rng=np.random.default_rng(seed); neg=np.flatnonzero(keep&~G0['scc']); k=max(3,round(share*len(neg)/(1-share))); i=np.sort(np.r_[neg,rng.choice(np.flatnonzero(G0['scc']),k,replace=False)])
    s=score(D,co,t,i,VAR[v],0,arm); G={k:m[i] for k,m in G0.items()}; nn=np.flatnonzero(G['nn']); rng=np.random.default_rng(seed); refs=[rng.choice(nn,10,replace=False) for _ in range(1000 if not share else 100)]
    ref=lambda a:s[a].mean()+1.2816*s[a].std(ddof=1); c=mixpoint(s,.5); half=lambda a:ref(a) if ref(a)>=c else (ref(a)+(c if np.isfinite(c) else ref(a)))/2
    au={k:float(auc(np.r_[np.ones(G['scc'].sum()),np.zeros(G[k].sum())],np.r_[s[G['scc']],s[G[k]]])) for k in('benign','nn') if G[k].any()}
    return q,au,{'ref':shares(s,ref,G,refs),'half':shares(s,half,G,refs),'mix.5':shares(s,lambda a:max(c,ref(a)),G,refs)}
if __name__=='__main__':
    for n in R:
        for t in('16','64'):
            if 'x'+t in R[n]: R[n]['x'+t]=[x.astype(float) for x in R[n]['x'+t]]
    T={'gumed':'64','sinai':'16','cobra':'64','tissuenet':'64','cptac':'16'}; order=('sinai','gumed','cobra')
    J=[]
    for n,co in SETS.items():
        J.append((n,co,'16','s0','T',0,0))
        for v in VAR:
            if T[n]=='64': J.append((n,co,'64',v,'T',0,0))
            J.append((n,co,T[n],v,'J',0,0)); 
            if n!='cobra': J.append((n,tuple(k for k in order if k in co or k=='cobra'),T[n],v,'J',0,0))
    for n in('gumed','cobra','cptac'):
        for sh in(.05,.10):
            for sd in range(20):
                J.append((n,SETS[n],'16','s0','T',sh,sd))
                for v in VAR: J.append((n,SETS[n],T[n],v,'J',sh,sd))
    with mp.get_context('fork').Pool(4) as p: res=p.map(full,J,chunksize=2)
    pickle.dump(res,open('/home/user/an2/r38.pkl','wb'))
    f=lambda m,sd:f"{100*m['scc']:5.1f}/{100*m['benign']:5.1f}/{100*m['nn']:5.1f} (sd {100*sd['scc']:2.0f},{100*sd['benign'] if sd['benign']==sd['benign'] else 0:2.0f})"
    for q,au,o in res:
        if q[5]==0: print(f"{q[0]:9s} {q[2]} {q[4]} {q[3]} {'+'.join(c[0] for c in q[1]):5s} b {au.get('benign',float('nan')):.3f} n {au['nn']:.3f} | "+' | '.join(k+' '+f(*o[k]) for k in o))
    print('rare')
    import collections; Z=collections.defaultdict(list)
    for q,au,o in res:
        if q[5]: Z[(q[0],q[5],q[4],q[3],q[2])].append([au.get('benign',np.nan),au['nn'],*[o[k][0][g] for k in('ref','half') for g in('scc','benign','nn')]])
    for k,v in Z.items(): print(k,np.nanmean(v,0).round(3))

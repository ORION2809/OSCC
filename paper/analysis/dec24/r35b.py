from r35lib import *; import json
z=np.load('/home/user/repo/docs/portability/evidence/confirm_cobra_scores.npz'); a=arms('cobra',('sinai','gumed')); D=R['cobra']; pos={i:n for n,i in enumerate(z['id'])}; ix=[pos[i] for i in D['id']]
print('max diff to stored',{k:float(np.abs(a[k][0]-z[k][ix]).max().round(4)) for k in 'ABCD'})
S={'gumed':('sinai',),'sinai':('gumed',),'cobra':('sinai','gumed'),'tissuenet':('sinai','gumed'),'cptac':('sinai','gumed')}; out={}
for n,co in S.items():
    ar=arms(n,co); G=groups(n); nn=np.flatnonzero(G['nn']); rng=np.random.default_rng(0); refs=[rng.choice(nn,10,replace=False) for _ in range(300)]
    if n=='tissuenet':   # normal against invasive only, as in its test A
        pass
    out[n]={}
    for q in 'ABCD':
        if q not in ar: continue
        s,raw=ar[q]; out[n][q]={}
        for t,(zz,f) in rules(s,raw).items(): m,sd=shares(zz,f,G,refs); out[n][q][t]=(m,sd)
        au={k:round(auc(np.r_[np.ones(G['scc'].sum()),np.zeros(G[k].sum())],np.r_[s[G['scc']],s[G[k]]]),3) for k in('benign','nn') if G[k].any()}
        au2={k:round(auc(np.r_[np.ones(G['scc'].sum()),np.zeros(G[k].sum())],np.r_[raw[G['scc']],raw[G[k]]]),3) for k in('benign','nn') if G[k].any()}
        print('\n',n,q,'AUROC rank',au,'raw',au2)
        for t,(m,sd) in out[n][q].items(): print(f"   {t:22s} sens {100*m['scc']:5.1f} ({100*sd['scc']:4.1f})  benign {100*m['benign']:5.1f} ({100*sd['benign']:4.1f})  nn {100*m['nn']:5.1f} ({100*sd['nn']:4.1f})")
json.dump(out,open('/home/user/an2/r35b.json','w'))

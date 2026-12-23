"""R30 of PLAN_22DEC.md: the repairs for benign tumors together. python r30.py gumed|sinai -> r30_<set>.pkl with the scores of every arm; r30_read.py makes the read-outs."""
import sys,os,pickle; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import base as Z; from sklearn.metrics import roc_auc_score as auc
import adapt2 as A, tiles_more as TM; from gumed_features import load_gumed
B,L,P=Z.B,Z.L,Z.P; KEYS=Z.KEYS; T=sys.argv[1]; NEW='64 tiles, highest tile'
name={'gumed':'T gumed all','sinai':'T sinai normal and benign lesions against OSCC'}[T]
vs,t16=Z.allsets()[name]; R=pickle.load(open('base.pkl','rb'))[name]; y,g,kind=R['y'],R['g'],R['kind']; ids=R['id']
L.LAB['kept_aside']=T
teacher={'gumed':'sinai','sinai':'gumed'}[T]; benign={teacher:[B.LOADERS[teacher](e,s) for e,s in KEYS]}
r=lambda z:P.ranks(z); S={}
fr=B.run_aware(vs,t16,[{}]*4,'frozen'); S['ens']=r(fr['_combined']); S['A']=r(fr['_scores']); print('A as stored',auc(y,S['A']),auc(y,R['full']),np.abs(fr['_scores']-R['full']).max(),flush=True)
m16=B.second_judge_v2(vs,benign,t16); S['judge16']=m16; S['B']=r(B.two_judges(t16,S['A'],m16)); S['ref16']=np.asarray(max((R['ref'][j] for j in(0,1)),key=lambda z:auc(y,z)))
own16=B.own_features(t16); out={'S':S,'y':y,'g':g,'kind':kind,'own16':own16}
print({k:round(auc(y,z),3) for k,z in S.items()},flush=True)
if T=='gumed':
    st={e:load_gumed(e,tiles=64) for e in('uni','phikon')}; rec=st['uni'][0]; key=next(k for k in('id','name','slide') if k in rec[0] and rec[0][k] in set(ids.tolist())); pos={x[key]:n for n,x in enumerate(rec)}
    t64=[{**t,'bags':[st[e][1][s][pos[i]][:64] for i in ids]} for t,(e,s) in zip(t16,KEYS)]; print('tiles',np.median([len(b) for b in t64[0]['bags']]),flush=True)
    own64=B.own_features(t64); mx=TM.PAIRS[NEW][1]
    S['ens64']=r(TM.combination(vs,t64,mx)); S['C']=r(P.adapt(own64,S['ens64'],g))
    keep=L.score_bags; L.score_bags=lambda m,bags,how,*a,**k:np.array([m.decision_function(b).max() for b in bags])
    m64=B.second_judge_v2(vs,benign,t64); L.score_bags=keep
    S['judge64']=m64; S['D']=r(B.two_judges(t64,S['C'],m64))
    z=max((TM.inside(t,mx) for t in t64[:2]),key=lambda z:auc(y[~np.isnan(z)],z[~np.isnan(z)])); S['ref64']=np.where(np.isnan(z),np.nanmin(z),z); out['own64']=own64
    print({k:round(auc(y,z),3) for k,z in S.items()},flush=True)
pickle.dump(out,open(f'/home/user/an2/r30_{T}.pkl','wb')); print('done')

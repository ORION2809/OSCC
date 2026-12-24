"""Margins of every expert and benign judge on the collections used for R35/R36, stored once (margins do not depend on the target set)."""
import sys,os,pickle; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import stubs; os.environ["ORALPATH_WORK"]="/home/user/work/oral"; sys.path.insert(0,'/home/user/repo/tools/portability')
import numpy as np, warnings, time; warnings.filterwarnings('ignore')
import confirm_cobra as CC, confirm_tissuenet as CT, benign_aware as B, leave_one_out as L, portable as P, tiles_more as T, catch_features, cobra_features
from confirm_cptac import KEYS
t0=time.time(); L.LAB['kept_aside']='x'; L.LAB['cptac']='cptac'
views=L.align([L.load_collections(e,2,s) for e,s in KEYS])
top=lambda z:np.sort(z)[-max(1,int(np.ceil(.3*len(z)))):].mean(); mx=lambda z:z.max()
def cobra(e,s,n):
    c=CC.collection(e,s,n,False); return B.pick(c,c['cls']!='bcc control')
def gumed(e,s,n):
    c=B.gumed(e,s)
    if n==64:
        from gumed_features import load_gumed
        rec,f=load_gumed(e,tiles=64); pos={r['id']:i for i,r in enumerate(rec)}; c=dict(c,bags=[f[s][pos[i]][:64] for i in c['id']])
    return c
def cptac():
    import base as Z
    c=Z.collections(); return c['cptac'][1]
def cobra_teacher(e,s): return cobra(e,s,16)
B.LOADERS['cobra']=cobra_teacher; old=B.is_benign; B.is_benign=lambda n,c:(c['cls']=='benign') if n=='cobra' else old(n,c)
lab={n:[B.LOADERS[n](e,s) for e,s in KEYS] for n in('sinai','gumed','cobra')}; print('loaded',time.time()-t0,flush=True)
sets={'gumed':(lab['gumed'],[gumed(e,s,64) for e,s in KEYS]),'sinai':(lab['sinai'],None),'cobra':(lab['cobra'],[cobra(e,s,64) for e,s in KEYS]),
      'tissuenet':tuple([CT.collection(e,s,n,False) for e,s in KEYS] for n in(16,64)),'cptac':(cptac(),None)}
combos=[('sinai',),('gumed',),('cobra',),('sinai','gumed'),('sinai','cobra'),('gumed','cobra'),('sinai','gumed','cobra')]
R={}
for name,(t16,t64) in sets.items():
    r={'y':t16[0]['y'],'g':np.asarray(t16[0]['group']).astype(str),'id':t16[0]['id']}
    r['kind']=t16[0].get('diagnosis' if name=='cobra' else 'kind',t16[0].get('cls',r['y'])); r['cls']=t16[0].get('cls',r['kind']); r['family']=t16[0].get('family')
    for tag,t,f in(('16',t16,top),('64',t64,mx)):
        if t is None: continue
        if tag=='64': assert (t[0]['id']==t16[0]['id']).all()
        r['x'+tag]=[np.stack([b.mean(0) for b in c['bags']]).astype(np.float32) for c in t]
        E=[]
        for v,(c,x) in enumerate(zip(views,t)):
            for k,q in c.items():
                if k in L.TEST_ONLY: continue
                m,(mu,sd)=B.expert(v,k,{k:q},'frozen'); E.append([f(m.decision_function((b-mu)/sd)) for b in x['bags']])
        r['E'+tag]=np.array(E).T
        for co in combos:
            if name in co: continue
            for v in B.UNI_VIEWS:
                m,st=B.pooled_judge(v,{k:q for k,q in views[v].items() if k not in L.TEST_ONLY},{n:lab[n][v] for n in co}); r[('pool',co,v,tag)]=np.array([f(m.decision_function((b-st[0])/st[1])) for b in t[v]['bags']])
            print(name,tag,co,round(time.time()-t0),flush=True)
        for n in('sinai','gumed','cobra'):
            if n==name: continue
            for v in B.UNI_VIEWS:
                if (n,v,'all') not in B._judges:
                    c=lab[n][v]; x=np.concatenate(c['bags']); mu,sd=x.mean(0),x.std(0)+1e-6; B._judges[(n,v,'all')]=(L.fit_select([(b-mu)/sd for b in c['bags']],c['y'],L.bag_weights([c])[0]),mu,sd)
                m,mu,sd=B._judges[(n,v,'all')]; r[('own',n,v,tag)]=np.array([f(m.decision_function((b-mu)/sd)) for b in t[v]['bags']])
    R[name]=r; pickle.dump(R,open('/home/user/an2/r35.pkl','wb')); print(name,'done',len(r['y']),round(time.time()-t0),flush=True)

import pickle,json,numpy as np,warnings; warnings.filterwarnings('ignore')
from quickauc import auc
from scipy.special import expit
from scipy.stats import spearmanr,rankdata,t as T_,norm
from sklearn.linear_model import LogisticRegression
r=pickle.load(open('r67.pkl','rb')); b=pickle.load(open('base.pkl','rb')); rng=np.random.default_rng(0)
LAB=lambda k: k.replace('T ','').split()[0].rstrip(',').split('#')[0].replace('_teacher','').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
SRC=['rahman100','rahman400','orchid','tcga','ndbfine','ndbcoarse','alexandria400','ocdc']
SETS=['rahman100','rahman400','orchid','tcga','ndbfine','ndbcoarse','alexandria400','ocdc','orchid_osmf','cptac','alexandria 100x','alexandria 400x','sinai, normal against OSCC','gumed, non-tumour against carcinoma','T sinai normal and benign lesions against OSCC','T gumed benign','T gumed all']
def mean_logit(S,exclude,enc=None):
    n=r[S]['names']; k=[i for i,x in enumerate(n) if LAB(x)!=LAB(S) and LAB(x)!=exclude and (enc is None or (int(x[-1])<2)==(enc=='uni'))]
    return r[S]['raw'][:,k].mean(1)
def calib(T,enc=None):
    X,Y,W=[],[],[]
    for S in SRC:
        if LAB(S)==LAB(T): continue
        z=mean_logit(S,LAB(T),enc); y=r[S]['y']
        w=np.where(y==1,.5/(y==1).sum(),.5/(y==0).sum()); X.append(z);Y.append(y);W.append(w)
    X,Y,W=map(np.concatenate,(X,Y,W)); m=LogisticRegression(C=1e6).fit(X[:,None],Y,sample_weight=W/W.sum()*len(W))
    return m,X,Y,W/W.sum()
def cbpe(p):
    o=np.argsort(p); p=p[o]; q=1-p; return float((p*(np.cumsum(q)-q/2)).sum()/(p.sum()*q.sum()))
def summa(E):
    R=np.stack([rankdata(c)/len(c) for c in E.T],1); R=R-R.mean(0); n,m=R.shape; C=R.T@R/n; v=np.sqrt(np.diag(C))*.5
    for _ in range(100):
        D=C.copy(); np.fill_diagonal(D,v**2); w,V=np.linalg.eigh(D); v=V[:,-1]*np.sqrt(max(w[-1],1e-12)); v=v*np.sign(v.sum())
    # third moment along independent triples
    idx=[rng.choice(m,3,replace=False) for _ in range(3000)]
    a=np.array([(R[:,i]*R[:,j]*R[:,k]).mean() for i,j,k in idx]); c=np.array([v[i]*v[j]*v[k] for i,j,k in idx]); tau=(a*c).sum()/(c*c).sum()
    # tau=(1-2rho)/sqrt(rho(1-rho))
    s=1/np.sqrt(4+tau**2); rho=.5-np.sign(tau)*np.sqrt(max(.25-s**2,0)); delta=v/s
    return float(np.mean(np.clip(delta+.5,0,1))),float(rho)
def measures(S,idx=None):
    y=r[S]['y']; idx=np.arange(len(y)) if idx is None else idx; y=y[idx]
    m,X,Y,W=calib(S); ps=m.predict_proba(X[:,None])[:,1]; z=mean_logit(S,LAB(S))[idx]; p=m.predict_proba(z[:,None])[:,1]
    cs,ct=np.maximum(ps,1-ps),np.maximum(p,1-p); acc=((ps>.5)==Y)@W
    o=np.argsort(cs); cw=np.cumsum(W[o]); th=cs[o][min(np.searchsorted(cw,1-acc),len(cs)-1)]
    ens=[]
    for e in ('uni','phikon'):
        me,_,_,_=calib(S,e); ens.append(me.predict_proba(mean_logit(S,LAB(S),e)[idx][:,None])[:,1])
    k=[i for i,x in enumerate(r[S]['names']) if LAB(x)!=LAB(S)]
    su,rho=summa(r[S]['raw'][idx][:,k])
    est={'average confidence':ct.mean(),'difference of confidences':acc-(cs@W)+ct.mean(),'ATC':(ct>=th).mean(),'confidence-based AUROC':cbpe(p),'agreement of the two encoders':((ens[0]>.5)==(ens[1]>.5)).mean(),'MaNo':((p**4+(1-p)**4).mean()/2)**.25,'SUMMA AUROC':su}
    return {k:float(v) for k,v in est.items()},{'auroc_ens':float(auc(y,b[S]['ens'][idx])),'auroc_mean':float(auc(y,z)),'bal_acc':float(((p>.5)[y==1].mean()+(p<=.5)[y==0].mean())/2),'acc':float(((p>.5)==y).mean()),'prev':float(y.mean()),'rho_summa':rho},p
def draw(y,g,share):
    neg=np.flatnonzero(y==0); pos=np.flatnonzero(y==1); w=int(round(share/(1-share)*len(neg)))
    if w>len(pos) or w<5: return None
    tk=[]
    for u in rng.permutation(np.unique(g[pos])):
        tk+=list(pos[g[pos]==u])
        if len(tk)>=w: break
    return np.sort(np.r_[neg,tk[:w]])
def table(D,tag,tgt='auroc_ens'):
    ks=list(D); labs=np.array([LAB(k) for k in ks]); A=np.array([D[k][1][tgt] for k in ks]); out={}
    for e in D[ks[0]][0]:
        v=np.array([D[k][0][e] for k in ks]); rho=spearmanr(v,A)[0]; L=np.unique(labs); bs=[]
        for _ in range(2000):
            i=np.concatenate([np.flatnonzero(labs==l) for l in rng.choice(L,len(L))]); x=spearmanr(v[i],A[i])[0]
            if x==x: bs.append(x)
        low=A<.9; useful=rho>=.7 and all(v[low]<=np.sort(v)[int(np.ceil(len(v)/3))-1])
        out[e]={'rho':round(float(rho),2),'ci':[round(float(q),2) for q in np.quantile(bs,[.025,.975])],'mark met':bool(useful),'mae':round(float(np.abs(v-A).mean()),3),'max_over':round(float((v-A).max()),3),'rho_prev':round(float(spearmanr(v,[D[k][1]['prev'] for k in ks])[0]),2)}
        print(tag,tgt,e.ljust(32),out[e])
    return out
if __name__=='__main__':
    D={S:measures(S) for S in SETS}; res={'own':{k:(v[0],v[1]) for k,v in D.items()}}
    for k,v in D.items(): print(k[:44].ljust(45),{a:round(x,3) for a,x in v[0].items()},{a:round(x,3) for a,x in v[1].items()})
    res['summary']={t:table(D,'own',t) for t in ('auroc_ens','bal_acc','acc')}
    D10={}
    for S in SETS:
        ii=draw(r[S]['y'],r[S]['g'],.10)
        if ii is not None: D10[S]=measures(S,ii)
    res['summary10']={t:table(D10,'10%',t) for t in ('auroc_ens','acc')}; print(len(D10))
    # R10 calibration of the source-calibrated probability
    cal={}
    for S in SETS:
        y,p=r[S]['y'],np.clip(D[S][2],1e-6,1-1e-6); lo=np.log(p/(1-p)); m=LogisticRegression(C=1e6).fit(lo[:,None],y)
        # intercept with slope fixed at 1 after correcting to the set's prevalence
        pi=y.mean(); q=expit(lo+np.log(pi/(1-pi))); 
        from scipy.optimize import brentq
        f=lambda a: (y-expit(a+lo+np.log(pi/(1-pi)))).sum(); citl=brentq(f,-30,30) 
        nb=lambda pr,t: float(((pr>=t)&(y==1)).mean()-((pr>=t)&(y==0)).mean()*t/(1-t))
        cal[S]={'slope':round(float(m.coef_[0,0]),2),'citl':round(float(citl),2),'brier_scaled':round(float(1-((q-y)**2).mean()/(pi*(1-pi))),2),'nb@0.1':[round(nb(q,.1),3),round(pi-(1-pi)*.1/.9,3)],'nb@0.3':[round(nb(q,.3),3),round(pi-(1-pi)*.3/.7,3)]}
        print(S[:44].ljust(45),cal[S])
    res['calibration']=cal; json.dump(res,open('r6r10.json','w'),indent=1)

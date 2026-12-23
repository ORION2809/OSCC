"""R31 of PLAN_22DEC.md: case numbers for a confirmation in human oral tissue from one department. One slide a case. Exact binomial, two-sided 5%."""
import json,pickle,numpy as np
from scipy.stats import binom,beta
from sklearn.metrics import roc_auc_score as auc
def need(p,p0,power,side):
    """smallest n (and every larger n up to n+10) at which the exact 95% interval lies below (side 'below') or above p0 with the wanted power, when the true rate is p"""
    good=0
    for n in range(8,1500):
        k=np.arange(n+1)
        if side=='below': ok=np.where(k<n,beta.ppf(.975,k+1,np.maximum(n-k,1e-9)),1)<p0
        else: ok=np.where(k>0,beta.ppf(.025,np.maximum(k,1e-9),n-k+1),0)>p0
        pw=binom.pmf(k,n,p)[ok].sum(); good=good+1 if pw>=power else 0
        if good==10: return n-9
    return None
out={'benign share':{},'sensitivity':{},'paired fall':{}}
for t in (.02,.05,.08,.10,.15,.20):
    for cap in (.20,.30):
        if t<cap: out['benign share'][f'true {t:.0%}, shown to be below {cap:.0%}']=[need(t,cap,p,'below') for p in(.8,.9)]
for t in (.70,.80,.90):
    for fl in (.60,.70,.80):
        if t-fl>=.099: out['sensitivity'][f'true {t:.0%}, shown to be above {fl:.0%}']=[need(t,fl,p,'above') for p in(.8,.9)]
# paired fall: exact McNemar; b = called by A only, c = called by D only
def mcnemar(b,c,n,rng,reps=4000):
    x=rng.multinomial(n,[b,c,1-b-c],size=reps); m=x[:,0]+x[:,1]; lo=np.minimum(x[:,0],x[:,1]); p=np.minimum(1,2*binom.cdf(lo,np.maximum(m,1),.5)); return ((p<.05)&(x[:,0]>x[:,1])).mean()
rng=np.random.default_rng(0); r={}
for t,arm in(('gumed','D'),('sinai','B')):
    D=pickle.load(open(f'r30_{t}.pkl','rb')); S,y,g,kind=D['S'],D['y'],D['g'].astype(str),D['kind']
    nn=np.flatnonzero(np.isin(kind,['inflamed tonsil or throat','cyst','other non-tumour lesion','normal'])&(y==0))
    for k in {'gumed':['benign jaw tumour','benign salivary tumour'],'sinai':['ameloblastoma (plexiform)','odontogenic keratocyst','pleomorphic adenoma']}[t]:
        w=np.flatnonzero((kind==k)&(y==0)); b=c=0
        for _ in range(500):
            a=rng.choice(nn,10,replace=False); q=[S[z][w]>S[z][a].mean()+1.2816*S[z][a].std(ddof=1) for z in('A',arm)]; b+=(q[0]&~q[1]).mean()/500; c+=(~q[0]&q[1]).mean()/500
        res=[]
        for pw in(.8,.9):
            n=next((n for n in range(6,601,2) if mcnemar(b,c,n,rng,2000)>=pw),None); res.append(n)
        out['paired fall'][f'{t}: {k}']={'only before the repair':round(b,3),'only after':round(c,3),'cases for power 0.8, 0.9':res}
# AUROC, D minus A, benign against carcinoma, Gdansk: slides drawn one per case
D=pickle.load(open('r30_gumed.pkl','rb')); S,y,g,kind=D['S'],D['y'],D['g'].astype(str),D['kind']
ben=np.isin(kind,['benign jaw tumour','benign salivary tumour'])&(y==0); P,N=np.flatnonzero(y==1),np.flatnonzero(ben)
def dl(z1,z2,a,b):
    v=lambda z:((z[a][:,None]>z[b][None])+.5*(z[a][:,None]==z[b][None]))
    d=v(z1)-v(z2); return d.mean(),np.sqrt(d.mean(1).var(ddof=1)/len(a)+d.mean(0).var(ddof=1)/len(b))
r=[]
for n in(20,30,40,50,60,80,100):
    h=0
    for _ in range(400):
        a,b=rng.choice(P,n),rng.choice(N,n); d,s=dl(S['D'],S['A'],a,b); h+=d-1.96*s>0
    r.append([n,round(h/400,3)])
out['AUROC, power by cases of each class (Gdansk scores)']=r
json.dump(out,open('r31.json','w'),indent=1); print(json.dumps(out,indent=0))

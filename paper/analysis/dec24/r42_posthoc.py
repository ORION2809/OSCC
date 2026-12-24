"""R42 (PLAN_24DEC.md): the ensemble alone, 64 and 16 tiles, beside A, D and N on the second COBRA list. Same drawings and intervals as second_test.py. Post hoc."""
import json,multiprocessing as mp
import numpy as np
import portable as P,steady as S,second_test as Q
r=P.ranks; ARMS=("A","D","N","ensemble, 64 tiles","ensemble, 16 tiles")
def draw(q):
    i,drawn=q; s=Q.scores(M,i,g) if FULL is None else FULL; known=np.flatnonzero(np.isin(i,drawn)); keep=np.ones(len(i),bool); keep[known]=False; row={}
    e16=np.stack([r(c) for c in M["experts 16"][i].T],1); e16=r(e16@P.agreement_weights(e16))
    for k in ARMS:
        z=s["N"](known) if k=="N" else s["combination"] if k==ARMS[3] else e16 if k==ARMS[4] else s[k]; t=S.threshold(z,known) if k=="N" else S.reference_threshold(z,known)
        c=np.full(len(y),np.nan); c[i[keep]]=z[keep]>t; row[k]=c
    return row
def main():
    global M,y,g,FULL
    info,tests,_=Q.load("cobra2"); cls,g=info["cls"],info["patient"]; y=cls=="carcinoma"; M=Q.margins(tests,("sinai","gumed"))
    G={"carcinoma":y,"benign":cls=="benign","non-neoplastic":cls=="non-neoplastic"}; pool,pos,rest=np.flatnonzero(G["non-neoplastic"]),np.flatnonzero(y),np.flatnonzero(~y); out={}
    for mix,share in Q.MIXES.items():
        rng=np.random.default_rng(0); FULL=None if share else Q.scores(M,np.arange(len(y)),g); jobs=[]
        for d in range(400):
            i=np.arange(len(y)) if share is None else np.sort(np.r_[rest,rng.choice(pos,max(3,round(share*len(rest)/(1-share))),replace=False)]); jobs.append((i,rng.choice(pool,10,replace=False)))
        with mp.get_context("fork").Pool(4) as p: rows=p.map(draw,jobs,chunksize=10)
        C={k:np.array([w[k] for w in rows]) for k in ARMS}; f=lambda v:round(float(v),4); e={"share_called":{k:{n:f(np.nanmean(np.nanmean(c[:,w],1))) for n,w in G.items()} for k,c in C.items()}}
        fr={k:np.nanmean(c,0) for k,c in C.items()}; rng=np.random.default_rng(1); B={}
        for _ in range(5000):
            i=rng.choice(len(y),len(y)); d=rng.integers(400)
            for n,w in G.items():
                j=i[w[i]]
                for a,b in(("N",ARMS[3]),("N",ARMS[4]),("D",ARMS[3]),("A",ARMS[3])):
                    B.setdefault((f"{a} minus {b}",n),[]).append((fr[a][j].mean()-fr[b][j].mean(),np.nanmean(C[a][d,j])-np.nanmean(C[b][d,j])))
        e["difference"]={}
        for (p,n),v in B.items():
            a,b=p.split(" minus "); v=np.array(v); e["difference"].setdefault(p,{})[n]={"points":f(e["share_called"][a][n]-e["share_called"][b][n]),"patients":[f(x) for x in np.nanpercentile(v[:,0],[2.5,97.5])],"patients and one drawing":[f(x) for x in np.nanpercentile(v[:,1],[2.5,97.5])]}
        out[mix]=e; print(mix,json.dumps(e),flush=True)
    was=json.loads(open("/home/user/repo/docs/portability/evidence/second_test_cobra2.json").read())["mixes"]
    out["largest difference from the delivered result, share called"]=max(abs(out[m]["share_called"][k][n]-was[m]["share_called"][k][n]) for m in was for k in "ADN" for n in G); print(out["largest difference from the delivered result, share called"])
    json.dump(out,open("/home/user/repo/paper/analysis/results/r42_cobra2_posthoc.json","w"),indent=1)

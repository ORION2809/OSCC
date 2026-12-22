import os,sys,pickle,time
os.environ["ORALPATH_WORK"]="/home/user/work/oral"
for n in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ.setdefault(n,"1")
sys.path.insert(0,'/home/claude/orion2809/oscc/tools/portability')
sys.path.insert(0,'/home/user/an'); import stubs
import numpy as np, warnings; warnings.filterwarnings('ignore')
import benign_aware as B, leave_one_out as L, portable as P
from confirm_cptac import KEYS
from prevalence import collections
import scoreboard as S
from ablation import pooled
from rahman_yardstick import numbering_blocks
S.numbering_blocks=numbering_blocks
def allsets():
    L.LAB["kept_aside"],L.LAB["cptac"]="kept_aside","cptac"
    c=collections(); 
    from stream_features import load_store
    from confirm_kept_aside import questions
    vs=c["cptac"][0]; labs=c["cptac"][2]
    out={k:(v[0],v[1]) for k,v in c.items()}
    # frozen SinaiU test used scale per image size (store "sinai"); add it and the benign questions
    st={e:load_store("sinai",pooled=False,preset="dense",encoder=e) for e in ("uni","phikon")}
    rec=st["uni"][0]
    for q,picks in questions("sinai",rec).items():
        idx=[i for i,_ in picks]; y=np.array([l for _,l in picks]); t=[]
        for e,s in KEYS:
            r,f=st[e]; pos={x["name"]:n for n,x in enumerate(r)}
            t.append({"bags":[f[s][pos[rec[i]["name"]]] for i in idx],"y":y,"group":np.array([rec[i]["name"] for i in idx]),"stratum":np.array(["one"]*len(idx)),"id":np.array([rec[i]["name"] for i in idx]),"kind":np.array([rec[i]["cls"] for i in idx])})
        out["T sinai "+q]=(vs,t)
    g=labs["gumed"]
    out["T gumed benign"]=(vs,[B.pick(t,(g[0]["cls"]=="benign_tumour")|(g[0]["y"]==1)) for t in g])
    out["T gumed all"]=(vs,g)
    return out
if __name__=="__main__":
    t0=time.time(); sets=allsets(); print('loaded',len(sets),time.time()-t0,flush=True)
    res={}
    for k,(vs,ts) in sets.items():
        r=B.run_aware(vs,ts,[{}]*4,"frozen"); y=ts[0]["y"]; g=ts[0]["group"]
        base=k if not k.startswith("T") else k
        # in-domain reference as in the paper (UNI, better scale) and with all four views
        ref=[]
        for t in ts:
            c=t
            if k in("rahman100","rahman400"): c=dict(t,group=S.numbering_blocks(t["id"],t["y"]))
            if k.startswith("orchid"): c=L.subset(t,list(np.flatnonzero(t["stratum"]=="1280")))
            z=S.inside_scores(c)
            if k.startswith("orchid"):
                full=np.full(len(y),np.nan); full[t["stratum"]=="1280"]=z; z=full
            ref.append(z)
        res[k]={"y":y,"g":g,"id":ts[0]["id"],"stratum":ts[0]["stratum"],"kind":ts[0].get("kind"),"experts":r["_experts"],"ens":r["_combined"],"full":r["_scores"],"avg":r["_average"],"pooled":pooled(vs,ts,False),"ref":ref,"own":np.stack([b.mean(0) for b in B.own_features(ts)]).astype('f4')}
        print(k,r["n"],r["agreement"]["auroc"],r["adapted"]["auroc"],round(time.time()-t0),flush=True)
        pickle.dump(res,open('/home/user/an/base.pkl','wb'))

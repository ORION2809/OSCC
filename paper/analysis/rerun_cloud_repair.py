import os,sys
os.environ["ORALPATH_WORK"]="/home/user/work/oral"; sys.path.insert(0,'/home/user/an'); import stubs
import json,prevalence_guard as G
from pathlib import Path
res=G.run_sets(G.KEPT_PRIMARY+G.KEPT_DESCRIPTIVE); json.dump(res,open('/home/user/an/cloud_confirm.json','w'),indent=1,default=str)
c="anchored, skipped below 10 % or above 90 %"
import numpy as np
W=[];F=[]
for k in G.KEPT_PRIMARY+G.KEPT_DESCRIPTIVE:
    r=res[k]; v=[r[f"{s:.2f}"][c] for s in G.SHARES if c in r[f"{s:.2f}"]]; f=[r[f"{s:.2f}"]["frozen adaptation"] for s in G.SHARES if c in r[f"{s:.2f}"]]; n=[r[f"{s:.2f}"]["no adaptation"] for s in G.SHARES if c in r[f"{s:.2f}"]]
    print(k,'own frozen',r['own']['frozen adaptation'],'own chosen',r['own'][c],'worst frozen',min(f),'worst chosen',min(v),'worst ens',min(n))
    if k in G.KEPT_PRIMARY: W.append(min(v));F.append(min(f))
print(np.mean(F),np.mean(W))

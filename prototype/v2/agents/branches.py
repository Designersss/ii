"""Independent shape-branch adapter; frozen multistep implementation unchanged."""
import math,re
import numpy as np
from learn import s,j,features,compile_plan
def prepare_branches(row,model,mode):
 plans,w,delta=model;q=row["qa"]["question"];f=s.qfeatures(q);z=w[f].sum(0)/math.sqrt(len(f));order=np.argsort(-z,kind="stable")
 if not order[0]:return []
 cs=s.candidates(row)
 if not cs:return []
 ds=list(map(j.descriptor,cs));qt=s.terms(q);qy=re.findall(r"\b(?:19|20)\d{2}\b",q)
 return [(float(z[pid]),plans[pid],q,cs,ds,qt,qy,mode) for pid in order[:(1 if mode=="greedy" else 3)] if pid]
def solve_branch(job,delta,pair):
 shape_score,p,q,cs,ds,qt,qy,mode=job
 result=[]
 n=1+max((int(t[1:]) for _,a,b in p for t in (a,b) if t.startswith("v")),default=-1)
 if not n:return []
 beam=[(0.,[])]
 for k in range(n):
  scores=[]
  for i,c in enumerate(cs):
   f=features(q,c,p,k);scores.append((float(delta[f].sum()/math.sqrt(len(f))),i))
  scores.sort(key=lambda t:(-t[0],t[1]));seen=set();top=[]
  for v,i in scores:
   if cs[i][0] not in seen:seen.add(cs[i][0]);top.append((v,i))
   if len(top)>=5:break
  new=[]
  for sc,chosen in beam:
   for v,i in top[:(1 if mode=="greedy" else 5)]:
    if mode!="greedy" and any(cs[t][0]==cs[i][0] for t in chosen):continue
    bonus=0.
    if mode!="greedy":
     # Joint pair evidence for newly bound direct operands.
     for o,a,b in p:
      if a.startswith("v") and b.startswith("v"):
       u,h=int(a[1:]),int(b[1:])
       if max(u,h)==k and u!=h:
        both=chosen+[i];ff=j.feats(qt,qy,s.OPS.index(o),ds[both[u]],ds[both[h]])
        bonus+=float(pair[ff].sum()/math.sqrt(len(ff)))
    new.append((sc+v+bonus,chosen+[i]))
  beam=sorted(new,key=lambda t:-t[0])[:8]
 for sc,ix in beam:
  vals=[cs[i][0] for i in ix];cmd=compile_plan(p,vals)
  if cmd:result.append((shape_score+sc/max(1,n),p,[cs[i] for i in ix],cmd))
 return result
def merge_branches(groups):
 return sorted((p for group in groups for p in group),key=lambda t:-t[0])[:8]
def predict(row,model,pair,mode):
 return merge_branches(solve_branch(job,model[2],pair) for job in prepare_branches(row,model,mode))

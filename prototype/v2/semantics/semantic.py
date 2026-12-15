"""Read-only local semantic hypotheses; no global knowledge writes.
Predictions are not facts. Predicate and role labels are learned, syntax supplied
by replaceable parser. The roles identify token heads, not full answer spans.
"""
import json,math
from pathlib import Path
import numpy as np
from features import H,encode,structure,pred_features,role_features,baseline_key
class Model:
 def __init__(self,root):
  root=Path(root);self.meta=json.loads((root/"meta.json").read_text());self.labels=self.meta["labels"]
  self.pred=np.fromfile(root/"pred.weights",dtype="<f4").reshape(H,2)
  self.role=np.fromfile(root/"role.weights",dtype="<f4").reshape(H,len(self.labels))
  assert np.isfinite(self.pred).all() and np.isfinite(self.role).all()
 def scored(self,ts,baseline=False):
  if not ts or len(ts)>100:return [],[]
  ch=structure(ts);frames=[];roles=[]
  for p,t in enumerate(ts):
   key=t["l"]+"|"+t["pos"]
   if baseline:
    if not self.meta["pred_baseline"].get(key,0):continue
    margin=1.
   else:
    fs=encode(pred_features(ts,ch,p));z=self.pred[fs].sum(0)/math.sqrt(len(fs));margin=float(z[1]-z[0])
    if margin<0:continue
   sense=self.meta["senses"].get(key,"?")
   frames.append((p,sense,margin))
   for i in range(len(ts)):
    if i==p:continue
    if baseline:
     label=self.meta["role_baseline"].get(baseline_key(ts,p,i),0);m=1.
    else:
     fs=encode(role_features(ts,ch,p,i));z=self.role[fs].sum(0)/math.sqrt(len(fs))
     label=int(z.argmax())
     if label==0:continue
     m=float(z[label]-max(z[:label].max(),z[label+1:].max() if label+1<len(z) else -1e20))
    if label:roles.append((p,i,self.labels[label],m))
  return frames,roles
 def graph(self,ts,threshold=0.,baseline=False):
  f,r=self.scored(ts,baseline)
  return Graph(ts,f,[x for x in r if x[3]>=threshold])
class Graph:
 """Sentence-local event and participant IDs; evidence is source token index."""
 def __init__(self,tokens,frames,roles):
  self.tokens=tokens;self.frames={p:(s,m) for p,s,m in frames};self.edges={}
  for p,i,label,m in roles:
   assert p in self.frames and 0<=i<len(tokens) and i!=p
   self.edges.setdefault((p,label),[]).append((i,m))
 def lookup(self,p,role):
  if p not in self.frames:return {"status":"unknown","heads":[]}
  v=self.edges.get((p,role),[])
  return {"status":"hypothesis" if v else "unknown","heads":[i for i,m in v]}
 def as_json(self):
  return {"status":"hypotheses_only","events":[{"token":p,"frame":s,"margin":m,"word":self.tokens[p]["w"],"roles":[{"label":r,"head":i,"word":self.tokens[i]["w"],"margin":v} for (q,r),es in self.edges.items() if q==p for i,v in es]} for p,(s,m) in self.frames.items()]}
def parse(nlp,text):
 from corpus import syntax
 doc=nlp(text);tok=syntax(doc);keep=[i for i,t in enumerate(doc) if not t.is_space];remap={i:j for j,i in enumerate(keep)}
 return [dict(tok[i],head=remap.get(tok[i]["head"],-1)) for i in keep]
if __name__=="__main__":
 import sys,spacy
 m=Model(sys.argv[1]);nlp=spacy.load("en_core_web_sm",exclude=["ner"])
 for line in sys.stdin:
  text=line.rstrip("\n")
  if text=="exit":break
  print(json.dumps(m.graph(parse(nlp,text)).as_json(),ensure_ascii=False),flush=True)

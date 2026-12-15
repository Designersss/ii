"""Decode typed trees with a bounded beam; evaluate all rows, never pass gold to model."""
import collections,hashlib,json,math,re,sys,time,zipfile
from pathlib import Path
from fractions import Fraction
import torch
from data import *
from model import Model
WIDTH=6
def load(path):
 ck=torch.load(path,weights_only=True,map_location="cpu");m=Model(len(ck["vocab"]));m.load_state_dict(ck["model"]);m.eval()
 return m,{w:i for i,w in enumerate(ck["vocab"])},ck["epoch"]
def decode_batch(model,prepared,vocab):
 rows=[(i,p) for i,p in enumerate(prepared) if p]
 ans=[None]*len(prepared)
 if not rows:return ans
 encoded=[encode(w,n,vocab) for _,(w,n) in rows]
 B=len(rows);length=max(len(x) for x,_,_ in encoded)
 x=torch.zeros(B,length,dtype=torch.long);f=torch.zeros(B,length,4);slots=torch.full((B,8),-1,dtype=torch.long)
 for i,(ids,p,features) in enumerate(encoded):
  x[i,:len(ids)]=torch.tensor(ids);f[i,:len(ids)]=torch.tensor(features);slots[i,:len(p)]=torch.tensor(p)
 enc,mask=model.encode(x,f)
 beams=[[((),1,0.,False)] for _ in rows];done=[[] for _ in rows]
 for step in range(T):
  owners=[];h=[]
  for i,beam in enumerate(beams):
   for state in beam:owners.append(i);h.append(state)
  if not h:break
  index=torch.tensor(owners)
  y=torch.tensor([[BOS,*seq] for seq,pending,score,has_slot in h])
  logits=model.decode(enc[index],mask[index],slots[index],y)[:,-1,:]
  allowed=torch.zeros(len(h),C,dtype=torch.bool)
  for j,(seq,pending,score,has_slot) in enumerate(h):
   n=len(rows[owners[j]][1][1])
   if step and pending<=T-step:
    allowed[j,:n]=True;allowed[j,8:OP]=True
    if pending==1 and not has_slot:allowed[j,8:OP]=False
   if pending+1<=T-step-1:allowed[j,OP:]=True
  logp=torch.log_softmax(logits.masked_fill(~allowed,-1e9),dim=-1)
  topval,topidx=logp.topk(WIDTH,dim=-1)
  nexts=[[] for _ in rows]
  for j,((seq,pending,score,has_slot),ts,vs) in enumerate(zip(h,topidx.tolist(),topval.tolist())):
   i=owners[j]
   for token,prob in zip(ts,vs):
    if prob < -1e8:continue
    new=seq+(token,);p=pending+(1 if token>=OP else -1);s=score+prob;used=has_slot or token<8
    if p==0:
     if not used:continue
     value=evaluate(new,rows[i][1][1])
     if value is not None:done[i].append((s/len(new)**.7,new,value))
    else:nexts[i].append((new,p,s,used))
  beams=[sorted(b,key=lambda t:(-t[2],t[0]))[:WIDTH] for b in nexts]
 for i,(idx,_) in enumerate(rows):
  if not done[i]:continue
  z=sorted(done[i],key=lambda t:(-t[0],t[1]));score,code,value=z[0];margin=1.
  for s,p,v in z[1:]:
   if v!=value:margin=score-s;break
  ans[idx]={"value":str(value),"program":to_rpn(code),"score":score,"margin":margin}
 return ans
def dataset(kind,work,ext):
 if kind=="dev":return [json.loads(l) for l in (work/"dev.jsonl").read_text().splitlines()]
 if kind in ("gsm","svamp"):
  file,sha=("gsm-test.jsonl","3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14") if kind=="gsm" else ("svamp.json","5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e")
  b=(ext/file).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
  if kind=="gsm":return [dict(id=i,question=r["question"],gold=r["answer"].rsplit("####",1)[1].strip().replace(",","")) for i,r in enumerate(map(json.loads,b.splitlines()))]
  return [dict(id=i,question=r["Body"]+" "+r["Question"],gold=str(r["Answer"])) for i,r in enumerate(json.loads(b))]
 raise ValueError(kind)
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument("checkpoint");p.add_argument("work");p.add_argument("external");p.add_argument("kind",choices=["dev","gsm","svamp"]);p.add_argument("output");p.add_argument("--offset",type=int,default=0);p.add_argument("--limit",type=int,default=100000)
 a=p.parse_args();torch.set_num_threads(2);torch.set_num_interop_threads(1)
 model,vocab,epoch=load(a.checkpoint)
 data=dataset(a.kind,Path(a.work),Path(a.external))[a.offset:a.offset+a.limit];records=[];start=time.perf_counter()
 with torch.inference_mode():
  for i in range(0,len(data),16):
   rows=data[i:i+16];out=decode_batch(model,[tokenize(r["question"]) for r in rows],vocab)
   for r,z in zip(rows,out):
    if z is None:records.append(dict(id=r["id"],candidate=False,correct=False));continue
    try:correct=Fraction(z["value"])==Fraction(r["gold"])
    except (ValueError,ZeroDivisionError):correct=False
    records.append(dict(id=r["id"],candidate=True,correct=correct,**z))
 Path(a.output).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in records))
 n=sum(r["candidate"] for r in records);c=sum(r["correct"] for r in records)
 print("epoch",epoch,a.kind,"offset",a.offset,"total",len(records),"candidate",n,"exact",c,"wrong",n-c,"refused",len(records)-n,"wall_s",round(time.perf_counter()-start,3),flush=True)
if __name__=="__main__":main()

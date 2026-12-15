"""Diagnostic candidate recall and contextual ranking; no test-set selection."""
import argparse,collections,json,math,subprocess,time
from pathlib import Path
from fractions import Fraction
import torch
from data import *
from evaluate import load,dataset
def score_batch(model,vocab,questions,lists):
 prepared=[tokenize(q) for q in questions]
 rows=[i for i in range(len(questions)) if prepared[i] and lists[i]]
 result=[[] for _ in questions]
 if not rows:return result
 encoded=[encode(*prepared[i],vocab) for i in rows];B=len(rows);Lmax=max(len(x) for x,_,_ in encoded)
 x=torch.zeros(B,Lmax,dtype=torch.long);f=torch.zeros(B,Lmax,4);slots=torch.full((B,8),-1,dtype=torch.long)
 for i,(ids,p,features) in enumerate(encoded):
  x[i,:len(ids)]=torch.tensor(ids);f[i,:len(ids)]=torch.tensor(features);slots[i,:len(p)]=torch.tensor(p)
 enc,mask=model.encode(x,f);pairs=[]
 for idx,i in enumerate(rows):
  ns=prepared[i][1]
  for sim,value,program in lists[i]:
   code=prefix(program)
   if code is None or evaluate(code,ns)!=value:continue
   pairs.append((idx,i,sim,value,program,code))
 for start in range(0,len(pairs),128):
  chunk=pairs[start:start+128];n=len(chunk);steps=max(len(c[-1]) for c in chunk)
  y=torch.full((n,steps),PAD,dtype=torch.long);target=torch.zeros((n,steps),dtype=torch.long)
  allowed=torch.zeros((n,steps,C),dtype=torch.bool);valid=torch.zeros((n,steps),dtype=torch.bool)
  for j,(_,i,_,_,_,code) in enumerate(chunk):
   y[j,:len(code)]=torch.tensor([BOS]+code[:-1]);target[j,:len(code)]=torch.tensor(code)
   pending=1;has_slot=False;qty=len(prepared[i][1])
   for t,tok in enumerate(code):
    if t and pending<=T-t:
     allowed[j,t,:qty]=True;allowed[j,t,8:OP]=True
     if pending==1 and not has_slot:allowed[j,t,8:OP]=False
    if pending+1<=T-t-1:allowed[j,t,OP:]=True
    if not allowed[j,t,tok]:break
    pending+=1 if tok>=OP else -1;has_slot|=tok<8;valid[j,t]=True
  index=torch.tensor([p[0] for p in chunk])
  z=model.decode(enc[index],mask[index],slots[index],y)
  lp=torch.log_softmax(z.masked_fill(~allowed,-1e9),dim=-1).gather(-1,target[:,:,None]).squeeze(-1)
  lp=(lp*valid).sum(1).tolist();counts=valid.sum(1).tolist()
  for (_,i,sim,val,prog,code),s,c in zip(chunk,lp,counts):
   if c!=len(code):continue
   result[i].append(dict(sim=sim,neural=s/len(code)**.7,value=str(val),program=prog))
 return result
def main():
 a=argparse.ArgumentParser();a.add_argument("checkpoint");a.add_argument("work");a.add_argument("external");a.add_argument("candidates");a.add_argument("index");a.add_argument("output");a.add_argument("--offset",type=int,default=0);a.add_argument("--limit",type=int,default=100000)
 q=a.parse_args();torch.set_num_threads(2);torch.set_num_interop_threads(1)
 m,vocab,epoch=load(q.checkpoint)
 rows=dataset("dev",Path(q.work),Path(q.external))[q.offset:q.offset+q.limit]
 t=time.perf_counter()
 p=subprocess.run([q.candidates,q.index],input="".join(" ".join(r["question"].split())+"\n" for r in rows)+"exit\n",text=True,capture_output=True,check=True)
 lines=p.stdout.splitlines();assert len(lines)==len(rows)
 lists=[]
 for l in lines:
  items=[]
  if l!="-":
   for x in l.split("\t"):
    s,v,program=x.split("|");items.append((float(s),Fraction(v),program))
  lists.append(items)
 out=[]
 weights=(0.,.25,.5,1.,2.,4.)
 with torch.inference_mode():
  for i in range(0,len(rows),16):
   r=rows[i:i+16];cand=lists[i:i+16];scored=score_batch(m,vocab,[x["question"] for x in r],cand)
   for row,raw,candidates in zip(r,cand,scored):
    gold=Fraction(row["gold"]);record=dict(id=row["id"],raw=len(raw),scored=len(candidates),oracle=any(v==gold for _,v,_ in raw),scored_oracle=any(Fraction(z["value"])==gold for z in candidates),ranks={})
    for w in weights:
     if candidates:
      ranked=sorted(candidates,key=lambda x:(-(math.log(x["sim"])+w*x["neural"]),x["program"]))
      best=ranked[0];value=Fraction(best["value"]);record["ranks"][str(w)]=dict(best,correct=value==gold)
    out.append(record)
 Path(q.output).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in out))
 print("epoch",epoch,"offset",q.offset,"all",len(out),"raw_oracle",sum(x["oracle"] for x in out),"scored_oracle",sum(x["scored_oracle"] for x in out),"correct",{str(w):sum(x["ranks"].get(str(w),{}).get("correct",False) for x in out) for w in weights},"wall_s",round(time.perf_counter()-t,3))
if __name__=="__main__":main()

"""Bounded deterministic CPU epochs; checkpoint after each epoch."""
import argparse,hashlib,json,random,time
from pathlib import Path
import torch
import torch.nn.functional as F
from data import *
from model import Model
def state_digest(model):
 h=hashlib.sha256()
 for k,v in sorted(model.state_dict().items()):
  h.update(k.encode());h.update(str(tuple(v.shape)).encode())
  h.update(bytes(v.detach().cpu().contiguous().view(torch.uint8).flatten().tolist()))
 return h.hexdigest()
def batch(rows,vocab):
 enc=[encode(w,n,vocab) for w,n,p in rows]
 width=max(len(a) for a,b,c in enc);steps=max(len(p) for w,n,p in rows)
 x=torch.zeros((len(rows),width),dtype=torch.long)
 f=torch.zeros((len(rows),width,4))
 slots=torch.full((len(rows),8),-1,dtype=torch.long)
 y=torch.full((len(rows),steps),PAD,dtype=torch.long)
 targets=torch.full_like(y,-100)
 for i,((ids,pos,feats),(_,_,p)) in enumerate(zip(enc,rows)):
  x[i,:len(ids)]=torch.tensor(ids);f[i,:len(ids)]=torch.tensor(feats)
  slots[i,:len(pos)]=torch.tensor(pos);y[i,:len(p)]=torch.tensor([BOS]+p[:-1])
  targets[i,:len(p)]=torch.tensor(p)
 return x,f,slots,y,targets
def main():
 a=argparse.ArgumentParser();a.add_argument("fit");a.add_argument("checkpoint");a.add_argument("epochs",type=int)
 q=a.parse_args();torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(2026121510)
 rows=read_fit(q.fit);assert rows
 path=Path(q.checkpoint)
 if path.exists():
  ck=torch.load(path,weights_only=True,map_location="cpu");words=ck["vocab"];start=ck["epoch"]
 else:words=vocabulary(rows);start=0;ck=None
 vocab={w:i for i,w in enumerate(words)};m=Model(len(words));opt=torch.optim.AdamW(m.parameters(),lr=.0015,weight_decay=.01)
 if ck:
  m.load_state_dict(ck["model"]);opt.load_state_dict(ck["optimizer"])
  torch.set_rng_state(ck["rng"])
 print("examples",len(rows),"vocab",len(words),"parameters",sum(p.numel() for p in m.parameters()),"resume",start,flush=True)
 for epoch in range(start,start+q.epochs):
  # Bucket by length in batches to limit padding, randomize batch order.
  order=list(range(len(rows)));rng=random.Random(2026121510+epoch);rng.shuffle(order)
  chunks=[]
  for k in range(0,len(order),384):
   pool=sorted(order[k:k+384],key=lambda i:len(rows[i][0]))
   chunks.extend(pool[j:j+32] for j in range(0,len(pool),32))
  rng.shuffle(chunks);m.train();total=correct=tokens=0;t=time.perf_counter()
  for indices in chunks:
   x,f,s,y,target=batch([rows[i] for i in indices],vocab)
   opt.zero_grad(set_to_none=True);logits=m(x,f,s,y)
   loss=F.cross_entropy(logits.reshape(-1,C),target.flatten(),ignore_index=-100)
   loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);opt.step()
   mask=target.ne(-100);n=int(mask.sum());total+=float(loss.detach())*n
   correct+=int((logits.argmax(-1).eq(target)&mask).sum());tokens+=n
  out={"epoch":epoch+1,"vocab":words,"model":m.state_dict(),"optimizer":opt.state_dict(),"rng":torch.get_rng_state()}
  temp=path.with_suffix(".tmp");torch.save(out,temp);temp.replace(path)
  print("epoch",epoch+1,"tokens",tokens,"loss",round(total/tokens,5),"teacher_acc",round(correct/tokens,5),"wall_s",round(time.perf_counter()-t,3),"state_sha256",state_digest(m),flush=True)
if __name__=="__main__":main()

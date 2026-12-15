"""Learn operation/constant inventory and expression length from training programs.
Complement lossy pair relations; use no answer values as inference features.
"""
import collections,math,sys
from pathlib import Path
import numpy as np
from graph import H,features,tokenize,prefix,OP,Classifier
K=25 # 21 constants and 4 operators
def descriptor(q):
 p=tokenize(q)
 if not p:return None
 words,nums=p;n=len(nums)
 tail=words[-20:]
 f=["n:"+str(n)]+["u:"+w for w in words]+["b:"+a+"|"+b for a,b in zip(words,words[1:])]+["g:"+w for w in tail]+["gb:"+a+"|"+b for a,b in zip(tail,tail[1:])]
 for i,v in enumerate(nums):
  f+=["slot:"+str(i)+":int:"+str(v.denominator==1),"slot:"+str(i)+":mag:"+str(min(12,int(math.log10(float(abs(v))+1))))]
 return features(f)
def target(code):
 z=np.zeros(K,np.float32)
 for t in code:
  if t>=8:z[t-8]=1
 return z,sum(t>=OP for t in code)-1
class Inventory:
 def __init__(self):
  self.w=np.zeros((H,K),np.float32);self.length=Classifier(7)
 def train(self,rows):
  rng=np.random.default_rng(2026121515)
  width=max(len(f) for f,y,n in rows);x=np.zeros((len(rows),width),np.int32)
  scale=np.zeros((len(rows),1),np.float32);labels=np.stack([y for f,y,n in rows])
  for i,(f,y,n) in enumerate(rows):x[i,:len(f)]=f;scale[i]=1/math.sqrt(len(f))
  acc=np.full_like(self.w,.1)
  for epoch in range(5):
   total=0.
   for ix in np.array_split(rng.permutation(len(rows)),math.ceil(len(rows)/128)):
    f=x[ix];s=scale[ix];y=labels[ix]
    z=self.w[f].sum(1)*s;p=1/(1+np.exp(-np.clip(z,-30,30)))
    total+=float((np.logaddexp(0,z)-y*z).sum())
    grad=np.zeros_like(self.w);np.add.at(grad,f,((p-y)*s)[:,None,:]);grad[0]=0;grad/=len(ix)
    acc+=grad*grad;self.w-=.3*grad/np.sqrt(acc)
   print("inventory epoch",epoch+1,"loss",round(total/(len(rows)*K),6),flush=True)
  self.length.train([(f,n) for f,y,n in rows],4,2026121516)
 def predict(self,q):
  f=descriptor(q)
  if not f:return None
  z=self.w[f].sum(0)/math.sqrt(len(f));length=self.length.predict([f])[0]
  # Bernoulli log likelihood of present AND absent tokens; normalize groups.
  return -np.logaddexp(0,-z),-np.logaddexp(0,z),length
 def scores(self,q,codes):
  pred=self.predict(q)
  if pred is None:return None
  present,absent,length=pred
  t=[target(c) for c in codes]
  ys=np.stack([x[0] for x in t]);lens=[x[1] for x in t]
  ll=ys*present+(1-ys)*absent
  return ll[:,:21].mean(1)+ll[:,21:].mean(1)+length[lens]
 def save(self,path):np.savez(path,inventory=self.w,length=self.length.w)
 @classmethod
 def load(cls,path):
  m=cls()
  with np.load(path,allow_pickle=False) as a:
   m.w=a["inventory"];m.length.w=a["length"]
  assert m.w.shape==(H,K) and m.length.w.shape==(H,7)
  return m
def train(fit,out):
 rows=[]
 for l in Path(fit).read_text().splitlines():
  q,p=l.split("\t");f=descriptor(q);c=prefix(p)
  if f and c:
   n=len(tokenize(q)[1])
   if any(t<8 and t>=n for t in c):continue
   y,k=target(c)
   if not 0<=k<7:continue
   rows.append((f,y,k))
 print("inventory train",len(rows),flush=True);m=Inventory();m.train(rows);m.save(out)
if __name__=="__main__":train(sys.argv[1],sys.argv[2])

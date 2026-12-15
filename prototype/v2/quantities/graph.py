"""Quantity schema and expression-tree supervision, bounded and laboratory-only."""
import collections,hashlib,itertools,math,re,sys
from fractions import Fraction
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"contextual"))
from data import tokenize,prefix,evaluate,to_rpn,OP
import numpy as np
H=8192
# Stable hashed feature IDs; 0 reserved for padding.
def features(xs):
 return sorted({1+int.from_bytes(hashlib.blake2s(x.encode(),digest_size=4).digest(),"little")%(H-1) for x in xs})
def schema(question):
 p=tokenize(question)
 if not p:return None
 words,nums=p;n=len(nums);pos=[words.index("@"+str(i)) for i in range(n)]
 last=max((i+1 for i,w in enumerate(words[:-1]) if w in (".","?",";")),default=0)
 goal=[w for w in words[last:] if not w.startswith("@")]
 if not goal:goal=words[-15:]
 def local(i):
  at=pos[i];lo=max(0,at-5);hi=min(len(words),at+6)
  return [("near:"+str(j-at)+":"+words[j]) for j in range(lo,hi) if j!=at and not words[j].startswith("@")]
 def unit(i):
  return next((w for w in words[pos[i]+1:pos[i]+4] if w.isalpha() and w not in {"of","a","an","the","and","to","in","per","each"}),"")
 globalf=["n:"+str(n)]+["g:"+w for w in goal]+["gb:"+a+"|"+b for a,b in zip(goal,goal[1:])]
 units=[unit(i) for i in range(n)]
 relevance=[]
 for i in range(n):
  fs=globalf+local(i)+["idx:"+str(i),"unit:"+units[i],"unitgoal:"+str(units[i] in goal),"int:"+str(nums[i].denominator==1),"zero:"+str(nums[i]==0),"magnitude:"+str(min(12,int(math.log10(float(abs(nums[i]))+1)))),"rank:"+str(sum(v<nums[i] for v in nums))]
  relevance.append(features(fs))
 pairs=[]
 for i,j in itertools.combinations(range(n),2):
  between=words[pos[i]+1:pos[j]]
  fs=globalf+["a"+s for s in local(i)]+["b"+s for s in local(j)]
  fs+=["dist:"+str(min(8,j-i)),"same_unit:"+str(bool(units[i]) and units[i]==units[j]),"ua:"+units[i],"ub:"+units[j],"pair:"+str(i)+":"+str(j),"cmp:"+str((nums[i]>nums[j])-(nums[i]<nums[j])),"same_sentence:"+str(not any(w in (".","?",";") for w in between))]
  fs+=["mid:"+w for w in between if not w.startswith("@")]
  pairs.append(features(fs))
 return nums,relevance,pairs
def signature(code,n):
 """Counts 0,1,2+ and pair LCA operator categories (mixed if repeated)."""
 count=np.zeros(n,dtype=np.int8);labels={}
 def walk(i):
  t=code[i]
  if t<OP:
   if t<8:
    if t>=n:raise ValueError("slot")
    count[t]=min(2,count[t]+1)
    return {t},i+1
   return set(),i+1
  a,j=walk(i+1);b,k=walk(j)
  for x in a:
   for y in b:
    if x==y:continue
    pair=tuple(sorted((x,y)))
    op=1 if t==OP else 2 if t==OP+2 else (3 if x<y else 4) if t==OP+1 else (5 if x<y else 6)
    labels.setdefault(pair,set()).add(op)
  return a|b,k
 _,end=walk(0)
 if end!=len(code):raise ValueError("tree")
 return count,np.array([next(iter(labels[p])) if len(labels.get(p,set()))==1 else 7 if p in labels else 0 for p in itertools.combinations(range(n),2)],dtype=np.int8)
class Classifier:
 """Sparse additive supervised multinomial model; no corpus text in weights."""
 def __init__(self,c):self.c=c;self.w=np.zeros((H,c),np.float32)
 def train(self,rows,epochs,seed):
  rng=np.random.default_rng(seed);labels=np.array([y for f,y in rows],np.int64)
  width=max(map(lambda r:len(r[0]),rows));x=np.zeros((len(rows),width),np.int32)
  scale=np.zeros((len(rows),1),np.float32)
  for i,(f,y) in enumerate(rows):
   x[i,:len(f)]=f;scale[i]=1/math.sqrt(len(f))
  acc=np.full_like(self.w,.1)
  for e in range(epochs):
   total=0;good=0
   for ids in np.array_split(rng.permutation(len(rows)),math.ceil(len(rows)/128)):
    f=x[ids];s=scale[ids];y=labels[ids]
    z=self.w[f].sum(1)*s;good+=int((z.argmax(1)==y).sum())
    z-=z.max(1,keepdims=True);p=np.exp(z);p/=p.sum(1,keepdims=True)
    total-=float(np.log(np.maximum(1e-20,p[np.arange(len(y)),y])).sum())
    p[np.arange(len(y)),y]-=1
    grad=np.zeros_like(self.w)
    np.add.at(grad,f,(p*s)[:,None,:])
    grad[0]=0;grad/=len(y);acc+=grad*grad;self.w-=.25*grad/np.sqrt(acc)
   print("fit",self.c,"epoch",e+1,"rows",len(rows),"loss",round(total/len(rows),5),"accuracy",round(good/len(rows),5),flush=True)
 def predict(self,rows):
  if not rows:return np.empty((0,self.c),np.float32)
  z=np.stack([self.w[f].sum(0)/math.sqrt(len(f)) for f in rows])
  z-=z.max(1,keepdims=True);return z-np.log(np.exp(z).sum(1,keepdims=True))
def bank_for(n,counts):
 # All observed templates retained, plus compositional hypotheses with up to 3
 # distinct quantities; no answers or source question text stored.
 codes=collections.Counter(counts)
 for i,j in itertools.permutations(range(n),2):
  for op in range(OP,OP+4):codes.setdefault((op,i,j),0)
 if n<=5:
  for i,j,k in itertools.permutations(range(n),3):
   for a,b in itertools.product(range(OP,OP+4),repeat=2):
    codes.setdefault((a,b,i,j,k),0);codes.setdefault((a,i,b,j,k),0)
 return codes
def train(fit,out):
 rows=[[],[]];banks=collections.defaultdict(collections.Counter);accepted=0
 for line in Path(fit).read_text().splitlines():
  q,p=line.split("\t");g=schema(q);code=prefix(p)
  if not g or code is None:continue
  nums,rf,pf=g
  if any(t<8 and t>=len(nums) for t in code):continue
  n=len(nums);r,edges=signature(code,n);banks[n][tuple(code)]+=1;accepted+=1
  rows[0].extend(zip(rf,map(int,r)));rows[1].extend(zip(pf,map(int,edges)))
 rel=Classifier(3);pair=Classifier(8)
 print("accepted",accepted,"supervised",len(rows[0]),len(rows[1]),flush=True)
 rel.train(rows[0],4,2026121512);pair.train(rows[1],4,2026121513)
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 arr={"relevance":rel.w,"pair":pair.w}
 for n in range(2,9):
  bank=bank_for(n,banks[n]);codes=sorted(bank)
  r,p=zip(*(signature(c,n) for c in codes))
  arr["codes"+str(n)]=np.array([list(c)+[-1]*(15-len(c)) for c in codes],np.int8)
  arr["r"+str(n)]=np.stack(r);arr["p"+str(n)]=np.stack(p)
  arr["prior"+str(n)]=np.log1p(np.array([bank[c] for c in codes],np.float32))
  print("bank",n,len(codes),"observed",len(banks[n]),flush=True)
 np.savez(out/"graph.npz",**arr)
class Graph:
 def __init__(self,path):
  self.a=dict(np.load(path,allow_pickle=False));self.rel=Classifier(3);self.pair=Classifier(8)
  self.rel.w=self.a["relevance"];self.pair.w=self.a["pair"]
  assert self.rel.w.shape==(H,3) and self.pair.w.shape==(H,8)
 def rank(self,q,weights=(0.,.25,.5,1.)):
  g=schema(q)
  if not g:return None
  nums,rf,pf=g;n=len(nums);a=self.a
  codes=a["codes"+str(n)];r=a["r"+str(n)];p=a["p"+str(n)]
  rel=self.rel.predict(rf);pair=self.pair.predict(pf)
  # Mean log likelihood avoids penalizing inputs for number of graph edges.
  rscore=rel[np.arange(n),r].mean(1)
  pscore=pair[np.arange(len(pf)),p].mean(1)
  prior=a["prior"+str(n)];base=rscore+pscore
  result={}
  for w in weights:
   s=base+w*prior
   ix=np.argsort(-s,kind="stable")[:128]
   candidates=[]
   for i in ix:
    code=tuple(int(x) for x in codes[i] if x>=0);v=evaluate(code,nums)
    if v is not None:candidates.append((float(s[i]),code,v))
   result[str(w)]=candidates
  return result
if __name__=="__main__":train(sys.argv[1],sys.argv[2])

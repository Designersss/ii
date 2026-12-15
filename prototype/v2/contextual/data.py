"""Typed quantities and prefix program examples. No test labels used in training."""
import collections,re,math
from fractions import Fraction
from pathlib import Path
NUM=re.compile(r"(?<![A-Za-z0-9_])\d+(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_])")
WORD=re.compile(r"[a-z0-9_]+|[?%$.,:;]",re.I)
CONSTANTS=(0,1,2,3,4,5,6,7,8,9,10,12,15,20,24,25,30,50,60,100,1000)
TOKENS=tuple("n"+str(i) for i in range(8))+tuple("c"+str(i) for i in CONSTANTS)+("+","-","*","/")
ID={s:i for i,s in enumerate(TOKENS)}
OP=29; BOS=33; PAD=34; C=33; L=128; T=15
assert len(TOKENS)==C and TOKENS[OP:]==("+","-","*","/")
def tokenize(q):
 if len(q)>1800:return None
 n=[];parts=[];end=0
 for m in NUM.finditer(q):
  try:v=Fraction(m.group().replace(",",""))
  except ValueError:return None
  if len(n)>=8 or abs(v)>10**12 or v.denominator>10**8:return None
  parts.extend(WORD.findall(q[end:m.start()].lower()))
  parts.append("@"+str(len(n)));n.append(v);end=m.end()
 parts.extend(WORD.findall(q[end:].lower()))
 if len(n)<2 or len(parts)>L:return None
 return parts,n
def prefix(rpn):
 stack=[]
 for t in rpn.split():
  if t not in ID:return None
  i=ID[t]
  if i>=OP:
   if len(stack)<2:return None
   b=stack.pop();a=stack.pop();stack.append([i]+a+b)
  else:stack.append([i])
 if len(stack)!=1:return None
 p=stack[0]
 if len(p)>T or p[0]<OP or not any(x<8 for x in p):return None
 return p
def read_fit(path):
 out=[]
 for line in Path(path).read_text().splitlines():
  q,p=line.split("\t");parsed=tokenize(q);p=prefix(p)
  if parsed is None or p is None:continue
  words,ns=parsed
  if any(t<8 and t>=len(ns) for t in p):continue
  out.append((words,ns,p))
 return out
def vocabulary(rows):
 counts=collections.Counter(w for words,_,_ in rows for w in words if not w.startswith("@"))
 return ["<pad>","<unk>"]+["@"+str(i) for i in range(8)]+[w for w,_ in sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:4086]]
def encode(words,ns,vocab):
 ids=[vocab.get(w,1) for w in words]
 positions=[words.index("@"+str(i)) for i in range(len(ns))]
 features=[[0.,0.,0.,0.] for _ in words]
 vals=[float(v) for v in ns]
 for i,pos in enumerate(positions):
  v=vals[i]
  features[pos]=[math.log1p(abs(v))/20.,float(ns[i].denominator==1),sum(x<v for x in vals)/max(1,len(vals)-1),float(v==0)]
 return ids,positions,features
def evaluate(code,ns):
 """Independently execute a prefix tree using exact bounded rationals."""
 def step(i):
  if i>=len(code):raise ValueError("short")
  t=code[i]
  if t<8:return ns[t],i+1
  if t<OP:return Fraction(CONSTANTS[t-8]),i+1
  a,j=step(i+1);b,k=step(j)
  v=a+b if t==OP else a-b if t==OP+1 else a*b if t==OP+2 else a/b
  if abs(v)>10**12 or v.denominator>10**8:raise ValueError("range")
  return v,k
 try:
  v,j=step(0)
  return v if j==len(code) and any(t<8 for t in code) else None
 except (ValueError,ZeroDivisionError,IndexError):return None
def to_rpn(code):
 def walk(i):
  t=code[i]
  if t<OP:return [TOKENS[t]],i+1
  a,j=walk(i+1);b,k=walk(j)
  return a+b+[TOKENS[t]],k
 return " ".join(walk(0)[0])

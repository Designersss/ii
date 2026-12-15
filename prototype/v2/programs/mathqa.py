"""Use only MathQA train, licensed Apache-2.0. Strict exact numeric option validation."""
import collections,hashlib,json,re,sys,zipfile
from pathlib import Path
from fractions import Fraction
from extract import nums,CONSTANTS
archive=Path(sys.argv[1]);out=Path(sys.argv[2])
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
with zipfile.ZipFile(archive) as z:data=json.loads(z.read("train.json"))
assert len(data)==29837
OPS={"add":"+","subtract":"-","multiply":"*","divide":"/"}
def derive(r):
 q=r["Problem"];ns=nums(q)
 if not 2<=len(ns)<=8 or any(abs(v)>10**9 for v in ns):raise ValueError("number count")
 opts=dict((m.group(1),m.group(2).strip()) for m in re.finditer(r"(?:^|,\s*)([a-e])\s*\)\s*(.*?)(?=,\s*[a-e]\s*\)|$)",r["options"]))
 opt=opts.get(r["correct"].strip().lower(),"")
 ms=nums(opt)
 if len(ms)!=1 or not re.fullmatch(r"[\s\$₹]*\d+(?:,\d{3})*(?:\.\d+)?\s*",opt):raise ValueError("option")
 gold=ms[0]
 prior=[]
 def arg(t):
  if re.fullmatch(r"n\d+",t):
   i=int(t[1:])
   if i>=len(ns):raise ValueError("slot")
   return ("n"+str(i),),ns[i]
  if re.fullmatch(r"#\d+",t):
   i=int(t[1:])
   if i>=len(prior):raise ValueError("dependency")
   return prior[i]
  if t.startswith("const_"):
   v=Fraction(t[6:].replace("_","."))
   if v not in CONSTANTS:raise ValueError("constant")
   return ("c"+str(v),),v
  raise ValueError("argument")
 for x in r["linear_formula"].strip("|").split("|"):
  m=re.fullmatch(r"([a-z_]+)\(([^,]+),([^,]+)\)",x.strip())
  if not m or m[1] not in OPS:raise ValueError("operation")
  p,a=arg(m[2].strip());q,b=arg(m[3].strip());op=OPS[m[1]]
  if op in ("+","*") and q<p:p,q=q,p
  v=a+b if op=="+" else a-b if op=="-" else a*b if op=="*" else a/b
  code=p+q+(op,)
  if len(code)>15 or abs(v)>10**12 or v.denominator>10**8:raise ValueError("bound")
  prior.append((code,v))
 if not prior or prior[-1][1]!=gold or not any(t.startswith("n") for t in prior[-1][0]):raise ValueError("answer")
 return prior[-1][0]
counts=collections.Counter()
with out.open("w") as f:
 for r in data:
  try:p=derive(r)
  except (ValueError,ZeroDivisionError,IndexError,OverflowError) as e:
   counts[str(e)]+=1;continue
  f.write(" ".join(r["Problem"].split())+"\t"+" ".join(p)+"\n")
  counts["accepted"]+=1
print("MathQA train",dict(counts))

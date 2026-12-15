"""Derive restricted executable programs from licensed GSM8K train traces.
Never reads test data. AST is interpreted, not evaluated as Python code.
"""
import ast,collections,hashlib,json,re,sys
from fractions import Fraction
from pathlib import Path
NUM=re.compile(r"(?<![A-Za-z0-9_])\d+(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_])")
CALC=re.compile(r"<<([^<>]+)>>")
OPS={ast.Add:"+",ast.Sub:"-",ast.Mult:"*",ast.Div:"/"}
CONSTANTS={Fraction(x) for x in (0,1,2,3,4,5,6,7,8,9,10,12,15,20,24,25,30,50,60,100,1000)}
def nums(q):
 return [Fraction(m.group().replace(",","")) for m in NUM.finditer(q)]
def prog(expr, qnums, previous):
 tree=ast.parse(expr.replace(",","").strip(),mode="eval").body
 def node(n):
  if isinstance(n,ast.Constant) and type(n.value) in (int,float):
   v=Fraction(str(n.value))
   # Prefer prior computed result; ambiguity between distinct original
   # quantities is rejected rather than silently picking a position.
   matches=[i for i,x in enumerate(qnums) if x==v]
   prior=[p for x,p in previous if x==v]
   if prior:
    if matches and len(set(prior))>1:raise ValueError("ambiguous dependency")
    return prior[-1],v
   if len(matches)==1:return ("n"+str(matches[0]),),v
   if len(matches)>1:raise ValueError("duplicate number")
   if v in CONSTANTS:return ("c"+str(v),),v
   raise ValueError("unbound constant")
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
   p,v=node(n.operand);return ("c0",)+p+("-",),-v
  if isinstance(n,ast.BinOp) and type(n.op) in OPS:
   p,a=node(n.left);q,b=node(n.right);op=OPS[type(n.op)]
   if op in ("+","*") and q<p:p,q=q,p
   v=a+b if op=="+" else a-b if op=="-" else a*b if op=="*" else a/b
   if abs(v)>10**12 or v.denominator>10**8:raise ValueError("range")
   return p+q+(op,),v
  raise ValueError("syntax")
 return node(tree)
def derive(r):
 q=r["question"];n=nums(q)
 if not 2<=len(n)<=8:raise ValueError("quantity count")
 if any(abs(x)>10**9 for x in n):raise ValueError("quantity range")
 annotations=CALC.findall(r["answer"])
 if not annotations or len(annotations)>12:raise ValueError("trace count")
 prior=[]
 for line in annotations:
  a,b=line.rsplit("=",1)
  p,v=prog(a,n,prior)
  if v!=Fraction(b.strip().replace(",","")):raise ValueError("trace mismatch")
  if len(p)>15:raise ValueError("program bound")
  prior.append((v,p))
 gold=Fraction(r["answer"].rsplit("####",1)[1].strip().replace(",",""))
 if prior[-1][0]!=gold:raise ValueError("final mismatch")
 p=prior[-1][1]
 if not any(t in OPS.values() for t in p) or not any(t.startswith("n") for t in p):raise ValueError("nontrivial")
 return len(n),p
def main():
 data=Path(sys.argv[1]).read_bytes()
 assert hashlib.sha256(data).hexdigest()=="17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465"
 output=Path(sys.argv[2]); output.mkdir(parents=True,exist_ok=True)
 counts=collections.Counter(); programs=collections.Counter(); split=collections.Counter()
 # Group exact normalized questions before splitting.
 with (output/"examples.jsonl").open("w") as f:
  for i,line in enumerate(data.splitlines()):
   r=json.loads(line);q=r["question"]
   key=" ".join(q.casefold().split())
   part="dev" if int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%5==0 else "fit"
   split[part]+=1
   try:k,p=derive(r)
   except (ValueError,ZeroDivisionError,SyntaxError,IndexError,OverflowError) as e:
    counts[str(e).split(" (")[0]]+=1;continue
   f.write(json.dumps({"row":i,"split":part,"question":q,"n":k,"program":p})+"\n")
   programs[k,p]+=1;counts["accepted_"+part]+=1
 print("split",dict(split),"extraction",dict(counts))
 print("programs",len(programs),"multiop",sum(n for (k,p),n in programs.items() if sum(t in OPS.values() for t in p)>1))
 print("most_common",programs.most_common(12))
if __name__=="__main__":main()

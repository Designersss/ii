"""Verify graph signatures, independent arithmetic replay and frozen evaluation records."""
import collections,hashlib,json,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from graph import Graph,signature,prefix,tokenize
from portfolio import rows_for
w,d=map(Path,sys.argv[1:3]);archive=sys.argv[3]
def check(code,n,r,p):
 a,b=signature(prefix(code),n);assert a.tolist()==r and b.tolist()==p,(code,a,b)
check("n0 n1 +",2,[1,1],[1])
check("n1 n0 -",2,[1,1],[4])
check("n0 n1 /",3,[1,1,0],[5,0,0])
check("n0 n1 * n2 +",3,[1,1,1],[2,1,1])
check("n0 n1 + n0 n1 * -",2,[2,2],[7])
def replay(program,nums):
 stack=[]
 for t in program.split():
  if t in ("+","-","*","/"):
   b=stack.pop();a=stack.pop()
   v=a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else a/b
   assert abs(v)<=10**12 and v.denominator<=10**8
   stack.append(v)
  else:stack.append(nums[int(t[1:])] if t.startswith("n") else Fraction(t[1:]))
 assert len(stack)==1
 return stack[0]
from graph import to_rpn
raw={};total=0
for mode in ("dev","heldout"):
 rows=rows_for(d,mode,archive)
 raw[mode]={}
 for suffix in ("raw","portfolio"):
  p=w/(mode+"-"+suffix+".jsonl");b=p.read_bytes()
  records=[json.loads(l) for l in b.splitlines()]
  assert len(records)==len(rows)
  for row,r in zip(rows,records):
   assert row["id"]==r["id"]
   for k,x in r["ranks"].items():
    nums=tokenize(row["question"])[1]
    program=x["program"] if "program" in x else to_rpn(x["code"])
    value=replay(program,nums)
    assert value==Fraction(x["value"])
    assert x["correct"]==(row["gold"] is not None and value==row["gold"])
    total+=1
  keys=sorted({k for r in records for k in r["ranks"]})
  raw[mode][suffix]={"sha256":hashlib.sha256(b).hexdigest(),"ids":[r["id"] for r in records],"scoreable":"".join("1" if r["scoreable"] else "0" for r in records),"codes":{k:"".join("U" if not r["scoreable"] else "R" if k not in r["ranks"] else "C" if r["ranks"][k]["correct"] else "W" for r in records) for k in keys}}
  if suffix=="raw":
   raw[mode][suffix]["oracle128"]={k:"".join("1" if r["ranks"].get(k,{}).get("oracle128") else "0" for r in records) for k in keys}
Path(sys.argv[4]).write_text(json.dumps(raw,separators=(",",":"))+"\n")
print("5 signature controls PASS; independent RPN replay",total)
print("model bytes",(w/"graph.npz").stat().st_size,"sha256",hashlib.sha256((w/"graph.npz").read_bytes()).hexdigest())

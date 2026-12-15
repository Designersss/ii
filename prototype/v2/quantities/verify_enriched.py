"""Independent RPN replay of enriched predictions and compact result index."""
import hashlib,json,sys
from fractions import Fraction
from pathlib import Path
from enriched import dataset
from graph import tokenize
from inventory import target
from graph import prefix
w,d=map(Path,sys.argv[1:3]);archive=sys.argv[3]
y,n=target(prefix("n0 c2 * n1 +"))
assert n==1 and y.sum()==3 and y[2] and y[21] and y[23]
def replay(program,nums):
 s=[]
 for t in program.split():
  if t in ("+","-","*","/"):
   b=s.pop();a=s.pop()
   v=a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else a/b
   assert abs(v)<=10**12 and v.denominator<=10**8
   s.append(v)
  else:s.append(nums[int(t[1:])] if t.startswith("n") else Fraction(t[1:]))
 assert len(s)==1
 return s[0]
result={};total=0
for mode in ("dev","heldout"):
 rows=dataset(d,mode,archive)
 b=(w/(mode+"-enriched.jsonl")).read_bytes();records=list(map(json.loads,b.splitlines()))
 assert len(rows)==len(records)
 for r,record in zip(rows,records):
  assert r["id"]==record["id"]
  for kind in ("graph","lexical"):
   for x in record[kind].values():
    v=replay(x["program"],tokenize(r["question"])[1])
    assert v==Fraction(x["value"])
    assert x["correct"]==(r["gold"] is not None and v==r["gold"])
    total+=1
 result[mode]={"sha256":hashlib.sha256(b).hexdigest(),"ids":[r["id"] for r in records],"scoreable":"".join("1" if r["scoreable"] else "0" for r in records)}
 for kind in ("graph","lexical"):
  keys=sorted({k for r in records for k in r[kind]})
  result[mode][kind]={k:"".join("U" if not r["scoreable"] else "R" if k not in r[kind] else "C" if r[kind][k]["correct"] else "W" for r in records) for k in keys}
Path(sys.argv[4]).write_text(json.dumps(result,separators=(",",":"))+"\n")
print("inventory target control PASS; independent enriched replay",total)

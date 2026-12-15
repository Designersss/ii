"""Independent RPN replay of all emitted dev and reranked candidate programs."""
import json,sys,hashlib
from pathlib import Path
from fractions import Fraction
from data import tokenize,prefix,to_rpn,evaluate
w=Path(sys.argv[1]);work=Path(sys.argv[2])
def replay(program,values):
 stack=[]
 for t in program.split():
  if t in "+-*/":
   b=stack.pop();a=stack.pop();v=a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else a/b
   assert abs(v)<=10**12 and v.denominator<=10**8
   stack.append(v)
  else:stack.append(values[int(t[1:])] if t.startswith("n") else Fraction(t[1:]))
 assert len(stack)==1
 return stack[0]
q=tokenize("A box has 3 items and costs 4.5 dollars.")
assert q and q[1]==[Fraction(3),Fraction(9,2)]
p=prefix("n0 n1 /");assert p and evaluate(p,q[1])==Fraction(2,3) and to_rpn(p)=="n0 n1 /"
assert prefix("n0 +") is None and prefix("n0") is None and tokenize("No quantities") is None
assert evaluate(p,[Fraction(1),Fraction(0)]) is None
data=[json.loads(l) for l in (work/"dev.jsonl").read_text().splitlines()]
n=0;summary={};raw={}
for mode in ("dev","rank"):
 rows=[];digests=[]
 for off in (0,400,800,1200):
  b=(w/f"{mode}-{off}.jsonl").read_bytes()
  digests.append(hashlib.sha256(b).hexdigest());rows.extend(map(json.loads,b.splitlines()))
 assert len(rows)==len(data)==1442
 codes={}
 for ref,r in zip(data,rows):
  assert r["id"]==ref["id"]
  candidates=[r] if mode=="dev" and r["candidate"] else list(r["ranks"].values()) if mode=="rank" else []
  for c in candidates:
   parsed=tokenize(ref["question"]);assert parsed
   value=replay(c["program"],parsed[1]);assert value==Fraction(c["value"])
   assert c["correct"]==(value==Fraction(ref["gold"]));n+=1
 if mode=="dev":
  codes["context"]="".join("C" if r["correct"] else "W" if r["candidate"] else "R" for r in rows)
 else:
  codes["oracle"]="".join("1" if r["oracle"] else "0" for r in rows)
  for k in ("0.0","0.25","0.5","1.0","2.0","4.0"):
   codes[k]="".join("C" if r["ranks"].get(k,{}).get("correct") else "W" if k in r["ranks"] else "R" for r in rows)
 raw[mode]={"n":len(rows),"sha256_by_chunk":digests,"codes":codes}
b=(w/"mathqa-test.jsonl").read_bytes();rows=[json.loads(l) for l in b.splitlines()]
assert len(rows)==512 and len({r["id"] for r in rows})==512
raw["mathqa"]={"n":len(rows),"sha256":hashlib.sha256(b).hexdigest(),"ids":[r["id"] for r in rows],"scoreable":"".join("1" if r["scoreable"] else "0" for r in rows),"codes":{k:"".join("C" if r[k]["correct"] else "U" if not r["scoreable"] else "W" if r[k]["candidate"] else "R" for r in rows) for k in ("lexical","context","hybrid")}}
Path(sys.argv[3]).write_text(json.dumps(raw,separators=(",",":"))+"\n")
print("parser/execution controls PASS, independent replayed candidates",n)

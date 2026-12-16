"""Independent arithmetic, source and accounting audit of private predictions."""
import collections,hashlib,json,re,sys,subprocess
from fractions import Fraction
from pathlib import Path
from solve import read,cal,kernel,num
root,w=map(Path,sys.argv[1:3])
binary,projection=sys.argv[3:5]
train=read(root,"train");fit=[r for r in train if not cal(r)];calrows=[r for r in train if cal(r)];dev=read(root,"dev")
overlap=[]
for a,b in ((fit,calrows),(fit,dev),(calrows,dev)):
 assert not {r["filename"] for r in a}&{r["filename"] for r in b}
 assert not {r["id"] for r in a}&{r["id"] for r in b}
 normalize=lambda s:" ".join(re.findall(r"[a-z]+|\d+",s.lower()))
 overlap.append(len({normalize(r["qa"]["question"]) for r in a}&{normalize(r["qa"]["question"]) for r in b}))
def parse(s):
 return Fraction(s.rstrip("%").replace(",",""))/(100 if s.endswith("%") else 1)
def calc(op,a,b):
 if op=="add":return a+b
 if op=="subtract":return a-b
 if op=="multiply":return a*b
 if op=="divide":return a/b
 assert op=="greater";return a>b
out={"exact_question_overlap":overlap};checks=0
for split,rows in (("cal",calrows),("dev",dev)):
 raw=(w/(split+"-records.json")).read_bytes();records=json.loads(raw);assert len(rows)==len(records)
 counts=collections.Counter();codes=[]
 for r,p in zip(rows,records):
  counts["n"]+=1
  counts["supported_gold"]+=p["supported_gold"]
  if not p["candidate"]:
   codes.append("R");counts["refused"]+=1;continue
  vals=[];src=[]
  for loc,a,b,v in p["evidence"]:
   typ,i,j=loc
   text=r["table"][i][j] if typ=="table" else (r["pre_text"]+r["post_text"])[i]
   assert 0<=a<b<=len(text)
   val=parse(text[a:b]);assert val==Fraction(v);vals.append(val);src.append(typ+"_"+str(i));checks+=1
  v=calc(p["op"],*vals)
  assert str(v)==p["value"]
  gold=r["qa"]["exe_ans"]
  try:correct=(gold==("yes" if v else "no")) if isinstance(v,bool) else abs(float(v)-float(gold))<=1e-5*max(1.,abs(float(gold)))
  except (TypeError,ValueError):correct=False
  assert p["correct"]==correct
  counts["candidate"]+=1;counts["correct"]+=correct;counts["wrong"]+=not correct
  counts["program_exact"]+=p["program_exact"]
  counts["same_values"]+=vals[0]==vals[1]
  counts["both_gold_source_rows"]+=all(s in r["qa"]["gold_inds"] for s in src)
  codes.append("C" if correct else "W")
 out[split]={"counts":dict(counts),"codes":"".join(codes),"sha256":hashlib.sha256(raw).hexdigest()}
# Fixed arithmetic controls; native kernel traces reduced to rational answers.
cases=[(1,Fraction(1,2),Fraction(1,3)),(2,Fraction(-4,7),Fraction(2,5)),(3,Fraction(-3,4),Fraction(8,9)),(4,Fraction(5,6),Fraction(-2,3)),(5,Fraction(1,3),Fraction(2,7)),(5,Fraction(1,3),Fraction(1,3))]
commands=[kernel(o,a,b) for o,a,b in cases]
assert kernel(4,Fraction(1),Fraction(0))==[]
assert num("12.5%")==Fraction(1,8)
p=subprocess.run([binary,projection],input="\n".join(s for c in commands for s in c)+"\nexit\n",text=True,capture_output=True,check=True)
lines=iter(p.stdout.splitlines())
for (o,a,b),cmd in zip(cases,commands):
 vals=[]
 for _ in cmd:
  fields=next(lines).split("\t");assert fields[0]=="bound_result";vals.append(int(fields[2]))
 v=bool(vals[0]) if o==5 else Fraction(*vals)
 assert v==calc(["other","add","subtract","multiply","divide","greater"][o],a,b)
assert next(lines,None) is None
out["source_checks"]=checks;out["controls"]=8
Path(sys.argv[5]).write_text(json.dumps(out,sort_keys=True,separators=(",",":"))+"\n")
print("audit",checks,"source/arithmetic checks; 8 controls PASS; exact normalized question overlaps",overlap)

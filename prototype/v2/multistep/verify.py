"""Independent arithmetic and source audit, plus fresh seeded register stress tests."""
import collections,hashlib,json,random,subprocess,sys
from fractions import Fraction
from pathlib import Path
from learn import external,compile_plan,CONST
import solve as s
d,w=map(Path,sys.argv[1:3])
binary=sys.argv[3]
def trace(p,vs):
 r=[]
 def get(t):
  return vs[int(t[1:])] if t.startswith("v") else CONST[t[1:]] if t.startswith("c") else r[int(t[1:])]
 for o,a,b in p:
  x,y=get(a),get(b)
  if o=="add":v=x+y
  elif o=="subtract":v=x-y
  elif o=="multiply":v=x*y
  elif o=="divide":v=x/y
  else:assert o=="greater";v=x>y
  r.append(v)
 return r
def text(v):return ("true" if v else "false") if isinstance(v,bool) else f"{v.numerator}/{v.denominator}"
def alltrace(p,vs):
 r=trace(p,vs);c=[];seen=set()
 for i,(o,a,b) in enumerate(p):
  for t in (a,b):
   if t.startswith("c") and t not in seen:seen.add(t);c.append(CONST[t[1:]])
  c.append(r[i])
 return "\t".join(map(text,vs+c))
def goldmatch(v,g,split):
 if isinstance(v,bool):return g==("yes" if v else "no")
 try:return abs(float(v)-float(g))<=1e-5*max(1.,abs(float(g)))
 except (ValueError,TypeError):return False
summary={};commands=[];expected=[];checks=0
for split,rows in [("cal",[(r,r["qa"]) for r in s.read(d,"train") if s.cal(r)]),("tatqa",list(external(w/"tatqa-dev.json")))]:
 totals=collections.defaultdict(collections.Counter);codes=collections.defaultdict(list);hashes={}
 for off in range(0,len(rows),200):
  path=w/f"{split}-{off}-records.json";b=path.read_bytes();hashes[path.name]=hashlib.sha256(b).hexdigest()
  batch=json.loads(b)
  for mode,block in batch.items():
   rs=block["rows"];assert len(rs)==len(rows[off:off+200]);totals[mode].update(block["counts"])
   for (row,g),z in zip(rows[off:off+200],rs):
    if not z["candidate"]:codes[mode].append("R");continue
    vs=[]
    for loc,a,b,v in z["sources"]:
     source=row["table"][loc[1]][loc[2]] if loc[0]=="table" else (row["pre_text"]+row["post_text"])[loc[1]]
     assert 0<=a<b<=len(source);raw=source[a:b]
     val=Fraction(raw.rstrip("%").replace(",",""))/(100 if raw.endswith("%") else 1);assert val==Fraction(v);vs.append(val);checks+=1
    p=z["plan"];v=trace(p,vs)[-1];assert str(v)==z["value"]
    gold=g.get("exe_ans",g.get("answer"));numeric=isinstance(gold,(int,float)) and not isinstance(gold,bool)
    if split!="cal" and numeric and g.get("scale")=="percent":gold=gold/100
    c=goldmatch(v,gold,split) if split=="cal" or numeric else False
    assert c==z["correct"]
    codes[mode].append("C" if c else "W" if numeric or split=="cal" else "U")
    commands.append(compile_plan(p,vs));expected.append("bound_result\t"+alltrace(p,vs))
 for k,v in totals.items():print(split,k,dict(v),flush=True)
 summary[split]={"counts":{k:dict(v) for k,v in totals.items()},"codes":{k:"".join(v) for k,v in codes.items()},"raw_sha256":hashes}
selected=len(commands)
# Independent arithmetic traces, repeated references, varying depth, signs and fractions.
rng=random.Random(2026121630)
for i in range(2000):
 vs=[Fraction(rng.randrange(-15,16),rng.randrange(1,7)) for _ in range(3)]
 p=[("add","v0","v1"),("multiply","r0","v2"),("subtract","r1","v0"),("divide","r2","c2"),("add","r3","r0"),("greater","r4","v1")]
 n=rng.randrange(2,7);p=p[:n]
 commands.append(compile_plan(p,vs));expected.append("bound_result\t"+alltrace(p,vs))
bad=[("0 10","invalid"),("1 0 literal 1 1","budget"),("1 1 literal 1 0","unresolved"),("1 1 literal 1000000000001 1","unresolved"),("1 1 add 0 0","invalid"),("3 3 literal 1 1 literal 0 1 divide 0 1","unresolved"),("4 4 literal 1 1 literal 2 1 greater 0 1 add 2 1","invalid"),("2 2 literal 1000000000000 1 multiply 0 0","unresolved"),("1 1 literal 1 1 extra","invalid"),("1 1 bogus 0 0","invalid"),("1 1 literal -2 -4","bound_result\t1/2")]
commands += [x for x,y in bad];expected += [y for x,y in bad]
proc=subprocess.run([binary],input="\n".join(commands)+"\nexit\n",text=True,capture_output=True,check=True)
actual=proc.stdout.splitlines();assert len(actual)==len(expected)
for i,(a,b) in enumerate(zip(actual,expected)):assert a==b,(i,a,b)
summary["audit"]={"selected_plans":selected,"selected_source_checks":checks,"synthetic":2000,"controls":len(bad),"trace_sha256":hashlib.sha256(proc.stdout.encode()).hexdigest()}
train={" ".join(s.words(r["qa"]["question"])) for r in s.read(d,"train")}
external_q={" ".join(s.words(r["qa"]["question"])) for r,g in external(w/"tatqa-dev.json")}
summary["exact_normalized_question_overlap"]=len(train&external_q)
Path(sys.argv[4]).write_text(json.dumps(summary,sort_keys=True,separators=(",",":"))+"\n")
print(summary["audit"],"normalized question overlap",summary["exact_normalized_question_overlap"])

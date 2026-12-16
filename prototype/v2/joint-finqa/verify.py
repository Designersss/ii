"""Audit source offsets and computed values independently of ranking."""
import collections,hashlib,json,re,sys
from fractions import Fraction
from pathlib import Path
from joint import read
import solve as s
d,w=map(Path,sys.argv[1:3])
fit=[r for r in read(d,"train") if not s.cal(r)]
cal=[r for r in read(d,"train") if s.cal(r)]
test=read(d,"test");dev=read(d,"dev")
def keys(rows,k):return {r[k] for r in rows}
def norm(q):return " ".join(re.findall(r"[a-z]+|\d+",q.lower()))
overlap={}
for name,rows in [("fit",fit),("cal",cal),("dev",dev)]:
 overlap[name]={"filename":len(keys(rows,"filename")&keys(test,"filename")),"id":len(keys(rows,"id")&keys(test,"id")),"question":len({norm(r["qa"]["question"]) for r in rows}&{norm(r["qa"]["question"]) for r in test})}
 assert not overlap[name]["filename"] and not overlap[name]["id"]
result={"test_overlap":overlap};checks=0
for split,rows in [("cal",cal),("test",test)]:
 raw=(w/(split+"-records.json")).read_bytes();records=json.loads(raw);index={}
 for k,pred in records.items():
  assert len(pred)==len(rows)
  codes=[];ct=collections.Counter()
  for r,p in zip(rows,pred):
   ct["n"]+=1
   if not p["candidate"]:codes.append("R");ct["refused"]+=1;continue
   vals=[]
   for loc,start,end,val in p["evidence"]:
    typ,i,j=loc;text=r["table"][i][j] if typ=="table" else (r["pre_text"]+r["post_text"])[i]
    assert 0<=start<end<=len(text)
    rawval=text[start:end];v=Fraction(rawval.rstrip("%").replace(",",""))/(100 if rawval.endswith("%") else 1)
    assert v==Fraction(val);vals.append(v);checks+=1
   a,b=vals;o=p["op"]
   if o=="add":v=a+b
   elif o=="subtract":v=a-b
   elif o=="multiply":v=a*b
   elif o=="divide":v=a/b
   else:assert o=="greater";v=a>b
   assert str(v)==p["value"] and p["same"]==(a==b)
   g=r["qa"]["exe_ans"]
   try:correct=g==("yes" if v else "no") if isinstance(v,bool) else abs(float(v)-float(g))<=1e-5*max(1.,abs(float(g)))
   except (ValueError,TypeError):correct=False
   assert correct==p["correct"]
   ct["correct"]+=correct;ct["wrong"]+=not correct;ct["exact"]+=p["exact"];ct["same"]+=p["same"]
   codes.append("C" if correct else "W")
  index[k]={"counts":dict(ct),"codes":"".join(codes)}
 result[split]={"sha256":hashlib.sha256(raw).hexdigest(),"results":index}
result["source_checks"]=checks
Path(sys.argv[3]).write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
print("audit PASS",checks,"sources",overlap)

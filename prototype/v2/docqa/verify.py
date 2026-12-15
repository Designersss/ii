"""Independent audit of source offsets, supporting-fact counts and data separation."""
import json,re,string,sys,hashlib
from pathlib import Path
w=Path(sys.argv[1])
def read(name):return [r["row"] for r in json.loads((w/name).read_bytes())["rows"]]
train=read("train-1000.json")+read("train-1100.json")
val=read("validation-1000.json")
assert not ({r["id"] for r in train}&{r["id"] for r in val})
norm=lambda s:" ".join(re.sub(r"\b(a|an|the)\b"," ",s.lower().translate(str.maketrans("","",string.punctuation))).split())
overlap=len({norm(r["question"]) for r in train}&{norm(r["question"]) for r in val})
pred=json.loads((w/"predictions-private.json").read_text());m=json.loads((w/"records.json").read_text());checks=0
for i,(r,p) in enumerate(zip(val,pred)):
 assert r["id"]==p["id"];docs=dict(zip(r["context"]["title"],r["context"]["sentences"]))
 g=set(zip(r["supporting_facts"]["title"],r["supporting_facts"]["sent_id"]))
 for k,d in p["results"].items():
  z=m[k][i];assert z["id"]==p["id"]
  chosen={tuple(s) for s in d["support"]};assert len(chosen)==len(d["support"])
  for t,j in chosen:assert 0<=j<len(docs[t])
  assert z["sp_tp"]==len(chosen&g) and z["sp_em"]==(chosen==g)
  if d["span"] is not None:
   _,a,b,v=d["span"];t,j=d["sentence"];assert (t,j) in chosen
   assert 0<=a<b<=len(docs[t][j]) and docs[t][j][a:b]==v
   assert z["em"]==(norm(v)==norm(r["answer"]))
   checks+=1
  else:assert not z["answered"]
print("independent source/score checks",checks,"train/validation ID overlap 0, normalized question overlap",overlap)
assert len(val)==len(pred)==100
# Publish only aggregate/per-row scores and digests, not original answer text.
out={k:[{a:b for a,b in r.items() if a!="id"} for r in v] for k,v in m.items()}
Path(sys.argv[2]).write_text(json.dumps(out,separators=(",",":"))+"\n")
print("prediction digest",hashlib.sha256((w/"predictions-private.json").read_bytes()).hexdigest())

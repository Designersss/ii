"""Raw external challenge checks, frozen before evaluating. No training/tuning."""
import collections,decimal,hashlib,json,sys,subprocess,time
from pathlib import Path
binary,snapshot,models,external,raw=sys.argv[1:]
ext=Path(external)
SOURCES={
 "SVAMP":("svamp.json","5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e"),
 "GSM8K-test":("gsm-test.jsonl","3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14"),
}
results={}
for name,(file,h) in SOURCES.items():
 b=(ext/file).read_bytes();assert hashlib.sha256(b).hexdigest()==h
 data=json.loads(b) if name=="SVAMP" else [json.loads(l) for l in b.splitlines()]
 assert len(data)==(1000 if name=="SVAMP" else 1319)
 questions=[(" ".join((r["Body"]+" "+r["Question"]).split()) if name=="SVAMP" else " ".join(r["question"].split())) for r in data]
 expected=[str(r["Answer"]) if name=="SVAMP" else r["answer"].rsplit("####",1)[-1].strip().replace(",","") for r in data]
 t=time.perf_counter_ns()
 p=subprocess.run([binary,"chat",snapshot,models],input="\n".join(questions)+"\nexit\n",text=True,capture_output=True,check=True)
 wall=time.perf_counter_ns()-t
 lines=p.stdout.splitlines();assert len(lines)==len(data)
 counts=collections.Counter();accepted=[];status_codes=[]
 for i,(l,gold) in enumerate(zip(lines,expected)):
  status,goal,value,score,margin,evidence=l.split("\t")
  if status=="unsupported":
   counts["refused"]+=1;status_codes.append("R");continue
  try:correct=status=="supported" and decimal.Decimal(value)==decimal.Decimal(gold)
  except decimal.InvalidOperation:correct=False
  counts["correct" if correct else "wrong"]+=1
  status_codes.append("C" if correct else "W")
  accepted.append({"row":i,"status":status,"goal":goal,"prediction":value,"correct":correct})
 print(name,"raw_all",len(data),dict(counts),"wall_ms",wall/1e6)
 results[name]={"n":len(data),"codes":"".join(status_codes),"accepted":accepted,"counts":dict(counts),"wall_ns":wall}
Path(raw).write_text(json.dumps(results,indent=2)+"\n")

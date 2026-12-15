"""Evaluate candidates on entire raw dev/test splits; no gold used by native decoder."""
import collections,hashlib,json,math,statistics,subprocess,sys,time
from fractions import Fraction
from pathlib import Path
w=Path(sys.argv[1]);mode=sys.argv[2];ext=Path(sys.argv[3])
if mode=="dev":rows=[json.loads(l) for l in (w/"dev.jsonl").read_text().splitlines()]
else:
 b=(ext/("gsm-test.jsonl" if mode=="gsm" else "svamp.json")).read_bytes()
 assert hashlib.sha256(b).hexdigest()==("3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14" if mode=="gsm" else "5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e")
 if mode=="gsm":rows=[{"id":i,"question":" ".join(r["question"].split()),"gold":r["answer"].rsplit("####",1)[1].strip().replace(",","")} for i,r in enumerate(map(json.loads,b.splitlines()))]
 else:rows=[{"id":i,"question":" ".join((r["Body"]+" "+r["Question"]).split()),"gold":str(r["Answer"])} for i,r in enumerate(json.loads(b))]
cmd="".join(r["question"]+"\n" for r in rows)+"exit\n"
start=time.perf_counter_ns()
p=subprocess.run([str(w/"decoder"),"predict",str(w/"weights.bin")],input=cmd,text=True,capture_output=True,check=True)
elapsed=time.perf_counter_ns()-start
lines=p.stdout.splitlines();assert len(lines)==len(rows)
records=[]
for r,line in zip(rows,lines):
 status,value,score,margin,program=line.split("\t");ok=False
 if status=="candidate":
  try:ok=Fraction(value)==Fraction(r["gold"])
  except (ValueError,ZeroDivisionError):pass
 records.append({"id":r["id"],"candidate":status=="candidate","value":value,"score":float(score),"margin":float(margin),"program":program,"correct":ok})
cand=[x for x in records if x["candidate"]]
print(mode,"total",len(rows),"candidate",len(cand),"exact",sum(x["correct"] for x in cand),"wall_ms",elapsed/1e6)
if mode=="dev":
 # Predeclared finite grid, prefer highest coverage with >=75% precision
 # and >=30 accepted. If impossible, report failure and choose no promotion.
 options=[]
 for s in (-4,-3.5,-3,-2.5,-2,-1.5,-1.25,-1,-.75,-.5):
  for m in (0,.025,.05,.1,.2,.3,.5):
   a=[x for x in cand if x["score"]>=s and x["margin"]>=m]
   if a:options.append((len(a),sum(x["correct"] for x in a),s,m))
 eligible=[x for x in options if x[0]>=30 and x[1]/x[0]>=.75]
 best=max(eligible,default=None)
 print("best qualifying",best)
 print("top precision >=15",sorted((x for x in options if x[0]>=15),key=lambda x:(x[1]/x[0],x[0]),reverse=True)[:8])
 # No candidate policy promoted if dev criterion fails.
 (w/"threshold.json").write_text(json.dumps({"threshold":None if best is None else list(best[2:]),"dev_accepted":0 if best is None else best[0],"dev_correct":0 if best is None else best[1]})+"\n")
else:
 policy=json.loads((w/"threshold.json").read_text())["threshold"]
 accepted=[x for x in cand if policy and x["score"]>=policy[0] and x["margin"]>=policy[1]]
 print("promoted",len(accepted),"correct",sum(x["correct"] for x in accepted),"wrong",sum(not x["correct"] for x in accepted))
(w/(mode+"-raw.jsonl")).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in records))

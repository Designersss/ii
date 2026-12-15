"""Development-only selection, then frozen external diagnostic. No external-model calls."""
import collections,hashlib,json,math,statistics,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
w=Path(sys.argv[1]);ext=Path(sys.argv[2]);mode=sys.argv[3]
sources={
 "gsm-decoder":("decoder","gsm-only-weights.bin"),
 "gsm-retrieval":("retrieval","gsm-only-retrieval.bin"),
 "mixed-decoder":("decoder","weights.bin"),
 "mixed-retrieval":("retrieval","retrieval.bin"),
}
def dataset(name):
 if name=="dev":return [json.loads(l) for l in (w/"dev.jsonl").read_text().splitlines()]
 file,h=("gsm-test.jsonl","3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14") if name=="gsm" else ("svamp.json","5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e")
 b=(ext/file).read_bytes();assert hashlib.sha256(b).hexdigest()==h
 if name=="gsm":return [dict(id=i,question=" ".join(r["question"].split()),gold=r["answer"].rsplit("####",1)[1].strip().replace(",","")) for i,r in enumerate(map(json.loads,b.splitlines()))]
 return [dict(id=i,question=" ".join((r["Body"]+" "+r["Question"]).split()),gold=str(r["Answer"])) for i,r in enumerate(json.loads(b))]
def infer(name,rows):
 binary,model=sources[name]
 cmd="".join(r["question"]+"\n" for r in rows)+"exit\n"
 t=time.perf_counter_ns()
 p=subprocess.run([str(w/binary),"predict",str(w/model)],input=cmd,text=True,capture_output=True,check=True)
 wall=time.perf_counter_ns()-t
 lines=p.stdout.splitlines();assert len(lines)==len(rows)
 records=[]
 for r,line in zip(rows,lines):
  status,value,score,margin,program=line.split("\t");ok=False
  if status=="candidate":
   try:ok=Fraction(value)==Fraction(r["gold"])
   except (ValueError,ZeroDivisionError):pass
  records.append(dict(id=r["id"],candidate=status=="candidate",value=value,score=float(score),margin=float(margin),program=program,correct=ok))
 return records,wall
def summary(name,records,wall):
 n=sum(x["candidate"] for x in records);c=sum(x["correct"] for x in records)
 print(name,"all",len(records),"candidate",n,"exact",c,"wrong",n-c,"refused",len(records)-n,"wall_ms",round(wall/1e6,3))
 return c,n
def eligible(records,kind):
 opts=[]
 scores=(-4,-3.5,-3,-2.5,-2,-1.5,-1.25,-1,-.75,-.5) if "decoder" in kind else (.1,.2,.3,.4,.5,.6,.7,.8,.9)
 for s in scores:
  for m in (0,.025,.05,.1,.2,.3,.5):
   a=[x for x in records if x["candidate"] and x["score"]>=s and x["margin"]>=m]
   if len(a)>=30 and sum(x["correct"] for x in a)/len(a)>=.75:
    opts.append((len(a),sum(x["correct"] for x in a),s,m))
 return max(opts,default=None)
def agreement(a,b):
 return [dict(x,candidate=x["candidate"] and y["candidate"] and x["value"]==y["value"],
  correct=x["correct"] and y["candidate"] and x["value"]==y["value"]) for x,y in zip(a,b)]
rows=dataset(mode)
if mode=="dev":
 results={};summaries={};gates={}
 for name in sources:
  d,t=infer(name,rows);results[name]=d;summaries[name]=summary(name,d,t);gates[name]=eligible(d,name)
  print("gate",name,gates[name])
  (w/(name+"-dev.jsonl")).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in d))
 for prefix in ("gsm","mixed"):
  a=agreement(results[prefix+"-decoder"],results[prefix+"-retrieval"])
  n=sum(x["candidate"] for x in a);c=sum(x["correct"] for x in a)
  print("agreement",prefix,"accepted",n,"correct",c)
 # Select the best unfiltered diagnostic method by exact count on dev.
 best=max(summaries,key=lambda k:(summaries[k][0],-summaries[k][1],k))
 # A single frozen selection, no promotion of an uncalibrated candidate.
 selected=max((k for k in gates if gates[k]),key=lambda k:gates[k],default=None)
 policy={"diagnostic":best,"promoted":selected,"gate":gates[selected] if selected else None}
 (w/"portfolio.json").write_text(json.dumps(policy,sort_keys=True)+"\n")
 print("policy",policy)
else:
 policy=json.loads((w/"portfolio.json").read_text());name=policy["diagnostic"]
 d,t=infer(name,rows);summary(mode+" "+name,d,t)
 promoted=[]
 if policy["promoted"]:
  p=d if policy["promoted"]==name else infer(policy["promoted"],rows)[0]
  _,_,s,m=policy["gate"]
  promoted=[x for x in p if x["candidate"] and x["score"]>=s and x["margin"]>=m]
 print("promoted",len(promoted),"correct",sum(x["correct"] for x in promoted),"wrong",sum(not x["correct"] for x in promoted))
 # Compact per-row diagnostic: exact values/programs, no corpus text.
 (w/(mode+"-portfolio.jsonl")).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in d))

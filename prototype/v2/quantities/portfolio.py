"""Combine independently learned quantity graph and lexical candidate retrieval.
Selection on reused development only; fresh MathQA dev sampled afterwards."""
import collections,hashlib,json,math,sys,subprocess,time,zipfile
from pathlib import Path
from fractions import Fraction
from graph import Graph,schema,prefix,evaluate,to_rpn
from assess import numeric_gold
WEIGHTS=(0.,.1,.25,.5,1.,2.)
def rows_for(d,mode,archive=None):
 if mode=="dev":
  return [dict(id=r["id"],question=r["question"],gold=Fraction(r["gold"]),overlap=False) for r in map(json.loads,(d/"dev.jsonl").read_text().splitlines())]
 b=Path(archive).read_bytes();assert hashlib.sha256(b).hexdigest()=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
 with zipfile.ZipFile(archive) as z:data=json.loads(z.read("dev.json"))
 ids=sorted(range(len(data)),key=lambda i:hashlib.sha256(f"II-quantity-2026121514:{i}".encode()).digest())[:512]
 fit={" ".join(l.split("\t",1)[0].casefold().split()) for l in (d/"combined-fit.tsv").read_text().splitlines()}
 rows=[dict(id=i,question=data[i]["Problem"],gold=numeric_gold(data[i]),overlap=" ".join(data[i]["Problem"].casefold().split()) in fit) for i in ids]
 print("MathQA dev size",len(data),"sample",len(rows),"numeric",sum(r["gold"] is not None for r in rows),"exact overlap",sum(r["overlap"] for r in rows),flush=True)
 return rows
def parse_native(l):
 if l=="-":return []
 out=[]
 for x in l.split("\t"):
  s,v,p=x.split("|");out.append((float(s),Fraction(v),p))
 return out
def main():
 w,d,c=map(Path,sys.argv[1:4]);mode=sys.argv[4]
 rows=rows_for(d,mode,sys.argv[5] if mode!="dev" else None)
 inp="".join(" ".join(r["question"].split())+"\n" for r in rows)+"exit\n"
 t=time.perf_counter()
 base=subprocess.run([str(d/"retrieval"),"predict",str(d/"retrieval.bin")],input=inp,text=True,capture_output=True,check=True).stdout.splitlines()
 ls=subprocess.run([str(c),"".join([str(d/"retrieval.bin")])],input=inp,text=True,capture_output=True,check=True).stdout.splitlines()
 assert len(ls)==len(base)==len(rows)
 print("native baseline+enumeration wall_s",round(time.perf_counter()-t,3),flush=True)
 model=Graph(w/"graph.npz")
 from graph import signature
 import numpy as np
 selection=json.loads((w/"selection.json").read_text());priorweight=selection["weight"]
 weights=WEIGHTS if mode=="dev" else (json.loads((w/"portfolio-selection.json").read_text())["weight"],)
 out=[];t=time.perf_counter()
 for row,raw,line in zip(rows,ls,base):
  gold=row["gold"];b,v,_,_,p=line.split("\t")
  baseline=Fraction(v) if b=="candidate" else None
  record=dict(id=row["id"],scoreable=gold is not None,overlap=row["overlap"],baseline={"candidate":baseline is not None,"correct":gold is not None and baseline==gold},ranks={})
  sc=schema(row["question"]);native=parse_native(raw)
  if sc and native:
   nums,rf,pf=sc;n=len(nums);r=model.rel.predict(rf);p=model.pair.predict(pf)
   candidates=[]
   for sim,value,program in native:
    code=prefix(program)
    if code is None or evaluate(code,nums)!=value:continue
    a,b=signature(code,n)
    gs=float(r[np.arange(n),a].mean()+p[np.arange(len(pf)),b].mean())
    candidates.append((math.log(sim),gs,value,program))
   # Graph only fallback is separately scored; no mixing unlike score scales.
   for weight in weights:
    if not candidates:continue
    # lexical vote among distinct retrieved programs with learned edge likelihood.
    groups={}
    for sim,gs,value,program in candidates:
     score=6*sim+weight*gs
     if value not in groups:groups[value]=[0.,score,program]
     g=groups[value];g[0]+=math.exp(score)
     if score>g[1]:g[1]=score;g[2]=program
    ranked=sorted(groups.items(),key=lambda x:(-x[1][0],x[0]))
    value,g=ranked[0];total=sum(x[1][0] for x in ranked)
    record["ranks"][str(weight)]={"value":str(value),"program":g[2],"correct":gold is not None and value==gold,"confidence":g[0]/total}
  # Preserve candidate coverage independent of reranking.
  record["lexical_oracle"]=gold is not None and any(v==gold for _,v,_ in native)
  out.append(record)
 print("rerank wall_s",round(time.perf_counter()-t,3),flush=True)
 (w/(mode+"-portfolio.jsonl")).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in out))
 eligible=[r for r in out if r["scoreable"] and not r["overlap"]]
 print("scored",len(eligible),"baseline",sum(r["baseline"]["correct"] for r in eligible),"lexical oracle",sum(r["lexical_oracle"] for r in eligible))
 results=[]
 for weight in weights:
  a=[r["ranks"][str(weight)] for r in eligible if str(weight) in r["ranks"]]
  c=sum(r["correct"] for r in a)
  print("weight",weight,"candidate",len(a),"exact",c,"wrong",len(a)-c)
  results.append((c,-weight,weight,a))
 if mode=="dev":
  _,_,weight,a=max(results,key=lambda x:x[:2])
  gate=[]
  for t in (.25,.4,.5,.6,.7,.8,.9,.95):
   accepted=[r for r in a if r["confidence"]>=t];correct=sum(r["correct"] for r in accepted)
   if len(accepted)>=30 and correct/len(accepted)>=.75:gate.append((len(accepted),correct,t))
  decision={"weight":weight,"gate":max(gate,default=None)}
  (w/"portfolio-selection.json").write_text(json.dumps(decision)+"\n")
  print("selected",decision)
if __name__=="__main__":main()

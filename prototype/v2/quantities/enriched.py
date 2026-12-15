"""Operation/constant inventory ablation; dev selection, disjoint fresh holdout."""
import hashlib,json,math,sys,subprocess,time,zipfile
from pathlib import Path
from fractions import Fraction
import numpy as np
from graph import Graph,schema,signature,prefix,evaluate,to_rpn
from inventory import Inventory,target
from portfolio import parse_native
from assess import numeric_gold
WEIGHTS=(0.,.25,.5,1.,2.)
def dataset(d,mode,archive=None):
 if mode=="dev":
  return [dict(id=r["id"],question=r["question"],gold=Fraction(r["gold"]),overlap=False) for r in map(json.loads,(d/"dev.jsonl").read_text().splitlines())]
 b=Path(archive).read_bytes();assert hashlib.sha256(b).hexdigest()=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
 with zipfile.ZipFile(archive) as z:data=json.loads(z.read("dev.json"))
 previous=set(sorted(range(len(data)),key=lambda i:hashlib.sha256(f"II-quantity-2026121514:{i}".encode()).digest())[:512])
 ids=sorted((i for i in range(len(data)) if i not in previous),key=lambda i:hashlib.sha256(f"II-inventory-2026121517:{i}".encode()).digest())[:512]
 fit={" ".join(l.split("\t",1)[0].casefold().split()) for l in (d/"combined-fit.tsv").read_text().splitlines()}
 rows=[dict(id=i,question=data[i]["Problem"],gold=numeric_gold(data[i]),overlap=" ".join(data[i]["Problem"].casefold().split()) in fit) for i in ids]
 print("fresh disjoint MathQA-dev sample",len(rows),"numeric",sum(r["gold"] is not None for r in rows),"exact overlap",sum(r["overlap"] for r in rows),flush=True)
 return rows
def main():
 w,d,c=map(Path,sys.argv[1:4]);mode=sys.argv[4]
 rows=dataset(d,mode,sys.argv[5] if mode!="dev" else None)
 inp="".join(" ".join(r["question"].split())+"\n" for r in rows)+"exit\n"
 t=time.perf_counter()
 base=subprocess.run([str(d/"retrieval"),"predict",str(d/"retrieval.bin")],input=inp,text=True,capture_output=True,check=True).stdout.splitlines()
 ls=subprocess.run([str(c),str(d/"retrieval.bin")],input=inp,text=True,capture_output=True,check=True).stdout.splitlines()
 assert len(ls)==len(base)==len(rows)
 print("native baseline+enumeration wall_s",round(time.perf_counter()-t,3),flush=True)
 graph=Graph(w/"graph.npz");inv=Inventory.load(w/"inventory.npz")
 bank={}
 for n in range(2,9):
  cs=[tuple(int(x) for x in c if x>=0) for c in graph.a["codes"+str(n)]]
  ts=[target(c) for c in cs]
  bank[n]=(cs,np.stack([a for a,b in ts]),np.array([b for a,b in ts]))
 gw=json.loads((w/"portfolio-selection.json").read_text())["weight"]
 pw=json.loads((w/"selection.json").read_text())["weight"]
 if mode=="dev":gws=lws=WEIGHTS
 else:
  s=json.loads((w/"enriched-selection.json").read_text());gws=tuple(sorted({0.,s["graph_weight"]}));lws=tuple(sorted({0.,s["lexical_weight"]}))
 out=[];t=time.perf_counter()
 for row,raw,line in zip(rows,ls,base):
  gold=row["gold"];b,v,_,_,p=line.split("\t");before=Fraction(v) if b=="candidate" else None
  z=dict(id=row["id"],scoreable=gold is not None,overlap=row["overlap"],baseline={"candidate":before is not None,"correct":gold is not None and before==gold},graph={},lexical={})
  sc=schema(row["question"]);native=parse_native(raw)
  if sc:
   nums,rf,pf=sc;n=len(nums);r=graph.rel.predict(rf);p=graph.pair.predict(pf);a=graph.a
   pred=inv.predict(row["question"]);assert pred is not None
   present,absent,length=pred
   def iv(ys,lens):
    ll=ys*present+(1-ys)*absent
    return ll[:,:21].mean(1)+ll[:,21:].mean(1)+length[lens]
   cs,ys,lens=bank[n];inventory=iv(ys,lens)
   rs=r[np.arange(n),a["r"+str(n)]].mean(1);ps=p[np.arange(len(pf)),a["p"+str(n)]].mean(1)
   scores=rs+ps+pw*a["prior"+str(n)]
   for weight in gws:
    s=scores+weight*inventory;ix=np.argsort(-s,kind="stable")[:128];cands=[]
    for i in ix:
     code=cs[i];v=evaluate(code,nums)
     if v is not None:cands.append((float(s[i]),code,v))
    if cands:
     score,code,value=cands[0];other=next((x for x in cands if x[2]!=value),None)
     z["graph"][str(weight)]=dict(program=to_rpn(code),value=str(value),correct=gold is not None and value==gold,score=score,margin=score-other[0] if other else 0.,oracle128=gold is not None and any(v==gold for _,_,v in cands))
   candidates=[]
   for sim,value,program in native:
    code=prefix(program)
    if code is None or evaluate(code,nums)!=value:continue
    a,b=signature(code,n);gs=float(r[np.arange(n),a].mean()+p[np.arange(len(pf)),b].mean())
    y,k=target(code);iscore=float(iv(y[None,:],np.array([k]))[0])
    candidates.append((6*math.log(sim)+gw*gs,iscore,value,program))
   for weight in lws:
    if not candidates:continue
    groups={}
    for gs,iscore,value,program in candidates:
     score=gs+weight*iscore
     if value not in groups:groups[value]=[0.,score,program]
     g=groups[value];g[0]+=math.exp(score)
     if score>g[1]:g[1]=score;g[2]=program
    ranked=sorted(groups.items(),key=lambda x:(-x[1][0],x[0]));value,g=ranked[0];total=sum(x[1][0] for x in ranked)
    z["lexical"][str(weight)]=dict(value=str(value),program=g[2],correct=gold is not None and value==gold,confidence=g[0]/total)
  out.append(z)
 print("enriched batch wall_s",round(time.perf_counter()-t,3),flush=True)
 (w/(mode+"-enriched.jsonl")).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in out))
 eligible=[r for r in out if r["scoreable"] and not r["overlap"]]
 print("scored",len(eligible),"baseline",sum(r["baseline"]["correct"] for r in eligible))
 results={}
 for kind,weights in (("graph",gws),("lexical",lws)):
  candidates=[]
  for weight in weights:
   a=[r[kind][str(weight)] for r in eligible if str(weight) in r[kind]]
   c=sum(r["correct"] for r in a)
   print(kind,"weight",weight,"candidate",len(a),"exact",c,"wrong",len(a)-c,"oracle128",sum(r.get("oracle128",False) for r in a))
   candidates.append((c,-weight,weight,a))
  results[kind]=max(candidates,key=lambda x:x[:2])
 if mode=="dev":
  c,_,lw,a=results["lexical"];_,_,gw,a2=results["graph"]
  gates=[]
  for t in (.25,.4,.5,.6,.7,.8,.9,.95):
   accepted=[r for r in a if r["confidence"]>=t];correct=sum(r["correct"] for r in accepted)
   if len(accepted)>=30 and correct/len(accepted)>=.75:gates.append((len(accepted),correct,t))
  decision={"lexical_weight":lw,"graph_weight":gw,"lexical_gate":max(gates,default=None)}
  (w/"enriched-selection.json").write_text(json.dumps(decision)+"\n")
  print("selected",decision)
if __name__=="__main__":main()

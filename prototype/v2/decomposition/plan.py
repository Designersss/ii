"""Learn operator/dependency skeletons from BREAK high-level QDMR.
No literal operands or gold annotations are provided at prediction time.
A skeleton is not a grounded executable question or an answer.
"""
import ast,collections,csv,hashlib,json,math,re,struct,sys,time
from pathlib import Path
H=32768
PINS={"train":"265867ab38377454178b134754cbc282dd21735a5e18d0839841433186eb5898","dev":"f0a8fe778e7a465e2b7c92d91d2f41d9ccd92b01dc90d70b71541d0d4472b637"}
OPS=set("select project aggregate filter comparison arithmetic boolean intersection discard comparative group union superlative sort".split())
def norm(q):return " ".join(re.findall(r"\w+",q.casefold()))
def read(root,split):
 p=Path(root)/(split+".csv");assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[split]
 for r in csv.DictReader(p.open()):
  o=ast.literal_eval(r["operators"]);s=r["decomposition"].split(";")
  refs=[tuple(sorted(set(map(int,re.findall(r"#(\d+)",x))))) for x in s]
  p=tuple(zip(o,refs))
  if len(o)!=len(s) or not p or any(t<1 or t>i for i,rs in enumerate(refs) for t in rs) or any(t not in OPS for t in o):p=None
  yield r["question_id"],r["question_text"],p
def fs(q):
 w=re.findall(r"[a-z]+|\d+|[^\w\s]",q.lower());w=["<num>" if t.isdigit() else t for t in w][:160]
 f=["bias","len:"+str(min(10,len(w)//5))]
 f+=["w:"+x for x in w]+["b:"+a+" "+b for a,b in zip(w,w[1:])]+["t:"+a+" "+b+" "+c for a,b,c in zip(w,w[1:],w[2:])]
 f+=["start:"+str(i)+":"+x for i,x in enumerate(w[:8])]+["end:"+str(i)+":"+x for i,x in enumerate(reversed(w[-5:]))]
 f+=["count:"+x+":"+str(min(w.count(x),3)) for x in ("and","or","of","how","which","what","who","than","in","the","<num>")]
 # Native trainer limits rows to 128 hashed features. Stable truncation.
 return sorted({int.from_bytes(hashlib.blake2s(x.encode(),digest_size=4).digest(),"little")%H for x in f})[:128]
def devpart(q):return int(hashlib.sha256(norm(q).encode()).hexdigest()[:8],16)%10==0
def prepare(root,out):
 rows=list(read(root,"train"));fit=[r for r in rows if not devpart(r[1])];cal=[r for r in rows if devpart(r[1])]
 c=collections.Counter(p for _,q,p in fit if p)
 plans=[p for p,n in sorted(c.items(),key=lambda x:(-x[1],x[0]))[:63] if n>=10]
 labels={p:i+1 for i,p in enumerate(plans)};meta={"plans":[None]+plans,"majority":1,"counts":[len(fit)-sum(c[p] for p in plans)]+[c[p] for p in plans]}
 with (out/"fit.bin").open("wb") as f:
  for _,q,p in fit:
   x=fs(q);f.write(struct.pack("<HH",labels.get(p,0),len(x)));f.write(struct.pack("<"+"H"*len(x),*x))
 (out/"meta.json").write_text(json.dumps(meta,separators=(",",":"))+"\n")
 print("fit",len(fit),"calibration",len(cal),"classes",len(plans)+1,"fit represented",sum(c[p] for p in plans),"fit valid",sum(p is not None for _,q,p in fit))
def asplan(x):return tuple((a,tuple(b)) for a,b in x) if x else None
def metrics(rows,results):
 n=len(rows);valid=sum(p is not None for _,q,p in rows)
 accepted=sum(z is not None for z in results);correct=sum(z is not None and z==p for (_,q,p),z in zip(rows,results))
 opcorrect=sum(z is not None and p is not None and tuple(x[0] for x in z)==tuple(x[0] for x in p) for (_,q,p),z in zip(rows,results))
 length=sum(z is not None and p is not None and len(z)==len(p) for (_,q,p),z in zip(rows,results))
 return dict(n=n,valid=valid,accepted=accepted,exact=correct,wrong=accepted-correct,refused=n-accepted,operator_sequence=opcorrect,length_exact=length)
def evaluate(root,out,split):
 import numpy as np
 rows=[r for r in read(root,"train") if devpart(r[1])] if split=="cal" else list(read(root,"dev"))
 meta=json.loads((out/"meta.json").read_text());plans=[asplan(p) for p in meta["plans"]]
 w=np.fromfile(out/"weights.bin",dtype="<f4").reshape(H,len(plans));assert np.isfinite(w).all()
 records=[];scores=[];centroid=[]
 # Majority plus train-only lexical class centroid based on count-normalized
 # hashed features. Frozen centroids independent of learned softmax.
 counts=np.zeros((H,len(plans)),np.float32)
 with (out/"fit.bin").open("rb") as f:
  while b:=f.read(4):
   y,n=struct.unpack("<HH",b);x=struct.unpack("<"+"H"*n,f.read(2*n))
   counts[list(x),y]+=1/math.sqrt(n)
 counts/=np.maximum(1e-8,np.sqrt((counts*counts).sum(0)))
 for _,q,p in rows:
  x=fs(q);z=w[x].sum(0)/math.sqrt(len(x));i=int(z.argmax())
  order=np.argsort(-z,kind="stable");margin=float(z[order[0]]-z[order[1]])
  scores.append((i,margin));centroid.append(plans[int(counts[x].sum(0).argmax())])
 thresholds=(0.,.5,1.,1.5,2.,3.,4.,5.) if split=="cal" else (0.,json.loads((out/"selection.json").read_text())["threshold"])
 thresholds=sorted(set(t for t in thresholds if t is not None))
 result={"majority":[plans[1]]*len(rows),"centroid":centroid}
 for t in thresholds:result[str(t)]=[plans[i] if i and m>=t else None for i,m in scores]
 for k,v in result.items():
  print(split,k,metrics(rows,v))
  if split!="cal":
   for domain in ("CWQ","DROP","HOTPOT"):
    ix=[i for i,r in enumerate(rows) if r[0].startswith(domain+"_")]
    print(domain,k,metrics([rows[i] for i in ix],[v[i] for i in ix]))
 if split=="cal":
  options=[(metrics(rows,result[str(t)])["accepted"],t) for t in thresholds if (m:=metrics(rows,result[str(t)]))["accepted"]>=100 and m["exact"]/m["accepted"]>=.75]
  t=max(options,default=(0,None))[1]
  (out/"selection.json").write_text(json.dumps({"threshold":t,"gate":"calibration precision >= .75 and accepted >=100","promotion":False},sort_keys=True)+"\n")
  print("selection",t)
 # Output only skeleton IDs and statuses, no text.
 idx={p:i for i,p in enumerate(plans)}
 for j,(r,q,p) in enumerate(rows):
  records.append(dict(row=j,domain=r.split("_")[0],represented=p in idx and p is not None,truth=idx.get(p,-1) if p else -1,results={k:dict(plan=idx.get(v[j],0),exact=v[j] is not None and v[j]==p) for k,v in result.items()}))
 (out/(split+"-records.json")).write_text(json.dumps(records,separators=(",",":"))+"\n")
 print("represented",sum(x["represented"] for x in records),"of",len(rows))
if __name__=="__main__":
 root,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
 if sys.argv[3]=="prepare":prepare(root,out)
 else:evaluate(root,out,sys.argv[3])

"""Learn question-copy content anchors for each QDMR node.
Token sets are not full operands, ordering, entity resolution, or executable queries.
Gold skeleton mode is a diagnostic only; predicted mode uses frozen #84.
"""
import ast,collections,csv,hashlib,json,math,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"decomposition"))
from plan import H,OPS,PINS,devpart,norm,fs,asplan
STOP=set("a an the and or of in on to by for from with is are was were be been being has have had do does did what which who where when how whose that this these those it its as at than then return".split())
def tokens(s):
 return re.findall(r"[^\W_]+(?:'[a-z]+)?",s.casefold(),re.UNICODE)
def content(s):return set(tokens(re.sub(r"#\d+"," ",s)))-STOP
def read(root,split):
 path=Path(root)/(split+".csv");assert hashlib.sha256(path.read_bytes()).hexdigest()==PINS[split]
 for r in csv.DictReader(path.open()):
  st=r["decomposition"].split(";");op=ast.literal_eval(r["operators"])
  refs=[tuple(sorted(set(map(int,re.findall(r"#(\d+)",s))))) for s in st]
  p=tuple(zip(op,refs))
  if len(st)!=len(op) or not p or len(p)>32 or any(o not in OPS for o in op) or any(t<1 or t>i for i,rs in enumerate(refs) for t in rs):p=None
  yield r["question_id"],r["question_text"],p,[content(s) for s in st] if p else []
def qtokens(q):
 w=tokens(q);return w if len(w)<=160 else []
def anchors(w,i,plan,j):
 op,refs=plan[j];t=w[i];size=len(plan)
 c="|".join((op,str(j),str(min(size,8)),str(len(refs))))
 bucket=str(min(9,i*10//max(1,len(w))))
 f=["bias","w:"+t,"op:"+op,"node:"+c,"position:"+bucket,"nodepos:"+c+"|"+bucket,
    "opword:"+op+"|"+t,"nodeword:"+c+"|"+t,"num:"+str(t.isdigit()),
    "opnum:"+op+"|"+str(t.isdigit()),"relative:"+str((i*size)//max(1,len(w))-j)]
 for k in (-2,-1,1,2):
  if 0<=i+k<len(w):
   f.extend([f"neighbor:{k}:{w[i+k]}",f"node_neighbor:{c}:{k}:{w[i+k]}"])
 if j>0:f+=["prevop:"+plan[j-1][0]+"|"+op]
 if j+1<size:f+=["nextop:"+op+"|"+plan[j+1][0]]
 if i>0:f+=["pair:"+w[i-1]+"|"+t,"op_pair:"+op+"|"+w[i-1]+"|"+t]
 if i+1<len(w):f+=["pair:"+t+"|"+w[i+1],"op_pair:"+op+"|"+t+"|"+w[i+1]]
 return sorted({int.from_bytes(hashlib.blake2s(s.encode(),digest_size=4).digest(),"little")%H for s in f})
def prepare(root,out):
 count=collections.Counter()
 with (out/"anchor-fit.bin").open("wb") as file:
  for id,q,p,steps in read(root,"train"):
   if devpart(q) or not p:continue
   w=qtokens(q)
   if not w:continue
   count["questions"]+=1
   for j,st in enumerate(steps):
    count["steps"]+=1
    for i,t in enumerate(w):
     if t in STOP:continue
     f=anchors(w,i,p,j);y=int(t in st)
     file.write(struct.pack("<HH",y,len(f)));file.write(struct.pack("<"+"H"*len(f),*f))
     count["examples"]+=1;count["positive"]+=y
 print("fit",dict(count),flush=True)
def score_sets(expected,actual):
 c=collections.Counter()
 for i in range(max(len(expected),len(actual))):
  g=expected[i] if i<len(expected) else set()
  p=actual[i] if i<len(actual) else set()
  c["tp"]+=len(g&p);c["pred"]+=len(p);c["gold"]+=len(g)
  c["step_exact"]+=i<len(expected) and i<len(actual) and g==p
  c["steps"]+=i<len(expected)
 c["plan_exact"]+=len(expected)==len(actual) and expected==actual
 return c
def evaluate(root,base,out,split):
 import numpy as np
 rows=[r for r in read(root,"train") if devpart(r[1])] if split=="cal" else list(read(root,"dev"))
 meta=json.loads((base/"meta.json").read_text());plans=[asplan(p) for p in meta["plans"]]
 frozen=json.loads((base/(split+"-records.json")).read_text());assert len(rows)==len(frozen)
 weights=np.fromfile(out/"anchor.weights",dtype="<f4").reshape(H,2)
 delta=weights[:,1]-weights[:,0];assert np.isfinite(delta).all()
 thresholds=(-1.,-.5,0.,.5,1.) if split=="cal" else (json.loads((out/"selection.json").read_text())["threshold"],)
 totals=collections.defaultdict(collections.Counter);records=[]
 for i,((qid,q,gold,steps),r) in enumerate(zip(rows,frozen)):
  assert r["row"]==i
  w=qtokens(q);available=set(w)-STOP;copy=[s&available for s in steps]
  if gold:
   totals["coverage"]["valid"]+=1;totals["coverage"]["steps"]+=len(steps)
   totals["coverage"]["gold"]+=sum(map(len,steps));totals["coverage"]["copyable"]+=sum(map(len,copy))
   totals["coverage"]["fully_copyable"]+=steps==copy
  z={}
  for mode,p in (("oracle",gold),("predicted",plans[r["results"]["0.0"]["plan"]]),("selective",plans[r["results"]["1.0"]["plan"]]) if split!="cal" else ("unused",None)):
   if mode=="unused":continue
   # Count refusals and invalid gold in full-question denominator.
   if not p or not w:
    for t in thresholds:
     key=mode+":"+str(t);totals[key]["n"]+=1;totals[key]["gold"]+=sum(map(len,steps));totals[key]["steps"]+=len(steps);z[key]=[0,0,sum(map(len,steps)),0,0]
    continue
   marg=[]
   for j in range(len(p)):
    values=collections.defaultdict(list)
    for k,t in enumerate(w):
     if t not in STOP:
      ids=anchors(w,k,p,j);values[t].append(float(delta[ids].sum()/math.sqrt(len(ids))))
    marg.append({t:max(v) for t,v in values.items()})
   variants={str(t):[{word for word,v in m.items() if v>=t} for m in marg] for t in thresholds}
   if mode=="oracle" and split!="cal":
    variants["all"]=[available]*len(p)
    variants["position"]=[{t for k,t in enumerate(w) if t not in STOP and min(len(p)-1,k*len(p)//len(w))==j} for j in range(len(p))]
   for key,a in variants.items():
    label=mode+":"+key;c=score_sets(steps,a)
    c["n"]=1;c["accepted"]=1;c["skeleton_exact"]=p==gold
    # Invalid gold may not be marked correct; joint requires exact skeleton.
    c["joint"]=bool(gold and p==gold and steps==a)
    totals[label]+=c;z[label]=[c["tp"],c["pred"],c["gold"],int(c["joint"]),1]
  records.append(z)
 def report(c):
  return dict(c,f1=2*c["tp"]/max(1,c["pred"]+c["gold"]))
 for k,c in totals.items():print(split,k,report(c),flush=True)
 if split=="cal":
  t=max(thresholds,key=lambda t:(report(totals["oracle:"+str(t)])["f1"],-abs(t)))
  (out/"selection.json").write_text(json.dumps({"threshold":t,"promotion":False},sort_keys=True)+"\n")
  print("selection",t)
 (out/(split+"-summary.json")).write_text(json.dumps({k:report(c) for k,c in totals.items()},sort_keys=True)+"\n")
 (out/(split+"-index.json")).write_text(json.dumps(records,separators=(",",":"))+"\n")
if __name__=="__main__":
 root,base,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
 if sys.argv[4]=="prepare":prepare(root,out)
 else:evaluate(root,base,out,sys.argv[4])

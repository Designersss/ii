"""Finite learned register programs, step-conditioned source binding, bounded search.
No gold at inference. Training on FinQA only; TAT-QA external diagnostic.
"""
import collections,hashlib,json,math,random,re,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"joint-finqa"))
import joint as j
import solve as s
CONST={str(x):Fraction(x) for x in [1,2,3,4,5,6,7,8,9,10,100,1000,10000,100000,1000000,1000000000]}
CONST["m1"]=Fraction(-1)
def parse(p):
 parts=re.findall(r"(\w+)\(([^()]*)\)",p)
 if ", ".join(o+"("+a+")" for o,a in parts)!=p or not 1<=len(parts)<=6:return None
 vals=[];plan=[]
 for k,(o,a) in enumerate(parts):
  if o not in s.OPS[1:] or (o=="greater" and k!=len(parts)-1):return None
  args=a.split(", ")
  if len(args)!=2:return None
  z=[]
  for t in args:
   if t.startswith("#") and t[1:].isdigit() and int(t[1:])<k:z.append("r"+t[1:])
   elif t.startswith("const_") and t[6:] in CONST:z.append("c"+t[6:])
   else:
    v=s.num(t)
    if v is None:return None
    if v not in vals:vals.append(v)
    z.append("v"+str(vals.index(v)))
  plan.append((o,*z))
 if len(vals)>6:return None
 return tuple(plan),vals
def slotroles(p,k):
 return [(step,o,pos) for step,(o,a,b) in enumerate(p) for pos,t in enumerate((a,b)) if t=="v"+str(k)]
def features(q,c,p,k):
 base=[]
 for step,o,role in slotroles(p,k):
  base.extend(s.features(q,c,s.OPS.index(o),role))
  base.extend(s.hashf(["step:"+str(step)+":"+o+":"+str(role)+":"+f for f in c[5].lower().split()[:16]]))
 base.extend(s.hashf(["slot:"+str(k)+":"+str(len(p))+":"+str(len(slotroles(p,k))),"slot_source:"+str(k)+":"+c[1][0],"slot_col:"+str(k)+":"+str(c[1][2])]))
 return sorted(set(base))[:128]
def prepare(root,out,part):
 rng=random.Random(2026121624+part);train=[r for r in s.read(root,"train") if not s.cal(r)]
 if part==0:
  counts=collections.Counter(t[0] for r in train if (t:=parse(r["qa"]["program"])))
  plans=[p for p,n in counts.most_common(47) if n>=8]
  (out/"plans.json").write_text(json.dumps([None]+plans,separators=(",",":"))+"\n")
  print("templates",len(plans),"represented",sum(counts[p] for p in plans),"parsed",sum(counts.values()),"fit",len(train),flush=True)
 plans=json.loads((out/"plans.json").read_text());ids={tuple(map(tuple,p)):i for i,p in enumerate(plans) if p}
 ct=collections.Counter()
 with (out/f"shape-{part}.bin").open("wb") as sf,(out/f"bind-{part}.bin").open("wb") as bf:
  for i,r in enumerate(train):
   if i%4!=part:continue
   t=parse(r["qa"]["program"]);pid=ids.get(t[0],0) if t else 0;q=r["qa"]["question"]
   s.write(sf,pid,s.qfeatures(q));ct["questions"]+=1
   if not pid:continue
   p,vals=t;cs=s.candidates(r);g=r["qa"]["gold_inds"]
   for k,v in enumerate(vals):
    pos=[c for c in cs if c[0]==v and c[1][0]+"_"+str(c[1][1]) in g]
    neg=[c for c in cs if c[0]!=v]
    if not pos:continue
    for y,c in [(1,c) for c in pos[:4]]+[(0,c) for c in rng.sample(neg,min(len(neg),max(12,6*len(pos))))]:
     s.write(bf,y,features(q,c,p,k));ct["binding_rows"]+=1;ct["positive"]+=y
 print(part,dict(ct),flush=True)
def compile_plan(p,vals):
 nodes=[];refs={}
 for k,v in enumerate(vals):refs["v"+str(k)]=len(nodes);nodes.append(f"literal {v.numerator} {v.denominator}")
 for o,a,b in p:
  for t in (a,b):
   if t.startswith("c") and t not in refs:
    v=CONST[t[1:]];refs[t]=len(nodes);nodes.append(f"literal {v.numerator} {v.denominator}")
  if a not in refs or b not in refs:return None
  refs["r"+str(sum(k.startswith("r") for k in refs))]=len(nodes);nodes.append(f"{o} {refs[a]} {refs[b]}")
 return f"{len(nodes)} 32 "+" ".join(nodes)
def replay(p,vals):
 r=[]
 def get(t):return vals[int(t[1:])] if t.startswith("v") else CONST[t[1:]] if t.startswith("c") else r[int(t[1:])]
 for o,a,b in p:
  x,y=get(a),get(b)
  if isinstance(x,bool) or isinstance(y,bool) or (o=="divide" and not y):return None
  v=s.expected(s.OPS.index(o),x,y)
  if not isinstance(v,bool) and (abs(v.numerator)>10**12 or v.denominator>10**12):return None
  r.append(v)
 return r[-1]
def load(out):
 p=[tuple(map(tuple,x)) if x else None for x in json.loads((out/"plans.json").read_text())]
 w=np.fromfile(out/"shape.weights",dtype="<f4").reshape(s.H,len(p));a=np.fromfile(out/"bind.weights",dtype="<f4").reshape(s.H,2)
 return p,w,a[:,1]-a[:,0]
def predict(row,model,pair,mode):
 plans,w,delta=model;q=row["qa"]["question"];f=s.qfeatures(q);z=w[f].sum(0)/math.sqrt(len(f));order=np.argsort(-z,kind="stable")
 if not order[0]:return []
 cs=s.candidates(row)
 if not cs:return []
 ds=list(map(j.descriptor,cs));qt=s.terms(q);qy=re.findall(r"\b(?:19|20)\d{2}\b",q)
 result=[]
 for pid in order[:(1 if mode=="greedy" else 3)]:
  if not pid:continue
  p=plans[pid];n=1+max((int(t[1:]) for _,a,b in p for t in (a,b) if t.startswith("v")),default=-1)
  if not n:continue
  beam=[(0.,[])]
  for k in range(n):
   scores=[]
   for i,c in enumerate(cs):
    f=features(q,c,p,k);scores.append((float(delta[f].sum()/math.sqrt(len(f))),i))
   scores.sort(key=lambda t:(-t[0],t[1]));seen=set();top=[]
   for v,i in scores:
    if cs[i][0] not in seen:seen.add(cs[i][0]);top.append((v,i))
    if len(top)>=5:break
   new=[]
   for sc,chosen in beam:
    for v,i in top[:(1 if mode=="greedy" else 5)]:
     if mode!="greedy" and any(cs[t][0]==cs[i][0] for t in chosen):continue
     bonus=0.
     if mode!="greedy":
      # Joint pair evidence for newly bound direct operands.
      for o,a,b in p:
       if a.startswith("v") and b.startswith("v"):
        u,h=int(a[1:]),int(b[1:])
        if max(u,h)==k and u!=h:
         both=chosen+[i];ff=j.feats(qt,qy,s.OPS.index(o),ds[both[u]],ds[both[h]])
         bonus+=float(pair[ff].sum()/math.sqrt(len(ff)))
     new.append((sc+v+bonus,chosen+[i]))
   beam=sorted(new,key=lambda t:-t[0])[:8]
  for sc,ix in beam:
   vals=[cs[i][0] for i in ix];cmd=compile_plan(p,vals)
   if cmd:result.append((float(z[pid])+sc/max(1,n),p,[cs[i] for i in ix],cmd))
 return sorted(result,key=lambda t:-t[0])[:8]
def external(path):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()=="8da095a819af6db3c14877c6df2d4d29960e41d1a63dd1fa853507bd2a616af5"
 for r in json.loads(b):
  for q in r["questions"]:
   yield {"id":q["uid"],"table":r["table"]["table"],"pre_text":[p["text"] for p in r["paragraphs"]],"post_text":[],"qa":{"question":q["question"]}},q
def evalset(root,old,out,split,binary,tat,offset="0",size="200"):
 model=load(out);a=np.fromfile(old/"pair.weights",dtype="<f4").reshape(s.H,2);pair=a[:,1]-a[:,0]
 if split=="cal":rows=[(r,r["qa"]) for r in s.read(root,"train") if s.cal(r)]
 else:rows=list(external(tat))
 offset,size=int(offset),int(size);rows=rows[offset:offset+size]
 modes=("previous","greedy","beam");records={}
 prior=s.load(root/"work");pw=pair
 def previous(r):
  p=j.predict(r,prior,pw,"joint",2.)
  if not p:return []
  op,margin,sel,_=p;cs=[c for c,m in sel];plan=((s.OPS[op],"v0","v1"),)
  return [(0.,plan,cs,compile_plan(plan,[c[0] for c in cs]))]
 for mode in modes:
  preds=[previous(r) if mode=="previous" else predict(r,model,pair,mode) for r,g in rows]
  commands=[p[3] for ps in preds for p in ps]
  proc=subprocess.run([binary],input="\n".join(commands)+"\nexit\n",text=True,capture_output=True,check=True)
  lines=iter(proc.stdout.splitlines());ct=collections.Counter();rec=[]
  for (r,g),ps in zip(rows,preds):
   ct["n"]+=1
   gold=g.get("exe_ans",g.get("answer"));numeric=isinstance(gold,(float,int)) and not isinstance(gold,bool)
   # External diagnostic numeric values only, no scale prediction; percent normalized for scoring.
   if split!="cal" and numeric and g.get("scale")=="percent":gold=gold/100
   ct["numeric_gold"]+=numeric
   if split=="cal":ct["multi_gold"]+=bool((t:=parse(g["program"])) and len(t[0])>1)
   chosen=None
   for score,p,cs,cmd in ps:
    line=next(lines);ct["executions"]+=1
    if not line.startswith("bound_result\t"):continue
    v=line.split("\t")[-1];v={"true":True,"false":False}.get(v,v);v=Fraction(v) if isinstance(v,str) else v
    vals=[c[0] for c in cs];assert replay(p,vals)==v
    for value,loc,start,end,raw,*_ in cs:
     source=r["table"][loc[1]][loc[2]] if loc[0]=="table" else (r["pre_text"]+r["post_text"])[loc[1]]
     assert source[start:end]==raw and s.num(raw)==value;ct["source_checks"]+=1
    if chosen is None:chosen=(p,cs,v)
   z={"candidate":bool(chosen),"numeric_gold":numeric}
   if chosen:
    p,cs,v=chosen;correct=s.match(v,gold) if split=="cal" or numeric else False
    ct["candidate"]+=1;ct["numeric_candidate"]+=numeric;ct["correct"]+=correct;ct["multi_candidate"]+=len(p)>1;ct["multi_correct"]+=correct and len(p)>1
    if split=="cal":
     t=parse(g["program"]);ct["shape_exact"]+=bool(t and p==t[0]);ct["program_exact"]+=bool(t and p==t[0] and [c[0] for c in cs]==t[1])
    z.update(correct=correct,plan=p,value=str(v),sources=[[c[1],c[2],c[3],str(c[0])] for c in cs])
   rec.append(z)
  assert next(lines,None) is None
  ct["wrong_or_unscored"]=ct["candidate"]-ct["correct"];ct["refused"]=ct["n"]-ct["candidate"]
  print(split,mode,dict(ct),flush=True);records[mode]={"counts":dict(ct),"rows":rec}
 (out/(split+"-"+str(offset)+"-records.json")).write_text(json.dumps(records,separators=(",",":"))+"\n")
if __name__=="__main__":
 root,old,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
 if sys.argv[4]=="prepare":prepare(root,out,int(sys.argv[5]))
 else:evalset(root,old,out,sys.argv[5],sys.argv[6],Path(sys.argv[7]),*sys.argv[8:])

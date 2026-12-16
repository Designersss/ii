"""Joint ordered operand selection; frozen FinQA single-operation classifier."""
import collections,hashlib,json,math,random,re,sys,time,subprocess
from pathlib import Path
from fractions import Fraction
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"finqa"))
import solve as s
TEST="831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc"
def read(root,split):
 if split!="test":return s.read(root,split)
 b=(root/"test.json").read_bytes();assert hashlib.sha256(b).hexdigest()==TEST
 return json.loads(b)
def year(t):return set(re.findall(r"\b(?:19|20)\d{2}\b",t))
def descriptor(c):
 v,loc,a,b,raw,ctx,parts,sim=c
 return (c,s.terms(parts[0]),s.terms(parts[1]),year(ctx),year(parts[1]),raw.endswith("%"))
def feats(qt,qy,op,a,b):
 c,ar,ac,ay,ah,ap=a;d,br,bc,by,bh,bp=b
 x,y=c[1],d[1];table=x[0]==y[0]=="table"
 fs=["bias","src:"+x[0]+":"+y[0],"same_value:"+str(c[0]==d[0]),"same_span:"+str(c[1:4]==d[1:4]),"same_row:"+str(x[:2]==y[:2]),"same_col:"+str(table and x[2]==y[2]),"same_row_label:"+str(ar==br),"same_header:"+str(ac==bc),"percent:"+str(ap)+":"+str(bp),"years_same:"+str(bool(ay&by)),"years_union:"+str(len(set(qy)&(ay|by))),"year_values:"+str(1900<=c[0]<=2099)+":"+str(1900<=d[0]<=2099),"row_coverage:"+str(min(8,len(qt&(ar|br)))),"row_overlap:"+str(min(8,len(qt&ar&br))),"header_coverage:"+str(min(5,len(qt&(ac|bc)))),"value_order:"+str((c[0]>d[0])-(c[0]<d[0])),"magnitude_gap:"+str(min(8,int(abs(math.log10(float(abs(c[0]))+1)-math.log10(float(abs(d[0]))+1)))))]
 for k,t in enumerate(qy[:4]):fs+=["period:"+str(k)+":"+str(t in ay)+":"+str(t in by),"header_period:"+str(k)+":"+str(t in ah)+":"+str(t in bh)]
 for w in ("increase","decrease","change","difference","total","ratio","percent","percentage","from","to","compared","greater","less"):
  if w in qt:fs+=["cue:"+w+":"+str(table and x[1]==y[1])+":"+str(table and x[2]==y[2]),"cueorder:"+w+":"+str((c[0]>d[0])-(c[0]<d[0]))]
 return s.hashf(fs+[s.OPS[op]+":"+f for f in fs])
def rankings(q,cs,op,delta):
 result=[]
 for role in (0,1):
  z=[]
  for i,c in enumerate(cs):
   f=s.features(q,c,op,role);z.append((float(delta[f].sum()/math.sqrt(len(f))),i))
  z.sort(key=lambda t:(-t[0],t[1]));result.append(z)
 return result
def prepare(root,old,out,part):
 rng=random.Random(2026121618+part);_,aw=s.load(old);delta=aw[:,1]-aw[:,0];stats=collections.Counter()
 with (out/f"pair-{part}.bin").open("wb") as f:
  for i,r in enumerate(read(root,"train")):
   if i%4!=part or s.cal(r):continue
   t=s.target(r)
   if not t:continue
   op,a,b=t;q=r["qa"]["question"];qt=s.terms(q);qy=re.findall(r"\b(?:19|20)\d{2}\b",q)
   cs=s.candidates(r);ds=list(map(descriptor,cs));g=r["qa"]["gold_inds"]
   pos=[[k for k,c in enumerate(cs) if c[0]==v and c[1][0]+"_"+str(c[1][1]) in g] for v in (a,b)]
   if not all(pos):continue
   rank=rankings(q,cs,op,delta)
   # Hard negatives among the highest independently scored occurrences.
   pools=[[i for _,i in z[:10]] for z in rank]
   pairs=[(i,j) for i in pos[0][:4] for j in pos[1][:4]]
   neg=[(i,j) for i in pools[0] for j in pools[1] if (cs[i][0],cs[j][0])!=(a,b)]
   for y,ij in [(1,p) for p in pairs]+[(0,p) for p in rng.sample(neg,min(len(neg),max(16,6*len(pairs))))]:
    i,j=ij;s.write(f,y,feats(qt,qy,op,ds[i],ds[j]));stats["rows"]+=1;stats["positive"]+=y
   stats["questions"]+=1
 print(part,dict(stats),flush=True)
def predict(r,weights,pw,mode,weight):
 q=r["qa"]["question"];ow,aw=weights;x=s.qfeatures(q);z=ow[x].sum(0)/math.sqrt(len(x));order=np.argsort(-z,kind="stable");op=int(order[0]);margin=float(z[op]-z[order[1]])
 if not op:return None
 cs=s.candidates(r)
 if not cs:return None
 rank=rankings(q,cs,op,aw[:,1]-aw[:,0]);ds=list(map(descriptor,cs));qt=s.terms(q);qy=re.findall(r"\b(?:19|20)\d{2}\b",q)
 best={}
 for a,i in rank[0][:10]:
  for b,j in rank[1][:10]:
   c,d=cs[i],cs[j]
   if mode=="distinct" and c[1:4]==d[1:4]:continue
   if op==4 and not d[0]:continue
   f=feats(qt,qy,op,ds[i],ds[j]);pair=float(pw[f].sum()/math.sqrt(len(f))) if mode=="joint" else 0.
   score=a+b+weight*pair
   key=c[0],d[0]
   if key not in best or score>best[key][0]:best[key]=(score,c,d)
 if not best:return None
 z=sorted(best.values(),key=lambda x:-x[0]);score,a,b=z[0];m=score-z[1][0] if len(z)>1 else 100.
 cmd=s.kernel(op,a[0],b[0]);return (op,margin,[(a,m),(b,m)],cmd) if cmd else None
def evaluate(root,old,out,split,binary,projection):
 rows=[r for r in read(root,"train") if s.cal(r)] if split=="cal" else read(root,split)
 w=s.load(old);p=np.fromfile(out/"pair.weights",dtype="<f4").reshape(s.H,2);pw=p[:,1]-p[:,0]
 configs=[("baseline",0.),("distinct",0.),("joint",.5),("joint",1.),("joint",2.)] if split=="cal" else [("baseline",0.),tuple(json.loads((out/"selection.json").read_text())["mode"])]
 configs=list(dict.fromkeys(configs));summary={};raw={}
 for mode,weight in configs:
  pred=[s.predict(r,w) if mode=="baseline" else predict(r,w,pw,mode,weight) for r in rows]
  cmds=[c for p in pred if p for c in p[3]]
  proc=subprocess.run([binary,projection],input="\n".join(cmds)+"\nexit\n",text=True,capture_output=True,check=True)
  lines=iter(proc.stdout.splitlines());rec=[];ct=collections.Counter()
  for r,p in zip(rows,pred):
   t=s.target(r);ct["supported"]+=bool(t);a={"candidate":False}
   if p:
    op,m,sel,cmd=p;fields=[next(lines).split("\t") for _ in cmd]
    if all(f[0]=="bound_result" for f in fields):
     nums=[int(f[2]) for f in fields];v=bool(nums[0]) if op==5 else Fraction(*nums)
     x,y=[c[0] for c,_ in sel];assert v==s.expected(op,x,y)
     ev=[]
     for c,_ in sel:
      val,loc,start,end,rawval,*_=c
      src=r["table"][loc[1]][loc[2]] if loc[0]=="table" else (r["pre_text"]+r["post_text"])[loc[1]]
      assert src[start:end]==rawval and s.num(rawval)==val
      ev.append([loc,start,end,str(val)]);ct["source"]+=1
     g=r["qa"]["exe_ans"];a=dict(candidate=True,correct=s.match(v,g),round5=(g==("yes" if v else "no")) if isinstance(v,bool) else round(float(v),5)==round(float(g),5) if isinstance(g,(int,float)) else False,exact=bool(t and (op,x,y)==t),same=x==y,op=s.OPS[op],value=str(v),evidence=ev,margin=m,pair_margin=sel[0][1])
     ct["native"]+=len(cmd)
   rec.append(a)
  assert next(lines,None) is None
  k=f"{mode}:{weight}";ct.update(n=len(rows),candidate=sum(a["candidate"] for a in rec),correct=sum(a.get("correct",False) for a in rec),exact=sum(a.get("exact",False) for a in rec),same=sum(a.get("same",False) for a in rec))
  ct["wrong"]=ct["candidate"]-ct["correct"];ct["refused"]=ct["n"]-ct["candidate"]
  summary[k]=dict(ct);raw[k]=rec;print(split,k,dict(ct),flush=True)
 if split=="cal":
  k=max(summary,key=lambda k:(summary[k]["correct"],-summary[k]["wrong"]));mode,weight=k.split(":")
  gate=[]
  for m in (0,.5,1,2,3,4):
   for p in (0,.25,.5,1,2,3):
    a=[z for z in raw[k] if z["candidate"] and z["margin"]>=m and z["pair_margin"]>=p];c=sum(z["correct"] for z in a)
    if len(a)>=20 and c/len(a)>=.75:gate.append((len(a),c,m,p))
  decision={"mode":[mode,float(weight)],"gate":max(gate,default=None)}
  (out/"selection.json").write_text(json.dumps(decision,sort_keys=True)+"\n");print(decision,flush=True)
 (out/(split+"-records.json")).write_text(json.dumps(raw,separators=(",",":"))+"\n")
 (out/(split+"-summary.json")).write_text(json.dumps(summary,sort_keys=True)+"\n")
if __name__=="__main__":
 root,old,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
 if sys.argv[4]=="prepare":prepare(root,old,out,int(sys.argv[5]))
 else:evaluate(root,old,out,*sys.argv[5:])

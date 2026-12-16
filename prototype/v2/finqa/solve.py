"""Finite learned raw-report -> bound integer-kernel plan pilot.
Single binary arithmetic/compare; numeric source anchors, no gold at inference.
"""
import collections,hashlib,json,math,re,struct,sys,random
from pathlib import Path
from fractions import Fraction
import numpy as np
H=32768
OPS=["other","add","subtract","multiply","divide","greater"]
PINS={"train":"49f237eb9779b569473b26b08048867d04635a7cc39ad6a7a5664c55bb428db6","dev":"a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51"}
STOP=set("a an the and or of in on to by for from with is are was were be been being has have had do does did what which who where when how whose that this these those it its as at than then".split())
NUM=re.compile(r"(?<![\w.,])[-+]?\d+(?:,\d{3})*(?:\.\d+)?%?(?![\w.,])")
def num(s):
 if not re.fullmatch(r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?%?",s):return None
 v=Fraction(s.rstrip("%").replace(",",""))/(100 if s.endswith("%") else 1)
 return v if abs(v.numerator)<=10**12 and v.denominator<=10**6 else None
def words(s):return re.findall(r"[a-z]+|\d+",s.lower())
def terms(s):return set(words(s))-STOP
def hashf(xs):return sorted({int.from_bytes(hashlib.blake2s(x.encode(),digest_size=4).digest(),"little")%H for x in xs})[:128]
def qfeatures(q):
 w=words(q);z=["<n>" if x.isdigit() else x for x in w]
 return hashf(["bias"]+["w:"+x for x in z]+["b:"+a+" "+b for a,b in zip(z,z[1:])]+["first:"+str(i)+":"+x for i,x in enumerate(z[:6])])
def read(root,split):
 p=Path(root)/(split+".json");assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[split]
 return json.loads(p.read_bytes())
def cal(r):return int(hashlib.sha256(r["filename"].encode()).hexdigest()[:8],16)%10==0
def target(r):
 m=re.fullmatch(r"(add|subtract|multiply|divide|greater)\(([^,()]+),\s*([^,()]+)\)",r["qa"]["program"])
 if not m:return None
 a,b=map(num,m.groups()[1:])
 if a is None or b is None:return None
 return OPS.index(m[1]),a,b
def candidates(r):
 q=r["qa"]["question"];qt=terms(q);out=[]
 def add(s,loc,context,parts):
  for m in NUM.finditer(s):
   v=num(m.group())
   if v is None:continue
   # Parenthesized accounting negatives are ambiguous; decline such spans.
   if s[:m.start()].rstrip().endswith("(") and s[m.end():].lstrip().startswith(")"):continue
   ctx=terms(context);score=len(qt&ctx)/max(1,len(qt))
   out.append((v,loc,m.start(),m.end(),m.group(),context,parts,score))
 table=r["table"];headers=table[0] if table else []
 for i,row in enumerate(table[1:],1):
  for j,s in enumerate(row[1:],1):
   if j>=len(headers):continue
   # Require single numeric cell to avoid confusing units or multiple values.
   if len(list(NUM.finditer(s)))!=1:continue
   add(s,("table",i,j),row[0]+" "+headers[j],(row[0],headers[j]))
 for i,s in enumerate(r["pre_text"]+r["post_text"]):
  add(s,("text",i,0),s,(s,""))
 return sorted(out,key=lambda a:(-a[-1],a[1],a[2]))[:100]
def features(q,c,op,role):
 v,loc,a,b,raw,ctx,parts,sim=c;qt=terms(q);ct=terms(ctx);tag=OPS[op]+":"+str(role)
 qyears=re.findall(r"\b(?:19|20)\d{2}\b",q);cyears=re.findall(r"\b(?:19|20)\d{2}\b",ctx)
 f=["bias","tag:"+tag,"source:"+loc[0],"tag_source:"+tag+":"+loc[0],
    "overlap:"+str(int(sim*10)),"tag_overlap:"+tag+":"+str(int(sim*10)),
    "year_value:"+str(v.denominator==1 and 1900<=v<=2099),"percent:"+str(raw.endswith("%")),
    "col:"+str(min(10,loc[2])),"tagcol:"+tag+":"+str(min(10,loc[2])),
    "size:"+str(min(12,int(math.log10(float(abs(v))+1)))),"matchnum:"+str(raw in q)]
 for k,year in enumerate(qyears[:5]):
  f+=["yearmatch:"+str(k)+":"+str(year in cyears),"tagyear:"+tag+":"+str(k)+":"+str(year in cyears)]
 for k,part in enumerate(parts):
  pt=terms(part);f+=["part:"+str(k)+":"+t for t in sorted(qt&pt)];f+=["partcount:"+str(k)+":"+str(min(8,len(qt&pt)))]
 f+=["match:"+t for t in sorted(qt&ct)]+["tagmatch:"+tag+":"+t for t in sorted(qt&ct)]
 return hashf(f)
def write(f,y,ids):
 f.write(struct.pack("<HH",y,len(ids)));f.write(struct.pack("<"+"H"*len(ids),*ids))
def prepare(root,out):
 rng=random.Random(2026121606);stats=collections.Counter()
 with (out/"op.bin").open("wb") as of,(out/"operand.bin").open("wb") as af:
  for r in read(root,"train"):
   if cal(r):continue
   q=r["qa"]["question"];t=target(r);write(of,t[0] if t else 0,qfeatures(q));stats["questions"]+=1
   if not t:continue
   op,a,b=t;cs=candidates(r);g=r["qa"]["gold_inds"]
   for role,val in enumerate((a,b)):
    pos=[];neg=[]
    for c in cs:
     source=c[1][0]+"_"+str(c[1][1])
     if c[0]==val:
      if source in g:pos.append(c)
      # Same value outside annotated evidence is not a negative.
     else:neg.append(c)
    if not pos:continue
    for c in pos+rng.sample(neg,min(len(neg),max(12,6*len(pos)))):
     y=int(c in pos);write(af,y,features(q,c,op,role));stats["operand_rows"]+=1;stats["positive"]+=y
   stats["supported_targets"]+=1
 print(dict(stats),flush=True)
def load(out):
 return np.fromfile(out/"op.weights",dtype="<f4").reshape(H,len(OPS)),np.fromfile(out/"operand.weights",dtype="<f4").reshape(H,2)
def kernel(op,a,b):
 # Fraction arithmetic reduced to checked existing integer-kernel plans.
 x,y=a.numerator,a.denominator;z,w=b.numerator,b.denominator
 base=f"literal {x} literal {y} literal {z} literal {w}"
 def line(n,s):return f"{n} 1 0 1 100 {base} {s}"
 if op in (1,2,5):
  k={1:"add",2:"sub",5:"gt"}[op]
  numer=line(7,f"mul 1 4 mul 3 2 {k} 5 6")
  return [numer] if op==5 else [numer,line(5,"mul 2 4")]
 if op==3:return [line(5,"mul 1 3"),line(5,"mul 2 4")]
 if op==4 and z:return [line(5,"mul 1 4"),line(5,"mul 2 3")]
 return []
def predict(r,weights):
 q=r["qa"]["question"];ow,aw=weights;x=qfeatures(q);s=ow[x].sum(0)/math.sqrt(len(x))
 order=np.argsort(-s,kind="stable");op=int(order[0]);margin=float(s[op]-s[order[1]])
 if not op:return None
 cs=candidates(r)
 if not cs:return None
 delta=aw[:,1]-aw[:,0];selected=[]
 for role in (0,1):
  def score(c):
   f=features(q,c,op,role);return float(delta[f].sum()/math.sqrt(len(f)))
  # Group equal numeric values to avoid treating duplicate mentions as distinct answers.
  best={}
  for c in cs:
   z=score(c)
   if c[0] not in best or z>best[c[0]][0]:best[c[0]]=(z,c)
  rank=sorted(best.values(),key=lambda x:-x[0]);s,c=rank[0]
  selected.append((c,s-rank[1][0] if len(rank)>1 else 100.))
 a,b=[c[0] for c,m in selected]
 cmd=kernel(op,a,b)
 if not cmd:return None
 return op,margin,selected,cmd
def expected(op,a,b):
 return a+b if op==1 else a-b if op==2 else a*b if op==3 else a/b if op==4 else a>b
def match(v,g):
 if isinstance(v,bool):return g==("yes" if v else "no")
 try:return abs(float(v)-float(g))<=1e-5*max(1.,abs(float(g)))
 except (ValueError,TypeError):return False
def evaluate(root,out,split,binary,projection):
 import subprocess
 rows=[r for r in read(root,"train") if cal(r)] if split=="cal" else read(root,"dev")
 weights=load(out);pred=[];commands=[]
 for r in rows:
  p=predict(r,weights);pred.append(p)
  if p:commands+=p[3]
 proc=subprocess.run([binary,projection],input="\n".join(commands)+"\nexit\n",text=True,capture_output=True,check=True)
 lines=iter(proc.stdout.splitlines());records=[];total=collections.Counter()
 for r,p in zip(rows,pred):
  t=target(r);g=r["qa"]["exe_ans"];z={"supported_gold":bool(t),"candidate":False}
  if p:
   op,m,sel,cmd=p;values=[]
   failed=False
   for line in cmd:
    s=next(lines).split("\t")
    if s[0] in ("unresolved","budget","invalid"):
     failed=True;continue
    assert s[0]=="bound_result" and s[1]==("boolean" if op==5 else "integer")
    values.append(int(s[2]))
   if failed:
    records.append(z);total["kernel_refused"]+=1;continue
   a,b=[c[0] for c,_ in sel];v=bool(values[0]) if op==5 else Fraction(*values)
   assert v==expected(op,a,b);total["native"]+=len(cmd)
   # Independently re-read source location and numeric substring.
   evidence=[]
   for c,margin in sel:
    val,loc,start,end,raw,*_=c
    s=r["table"][loc[1]][loc[2]] if loc[0]=="table" else (r["pre_text"]+r["post_text"])[loc[1]]
    assert s[start:end]==raw and num(raw)==val;total["source"]+=1
    evidence.append([loc,start,end,str(val)])
   z.update(candidate=True,correct=match(v,g),op=OPS[op],margin=m,operand_margin=min(x[1] for x in sel),program_exact=bool(t and (op,a,b)==t),value=str(v),evidence=evidence)
  records.append(z)
 assert next(lines,None) is None
 def report(om,am):
  a=[r for r in records if r["candidate"] and r["margin"]>=om and r["operand_margin"]>=am]
  c=sum(r["correct"] for r in a)
  return dict(n=len(records),supported_gold=sum(r["supported_gold"] for r in records),accepted=len(a),correct=c,wrong=len(a)-c,refused=len(records)-len(a),program_exact=sum(r["program_exact"] for r in a))
 if split=="cal":
  options=[]
  for om in (0.,.5,1.,2.,3.,4.):
   for am in (0.,.25,.5,1.,2.):
    s=report(om,am)
    if s["accepted"]>=20 and s["correct"]/s["accepted"]>=.75:options.append((s["accepted"],s["correct"],om,am))
  selection=max(options,default=None)
  (out/"selection.json").write_text(json.dumps({"thresholds":selection[2:] if selection else None},sort_keys=True)+"\n")
 else:selection=json.loads((out/"selection.json").read_text())["thresholds"]
 print(split,"unfiltered",report(0.,0.),"checks",dict(total),flush=True)
 t=json.loads((out/"selection.json").read_text())["thresholds"]
 print("gate",t,report(*t) if t else "no admitted mode",flush=True)
 (out/(split+"-records.json")).write_text(json.dumps(records,separators=(",",":"))+"\n")
if __name__=="__main__":
 root,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
 if sys.argv[3]=="prepare":prepare(root,out)
 else:evaluate(root,out,*sys.argv[3:])

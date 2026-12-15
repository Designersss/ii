"""Small supervised document QA diagnostic, no pretrained LLM.
Extractive candidates, two-document graph, explicit evidence references.
All gold use is confined to fit/score. No global memory writes.
"""
import collections,hashlib,itertools,json,math,re,string,sys,time
from pathlib import Path
import numpy as np
STOP=set("a an the and or of in on to by for from with is are was were be been being has have had do does did what which who where when how whose that this these those it its as at than then".split())
H=1024
def norm(x):
 return " ".join(re.sub(r"\b(a|an|the)\b"," ",x.lower().translate(str.maketrans("","",string.punctuation))).split())
def words(x):return re.findall(r"[a-z0-9]+",x.lower())
def terms(x):return set(words(x))-STOP
def frac(a,b):return len(a&b)/max(1,len(a))
def overlap(q,x,idf):return sum(idf.get(t,1.) for t in q&x)/max(1.,sum(idf.get(t,1.) for t in q))
def features(names,nums=()):
 z=np.zeros(H,np.float32)
 for n in names:z[32+int.from_bytes(hashlib.blake2s(n.encode(),digest_size=4).digest(),"little")%(H-32)]=1
 for i,v in enumerate(nums):z[i]=v
 return z
class Rank:
 def __init__(self):self.w=np.zeros(H,np.float32)
 def fit(self,groups,seed):
  rng=np.random.default_rng(seed);acc=np.full(H,.1,np.float32)
  for epoch in range(8):
   n=0;loss=0.
   for i in rng.permutation(len(groups)):
    x,y=groups[i]
    pos=np.flatnonzero(y);neg=np.flatnonzero(~y)
    if not len(pos) or not len(neg):continue
    for p in pos:
     ix=rng.choice(neg,min(12,len(neg)),replace=False)
     d=x[p]-x[ix];z=d@self.w
     loss+=float(np.logaddexp(0,-z).sum());n+=len(ix)
     g=-(d/(1+np.exp(np.clip(z,-30,30)))[:,None]).mean(0)
     acc+=g*g;self.w-=.1*g/np.sqrt(acc)
   print("rank fit",seed,epoch+1,"pairs",n,"loss",round(loss/max(1,n),5),flush=True)
 def score(self,x):return x@self.w
def read(root,split,offset):
 pins={("train",1000):"7f77f2192d211fe21ae2b282bd83de663f6278c37b550d1d2c69180f2212f37e",("train",1100):"b621f6853676e67209958875b412a2854c5e6ae68960ef9c74548526040c8913",("validation",1000):"422efb78ed3f8c205fae0223b2a94b71d85045a5f7fad4792914f109efec009d"}
 b=(Path(root)/f"{split}-{offset}.json").read_bytes();assert hashlib.sha256(b).hexdigest()==pins[split,offset]
 d=json.loads(b)["rows"];assert [x["row_idx"] for x in d]==list(range(offset,offset+100))
 return [x["row"] for x in d]
def gold(row):return set(zip(row["supporting_facts"]["title"],row["supporting_facts"]["sent_id"]))
def qkind(q):
 w=words(q)
 return next((t for t in w if t in ("who","where","when","what","which","how","whose")),w[0] if w else "?")
def build(row,nlp):
 q=row["question"];qt=terms(q);kind=qkind(q)
 titles=row["context"]["title"];docs=row["context"]["sentences"];assert len(titles)==len(docs)==len(set(titles))
 sets=[terms(t+" "+" ".join(s)) for t,s in zip(titles,docs)]
 ts=[terms(t) for t in titles];idf={t:math.log(1+(len(docs)+1)/(1+sum(t in s for s in sets))) for t in qt}
 dscore=[overlap(qt,s,idf)+overlap(qt,t,idf) for s,t in zip(sets,ts)]
 # Exact normalized title phrase in other document, not a semantic identity claim.
 texts=[" "+norm(" ".join(s))+" " for s in docs]
 linked={(i,j) for i in range(len(docs)) for j in range(len(docs)) if i!=j and norm(titles[j]) and " "+norm(titles[j])+" " in texts[i]}
 pairs=list(itertools.combinations(range(len(docs)),2));pf=[]
 for i,j in pairs:
  a,b=sorted((dscore[i],dscore[j]),reverse=True)
  pf.append(features(["q:"+kind],(1.,a,b,a+b,overlap(qt,sets[i]|sets[j],idf),float((i,j) in linked),float((j,i) in linked),float(bool(ts[i]&ts[j])),len((sets[i]&sets[j])-qt)/max(1,min(len(sets[i]),len(sets[j]))))))
 sentences=[];sf=[];cand=[];cf=[]
 parsed=iter(nlp.pipe((s for ss in docs for s in ss),batch_size=64))
 for i,ss in enumerate(docs):
  for j,s in enumerate(ss):
   st=terms(s);sim=overlap(qt,st,idf);title=overlap(qt,ts[i],idf)
   mentions=[k for k in range(len(titles)) if k!=i and norm(titles[k]) and " "+norm(titles[k])+" " in " "+norm(s)+" "]
   nums=(1.,sim,title,dscore[i],float(j==0),1/(1+j),len(mentions)/5.,float(bool(st&qt)),len(st)/100.)
   idx=len(sentences);sentences.append((i,j,s));sf.append(features(["q:"+kind]+["match:"+t for t in sorted(qt&st)],nums))
   # nlp receives no gold labels; candidate surface is always a literal substring.
   doc=next(parsed);spans={}
   for e in doc.ents:spans[e.start_char,e.end_char]=e.label_
   for c in doc.noun_chunks:
    if 1<=len(c)<=8:spans.setdefault((c.start_char,c.end_char),"NP")
   for m in re.finditer(r"\b(?:[12][0-9]{3}|[0-9]+(?:\.[0-9]+)?)\b",s):spans.setdefault(m.span(),"NUM")
   for (a,b),label in sorted(spans.items()):
    v=s[a:b];nv=norm(v);vt=terms(v)
    if not nv or len(words(v))>10:continue
    # Candidate labels are supplied by the replaceable syntax/NER model.
    cand.append((idx,a,b,v))
    names=["q:"+kind,"type:"+label,"qtype:"+kind+"|"+label]+["qword:"+t+"|"+label for t in sorted(qt)[:15]]
    cf.append(features(names,(*nums,frac(vt,qt),float(bool(vt&qt)),float(nv in norm(q)),len(words(v))/10.,a/max(1,len(s)),float(nv==norm(titles[i])),float(label in ("PERSON","GPE","DATE","ORG","WORK_OF_ART")),float(v[:1].isupper()))))
 return dict(id=row["id"],titles=titles,pairs=pairs,pf=np.stack(pf),sentences=sentences,sf=np.stack(sf),cand=cand,cf=np.stack(cf) if cf else np.zeros((0,H),np.float32),dscore=dscore)
def groups(row,x):
 g=gold(row);gt={t for t,j in g};answer=norm(row["answer"])
 return [(x["pf"],np.array([{x["titles"][i],x["titles"][j]}==gt for i,j in x["pairs"]])),
 (x["sf"],np.array([(x["titles"][i],j) in g for i,j,s in x["sentences"]])),
 (x["cf"],np.array([norm(v)==answer and (x["titles"][x["sentences"][k][0]],x["sentences"][k][1]) in g for k,a,b,v in x["cand"]],dtype=bool))]
def predict(x,models,mode):
 if mode=="lexical":
  pair=tuple(sorted(sorted(range(len(x["titles"])),key=lambda i:(-x["dscore"][i],i))[:2]))
  ss=x["sf"][:,1]+.5*x["sf"][:,2]+.3*x["sf"][:,3]
 else:
  p=models[0].score(x["pf"]);pair=x["pairs"][int(p.argmax())];ss=models[1].score(x["sf"])
 # Select one evidence sentence per selected document, then one additional.
 eligible=[k for k,(i,j,s) in enumerate(x["sentences"]) if i in pair]
 chosen=[max((k for k in eligible if x["sentences"][k][0]==i),key=lambda k:(ss[k],-k)) for i in pair]
 rest=sorted((k for k in eligible if k not in chosen),key=lambda k:(-ss[k],k));chosen+=rest[:1]
 ci=[i for i,(k,a,b,v) in enumerate(x["cand"]) if k in chosen and x["cf"][i,11]==0] # exclude answer literally in question
 if not ci:return pair,chosen,None
 z=models[2].score(x["cf"])
 i=max(ci,key=lambda i:(z[i],-i))
 return pair,chosen,i
def score(row,x,result):
 pair,chosen,c=result;g=gold(row);gt={t for t,j in g}
 pred={(x["titles"][x["sentences"][k][0]],x["sentences"][k][1]) for k in chosen}
 docs={x["titles"][i] for i in pair}
 answer="";valid=False
 if c is not None:
  k,a,b,v=x["cand"][c];assert k in chosen
  assert x["sentences"][k][2][a:b]==v
  answer=v;valid=True
 em=bool(answer) and norm(answer)==norm(row["answer"])
 # Official-style token overlap with special yes/no/noanswer treatment.
 a,b=norm(answer),norm(row["answer"])
 common=sum((collections.Counter(a.split())&collections.Counter(b.split())).values())
 f1=0. if not common or ((a in ("yes","no","noanswer") or b in ("yes","no","noanswer")) and a!=b) else 2*common/(len(a.split())+len(b.split()))
 return dict(id=row["id"],sp_row_f1=2*len(pred&g)/max(1,len(pred)+len(g)),docs=len(docs&gt),doc_gold=len(gt),both=docs==gt,sp_tp=len(pred&g),sp_pred=len(pred),sp_gold=len(g),sp_em=pred==g,em=em,f1=f1,answered=valid,joint=em and pred==g,answer_source_valid=valid,answer_gold_source=bool(valid and (x["titles"][x["sentences"][x["cand"][c][0]][0]],x["sentences"][x["cand"][c][0]][1]) in g),type=row["type"],answer_candidate_any=any(norm(v)==norm(row["answer"]) for k,a,b,v in x["cand"]),answer_candidate_selected=any(k in chosen and norm(v)==norm(row["answer"]) for k,a,b,v in x["cand"]))
def report(rows):
 s=collections.Counter()
 for r in rows:
  for k,v in r.items():
   if isinstance(v,(int,float)):s[k]+=v
 return dict(n=len(rows),**s,sp_f1=2*s["sp_tp"]/max(1,s["sp_pred"]+s["sp_gold"]),answer_f1=s["f1"]/len(rows),sp_macro_f1=s["sp_row_f1"]/len(rows))
def main():
 import spacy
 root=Path(sys.argv[1]);stage=sys.argv[2];nlp=spacy.load("en_core_web_sm",exclude=["lemmatizer"]) if stage!="fit" else None
 if stage=="prepare":
  offset=int(sys.argv[3]);rows=read(root,"train",offset)
  # Numeric non-pickle arrays; group offsets preserve per-question ranking.
  gs=[[],[],[]]
  for i,r in enumerate(rows):
   x=build(r,nlp)
   for a,b in zip(gs,groups(r,x)):a.append(b)
   if (i+1)%25==0:print("prepared",offset,i+1,flush=True)
  arr={}
  for k,g in enumerate(gs):
   arr[f"x{k}"]=np.concatenate([x for x,y in g]);arr[f"y{k}"]=np.concatenate([y for x,y in g]);arr[f"n{k}"]=np.array([len(y) for x,y in g])
  np.savez_compressed(root/f"features-{offset}.npz",**arr)
 elif stage=="fit":
  gs=[[],[],[]]
  for offset in (1000,1100):
   with np.load(root/f"features-{offset}.npz",allow_pickle=False) as a:
    for k,g in enumerate(gs):
     x,y,n=a[f"x{k}"],a[f"y{k}"],a[f"n{k}"];pos=0
     for size in n:g.append((x[pos:pos+size],y[pos:pos+size]));pos+=size
     assert pos==len(x)==len(y)
  models=[Rank() for _ in range(3)]
  for i,(m,g) in enumerate(zip(models,gs)):m.fit(g,2026121601+i)
  np.savez(root/"rank.npz",**{str(i):m.w for i,m in enumerate(models)})
 else:
  assert stage=="evaluate";models=[Rank() for _ in range(3)]
  with np.load(root/"rank.npz",allow_pickle=False) as m:
   for i,a in enumerate(models):a.w=m[str(i)]
  records={"lexical":[],"learned":[],"gold_support_oracle":[]};raw=[];t=time.perf_counter()
  for i,r in enumerate(read(root,"validation",1000)):
   x=build(r,nlp)
   detail={"id":r["id"],"results":{}}
   for k in ("lexical","learned"):
    result=predict(x,models,k);records[k].append(score(r,x,result))
    pair,chosen,c=result
    detail["results"][k]={"docs":[x["titles"][i] for i in pair],"support":[[x["titles"][x["sentences"][j][0]],x["sentences"][j][1]] for j in chosen],"span":list(x["cand"][c]) if c is not None else None,"sentence": [x["titles"][x["sentences"][x["cand"][c][0]][0]],x["sentences"][x["cand"][c][0]][1]] if c is not None else None}
   # Gold-assisted diagnostic, NEVER an inference mode.
   g=gold(r);chosen=[j for j,(d,i,_) in enumerate(x["sentences"]) if (x["titles"][d],i) in g];pair=tuple(sorted({x["sentences"][j][0] for j in chosen}))
   ci=[i for i,(j,a,b,v) in enumerate(x["cand"]) if j in chosen and x["cf"][i,11]==0]
   z=models[2].score(x["cf"]);c=max(ci,key=lambda i:(z[i],-i)) if ci else None
   records["gold_support_oracle"].append(score(r,x,(pair,chosen,c)))
   raw.append(detail)
   if (i+1)%25==0:print("evaluated",i+1,flush=True)
  (root/"records.json").write_text(json.dumps(records,separators=(",",":"))+"\n")
  (root/"predictions-private.json").write_text(json.dumps(raw,ensure_ascii=False,separators=(",",":"))+"\n")
  for k,v in records.items():
   print(k,report(v),flush=True)
   for typ in sorted(set(r["type"] for r in v)):
    print(k,typ,report([r for r in v if r["type"]==typ]),flush=True)
  print("eval_wall_s",round(time.perf_counter()-t,3))
if __name__=="__main__":main()

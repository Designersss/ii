"""Question-conditioned extractive ranking and bounded comparison hypotheses.
No gold at inference, no global writes. Same frozen docqa feature generator.
"""
import collections,hashlib,itertools,json,math,re,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"docqa"))
import docqa as d
PIN="2873db7f403246c41f45e5a9ca82dfb0e1a69927bf7513411943f855da9bdfc6"
def read(root,offset):
 if offset==1000:return d.read(root,"validation",1000)
 b=(Path(root)/"validation-1200.json").read_bytes()
 assert hashlib.sha256(b).hexdigest()==PIN
 a=json.loads(b)["rows"];assert [x["row_idx"] for x in a]==list(range(1200,1300))
 return [x["row"] for x in a]
def phrase(x):return " ".join(d.words(x))
def bind(q,titles):
 q=" "+phrase(q)+" ";hits=[]
 for i,title in enumerate(titles):
  t=phrase(re.sub(r"\s*\([^)]*\)\s*$","",title))
  if len(t)<3:continue
  start=q.find(" "+t+" ")
  if start>=0:hits.append((start,start+len(t)+2,i,t))
 # Remove strict substrings of longer named mentions; reject ambiguous aliases.
 hits=[x for x in hits if not any(y[0]<=x[0] and x[1]<=y[1] and x[:2]!=y[:2] for y in hits)]
 if len(hits)!=2:return None
 a,b=sorted(hits)
 if a[1]>b[0]+1:return None
 return tuple(sorted((a[2],b[2])))
def comparison(q,titles):
 p=bind(q,titles)
 if p is None:return None
 w=set(d.words(q))
 if not w.intersection({"both","same","or","before","after","older","younger","first","earlier","later","more","less","longer","shorter","larger","smaller","share","shared","common"}):return None
 return p
def enriched(row,x):
 q=row["question"];qt=d.terms(q);kind=d.qkind(q)
 # Distinguish question targets from known entity mentions, and inspect
 # local relation words outside the candidate itself.
 qs=d.words(q);qphrase=" "+phrase(q)+" "
 pair=comparison(q,x["titles"]);title_terms=set().union(*(d.terms(t) for t in x["titles"] if " "+phrase(t)+" " in qphrase))
 relation=qt-title_terms
 rows=[]
 for index,(k,a,b,v) in enumerate(x["cand"]):
  i,j,s=x["sentences"][k];left=d.words(s[:a])[-8:];right=d.words(s[b:])[:8]
  around=set(left+right);st=d.terms(s);vt=d.terms(v);title=d.terms(x["titles"][i])
  names=["kind:"+kind]+["l:"+str(n)+":"+t for n,t in enumerate(reversed(left[-3:]))]+["r:"+str(n)+":"+t for n,t in enumerate(right[:3])]
  names+=["ql:"+t for t in sorted(relation&set(left))]+["qr:"+t for t in sorted(relation&set(right))]
  names+=["kind:near:"+kind+"|"+t for t in sorted(around) if t not in d.STOP]
  # Retain original answer rank features as independent branch.
  f=d.features(names,(1.,d.frac(relation,around),d.frac(relation,st),d.frac(relation,vt),d.frac(qt,around),d.frac(title_terms,st),float(bool(title_terms&title)),float(pair is not None and i in pair),float(v[:1].isupper()),len(d.words(v))/10.,float(any(t in around for t in ("born","directed","written","founded","released","located","named","played","called"))),float(bool(vt&title)),float(bool(vt&qt)),float(bool(re.search(r"\d",v))),j/10.,a/max(1,len(s))))
  rows.append(f)
 return np.stack(rows) if rows else np.zeros((0,d.H),np.float32)
def date_goal(q):
 w=set(d.words(q))
 if not w&{"born","older","younger"}:return None
 earlier=bool(w&{"older","first","earlier"})
 later=bool(w&{"younger","later","last"})
 if earlier==later:return None
 # Restrict to choice questions, never yes/no or age differences.
 if d.words(q)[0] not in ("who","which"):return None
 return "min" if earlier else "max"
def birth(s):
 # Only explicit born followed by a date or biographical parenthesis at
 # start of article. Year comparisons only; equal year means abstain.
 m=re.search(r"\(\s*(?:born\s+)?(?:\d{1,2}\s+[A-Za-z]+\s+|[A-Za-z]+\s+\d{1,2},?\s+)?([12]\d{3})(?=\s*[;–—)\-])",s)
 if m and m.start()<150:return int(m[1])
 m=re.search(r"\bborn\s+(?:on\s+|in\s+)?(?:\d{1,2}\s+[A-Za-z]+\s+|[A-Za-z]+\s+\d{1,2},?\s+)?([12]\d{3})\b",s[:200],re.I)
 return int(m[1]) if m else None
def dates(row,x,pair):
 goal=date_goal(row["question"])
 if goal is None or pair is None:return None
 vals=[]
 for i in pair:
  ss=[(k,birth(s)) for k,(di,j,s) in enumerate(x["sentences"]) if di==i and j==0]
  if len(ss)!=1 or ss[0][1] is None:return None
  vals.append((ss[0][1],i,ss[0][0]))
 if vals[0][0]==vals[1][0]:return None
 z=sorted(vals);winner=z[0 if goal=="min" else -1][1]
 return dict(goal=goal,values=vals,answer=re.sub(r"\s*\([^)]*\)\s*$","",x["titles"][winner]),support=[v[2] for v in vals])
def load_old(root):
 a=[d.Rank() for _ in range(3)]
 with np.load(Path(root)/"rank.npz",allow_pickle=False) as m:
  for i,r in enumerate(a):r.w=m[str(i)]
 return a
def fit(root,out,offset,nlp):
 rows=d.read(root,"train",offset);gs=[]
 for i,row in enumerate(rows):
  x=d.build(row,nlp);f=enriched(row,x);g=d.groups(row,x)[2][1];gs.append((f,g))
  if (i+1)%25==0:print("prepared",offset,i+1,flush=True)
 np.savez_compressed(out/f"features-{offset}.npz",x=np.concatenate([f for f,g in gs]),y=np.concatenate([g for f,g in gs]),n=np.array([len(g) for f,g in gs]))
def train(out):
 gs=[]
 for offset in (1000,1100):
  with np.load(out/f"features-{offset}.npz",allow_pickle=False) as a:
   x,y,n=a["x"],a["y"],a["n"];pos=0
   for size in n:gs.append((x[pos:pos+size],y[pos:pos+size]));pos+=size
 m=d.Rank();m.fit(gs,2026121604);np.save(out/"answer.npy",m.w)
def predict(row,x,old,new,mode,weight):
 pair,chosen,c=d.predict(x,old,"learned")
 bound=comparison(row["question"],x["titles"]) if mode in ("route","compare") else None
 if bound is not None:
  pair=bound;ss=old[1].score(x["sf"])
  eligible=[k for k,(i,j,s) in enumerate(x["sentences"]) if i in pair]
  chosen=[max((k for k in eligible if x["sentences"][k][0]==i),key=lambda k:(ss[k],-k)) for i in pair]
  chosen+=sorted((k for k in eligible if k not in chosen),key=lambda k:(-ss[k],k))[:1]
 ci=[i for i,(k,a,b,v) in enumerate(x["cand"]) if k in chosen and x["cf"][i,11]==0]
 if mode!="old":
  score=old[2].score(x["cf"])+weight*new.score(enriched(row,x))
  c=max(ci,key=lambda i:(score[i],-i)) if ci else None
 result=d.score(row,x,(pair,chosen,c))
 operation=dates(row,x,bound) if mode=="compare" else None
 if operation:
  g=d.gold(row);sp={(x["titles"][x["sentences"][k][0]],x["sentences"][k][1]) for k in operation["support"]}
  em=d.norm(operation["answer"])==d.norm(row["answer"])
  common=sum((collections.Counter(d.norm(operation["answer"]).split())&collections.Counter(d.norm(row["answer"]).split())).values())
  f1=2*common/max(1,len(d.norm(operation["answer"]).split())+len(d.norm(row["answer"]).split()))
  result.update(em=em,f1=f1,answered=True,joint=em and sp==g,sp_tp=len(sp&g),sp_pred=len(sp),sp_gold=len(g),sp_em=sp==g,sp_row_f1=2*len(sp&g)/max(1,len(sp)+len(g)),answer_source_valid=False,answer_gold_source=False)
 result["bound"]=bound is not None;result["computed"]=operation is not None
 return result,operation
def assess(root,out,offset,nlp):
 old=load_old(root);new=d.Rank();new.w=np.load(out/"answer.npy",allow_pickle=False)
 rows=read(root,offset);modes=[("old",0.)]
 if offset==1000:modes += [(mode,w) for mode in ("answer","route","compare") for w in (0.,.25,.5,1.,2.)]
 else:
  s=json.loads((out/"selection.json").read_text());modes+=[(s["mode"],s["weight"])]
 modes=list(dict.fromkeys(modes));res={f"{m}:{w}":[] for m,w in modes};ops={k:[] for k in res}
 start=time.perf_counter()
 for i,row in enumerate(rows):
  x=d.build(row,nlp)
  # Cache enriched features for all variants.
  fs=enriched(row,x);orig=globals()["enriched"];globals()["enriched"]=lambda *args:fs
  try:
   for m,w in modes:
    k=f"{m}:{w}";z,o=predict(row,x,old,new,m,w);res[k].append(z)
    if o:ops[k].append(dict(row=i,**o))
  finally:globals()["enriched"]=orig
  if (i+1)%25==0:print("evaluated",offset,i+1,flush=True)
 for k,v in res.items():
  print(k,d.report(v),flush=True)
  if offset!=1000:
   for t in ("bridge","comparison"):
    subset=[r for r in v if r["type"]==t]
    if subset:print(t,k,d.report(subset),flush=True)
 if offset==1000:
  # Select best joint EM then answer EM, prefer simpler/lower weights on ties.
  key=max(res,key=lambda k:(sum(r["joint"] for r in res[k]),sum(r["em"] for r in res[k]),-modes.index((k.split(":")[0],float(k.split(":")[1])))))
  mode,w=key.split(":");decision={"mode":mode,"weight":float(w)}
  (out/"selection.json").write_text(json.dumps(decision,sort_keys=True)+"\n");print("frozen",decision,flush=True)
 (out/f"metrics-{offset}.json").write_text(json.dumps(res,separators=(",",":"))+"\n")
 (out/f"ops-{offset}.json").write_text(json.dumps(ops,separators=(",",":"))+"\n")
 print("wall_s",round(time.perf_counter()-start,3),flush=True)
if __name__=="__main__":
 import spacy
 root,out=map(Path,sys.argv[1:3]);stage=sys.argv[3];out.mkdir(parents=True,exist_ok=True)
 nlp=spacy.load("en_core_web_sm",exclude=["lemmatizer"]) if stage!="train" else None
 if stage=="prepare":fit(root,out,int(sys.argv[4]),nlp)
 elif stage=="train":train(out)
 else:assert stage=="evaluate";assess(root,out,int(sys.argv[4]),nlp)

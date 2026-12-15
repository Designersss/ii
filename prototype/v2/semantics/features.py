"""Sparse semantic features. No gold fields read by feature functions."""
import hashlib,collections,json,random,struct,sys,math
from pathlib import Path
H=32768
def hashf(s):return int.from_bytes(hashlib.blake2s(s.encode(),digest_size=4).digest(),"little")%H
def encode(fs):return sorted({hashf(f) for f in fs})
def structure(tokens):
 children=[[] for _ in tokens]
 for i,t in enumerate(tokens):
  h=t["head"]
  if 0<=h<len(tokens) and h!=i:children[h].append(i)
 return children
def pred_features(ts,ch,i):
 t=ts[i];l=t["l"];p=t["pos"];d=t["dep"]
 f=["bias","lemma:"+l,"pos:"+p,"dep:"+d,"lp:"+l+"|"+p,"pd:"+p+"|"+d,"word:"+t["w"].lower()]
 for k in (-2,-1,1,2):
  j=i+k
  if 0<=j<len(ts):
   f.extend([f"neighbor:{k}:{ts[j]['pos']}",f"neighborword:{k}:{ts[j]['l']}"])
 for j in ch[i]:
  c=ts[j];f+=["child:"+c["dep"],"childpos:"+c["dep"]+"|"+c["pos"]]
 h=t["head"]
 if 0<=h<len(ts):f+=["parent:"+ts[h]["pos"],"parentdep:"+ts[h]["dep"]]
 return f
def path(ts,i,p):
 def ancestors(i):
  r=[];seen=set()
  while 0<=i<len(ts) and i not in seen and len(r)<16:
   seen.add(i);r.append(i);i=ts[i]["head"]
  return r
 a=ancestors(i);b=ancestors(p)
 for k,x in enumerate(a):
  if x in b:
   j=b.index(x);return "/".join([ts[y]["dep"]+"^" for y in a[:k]]+[ts[y]["dep"]+"v" for y in reversed(b[:j])]) or "self"
 return "disconnected"
def role_features(ts,ch,p,i):
 a,b=ts[p],ts[i];d=path(ts,i,p);side="left" if i<p else "right"
 f=["bias","p:"+a["l"],"apos:"+b["pos"],"adep:"+b["dep"],"alemma:"+b["l"],"ppos:"+a["pos"],"side:"+side,"dist:"+str(min(8,abs(i-p))),"path:"+d,"pathside:"+d+"|"+side,"pathpred:"+d+"|"+a["l"],"pathpos:"+d+"|"+b["pos"],"preddep:"+a["l"]+"|"+b["dep"],"posdep:"+b["pos"]+"|"+b["dep"],"lemma_side:"+a["l"]+"|"+side]
 if i>0:f+=["prevpos:"+ts[i-1]["pos"],"prev:"+ts[i-1]["l"]]
 if i+1<len(ts):f+=["nextpos:"+ts[i+1]["pos"]]
 h=b["head"]
 if 0<=h<len(ts):f+=["aparent:"+ts[h]["l"],"aparentpos:"+ts[h]["pos"],"pathparent:"+d+"|"+ts[h]["l"]]
 for j in ch[i]:
  c=ts[j]
  if c["dep"] in ("case","prep","mark","aux","neg"):f+=["marker:"+c["l"],"markerpath:"+c["l"]+"|"+d]
 for j in ch[p]:
  if ts[j]["dep"] in ("nsubjpass","auxpass"):f+=["passive","passivepath:"+d]
 return f
def baseline_key(ts,p,i):return path(ts,i,p)+"|"+ts[i]["pos"]
def write_row(f,y,fs):
 x=encode(fs);f.write(struct.pack("<HH",y,len(x)));f.write(struct.pack("<"+"H"*len(x),*x))
def prepare(root):
 root=Path(root);rows=[json.loads(l) for l in (root/"train.jsonl").read_text().splitlines()]
 counts=collections.Counter(v for r in rows for p,i,v in r["roles"])
 labels=["_"]+sorted(v for v,n in counts.items() if n>=25);ids={v:i for i,v in enumerate(labels)}
 sense=collections.defaultdict(collections.Counter);pred_counts=collections.defaultdict(collections.Counter);base=collections.defaultdict(collections.Counter)
 rng=random.Random(2026121520);stats=collections.Counter()
 with (root/"pred.bin").open("wb") as pf,(root/"roles.bin").open("wb") as rf:
  for row in rows:
   # Only fully aligned training sentences: no unaligned positive becomes negative.
   if not row["aligned"]:continue
   ts=row["tokens"]
   if not ts or len(ts)>100:continue
   ch=structure(ts);pred=dict(row["frames"]);role={(p,i):v for p,i,v in row["roles"]}
   for i,t in enumerate(ts):
    y=int(i in pred);write_row(pf,y,pred_features(ts,ch,i));stats["pred_rows"]+=1;stats["pred_positive"]+=y
    key=t["l"]+"|"+t["pos"];pred_counts[key][str(y)]+=1
    if y:sense[key][pred[i]]+=1
   for p in pred:
    positives=[i for i in range(len(ts)) if (p,i) in role and role[p,i] in ids]
    negative=[i for i in range(len(ts)) if i!=p and (p,i) not in role]
    for i in positives+negative:
     y=ids[role[p,i]] if i in positives else 0
     base[baseline_key(ts,p,i)][str(y)]+=1
    # Keep all positive common roles; downsample none to at most 5x positives,
    # including a minimum of five for predicates with no arguments.
    for i in positives+rng.sample(negative,min(len(negative),max(5,5*len(positives)))):
     y=ids.get(role.get((p,i),"_"),0);write_row(rf,y,role_features(ts,ch,p,i));stats["role_rows"]+=1;stats["role_positive"]+=int(y!=0)
   stats["train_sent"]+=1
 meta=dict(labels=labels,senses={k:v.most_common(1)[0][0] for k,v in sense.items()},pred_baseline={k:int(v.most_common(1)[0][0]) for k,v in pred_counts.items()},role_baseline={k:int(v.most_common(1)[0][0]) for k,v in base.items()},stats=dict(stats))
 (root/"meta.json").write_text(json.dumps(meta,sort_keys=True,separators=(",",":"))+"\n")
 print(stats,"classes",len(labels),"sense keys",len(sense),flush=True)
if __name__=="__main__":prepare(sys.argv[1])

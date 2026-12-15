"""Bounded train-informed movement discourse. No test answers at inference.
The task adapter is intentionally domain-specific; learned SRL is frozen.
"""
import collections,hashlib,json,re,sys,tarfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"semantics"))
from semantic import Model,parse
TASKS={11:"basic-coreference",13:"compound-coreference"}
ARCHIVE="84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c"
def read(path,task,split):
 with tarfile.open(path) as a:
  name=f"tasks_1-20_v1-2/en/qa{task}_{TASKS[task]}_{split}.txt"
  b=a.extractfile(name).read()
 for l in b.decode().splitlines():
  idx,s=l.split(" ",1)
  if "\t" in s:
   q,answer,support=s.split("\t");yield int(idx),q.strip(),answer.strip(),tuple(map(int,support.split()))
  else:yield int(idx),s,None,()
def syntax(ts):
 roots=[i for i,t in enumerate(ts) if t["head"]==-1 and t["pos"]=="VERB"]
 if len(roots)!=1:return None
 p=roots[0];sub=[i for i,t in enumerate(ts) if t["head"]==p and t["dep"]=="nsubj"]
 if len(sub)!=1:return None
 s=sub[0];group=[s]
 for i in range(len(ts)):
  if ts[i]["dep"]=="conj" and ts[i]["head"] in group:group.append(i)
 # Follow to-attachment under root or root adverb (went back to).
 dest=[]
 for i,t in enumerate(ts):
  if t["l"]=="to" and t["dep"]=="prep" and (t["head"]==p or (t["head"]>=0 and ts[t["head"]]["head"]==p and ts[t["head"]]["pos"]=="ADV")):
   dest.extend(j for j,u in enumerate(ts) if u["head"]==i and u["dep"]=="pobj")
 if len(dest)!=1:return None
 return p,s,group,dest[0]
def query(text):
 m=re.fullmatch(r"Where is ([A-Za-z]+)\?",text)
 return m[1] if m else None
def prepare(archive,root,out):
 import spacy
 assert hashlib.sha256(Path(archive).read_bytes()).hexdigest()==ARCHIVE
 nlp=spacy.load("en_core_web_sm",exclude=["ner"]);model=Model(root)
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 # Derive vocabulary and compatible predicate-role labels from train only.
 train=[row for task in TASKS for row in read(archive,task,"train")]
 people={query(q) for _,q,a,_ in train if a is not None};places={a for _,q,a,_ in train if a is not None}
 assert None not in people
 cache={}
 def analyze(text):
  if text not in cache:
   ts=parse(nlp,text);f,r=model.scored(ts);cache[text]=(ts,dict((p,s) for p,s,m in f),{(p,i):l for p,i,l,m in r if m>=.5})
  return cache[text]
 moves=set();rolemap=collections.defaultdict(lambda:[set(),set()])
 for idx,text,a,s in train:
  if a is not None:continue
  ts,f,r=analyze(text);z=syntax(ts)
  if not z:continue
  p,head,group,d=z
  if ts[d]["l"] not in places:continue
  lemma=ts[p]["l"];moves.add(lemma)
  if p in f:
   for j,i in enumerate((head,d)):
    if (p,i) in r:rolemap[lemma][j].add(r[p,i])
 vocab=dict(people=sorted(people),places=sorted(places),moves=sorted(moves),roles={k:[sorted(a),sorted(b)] for k,(a,b) in sorted(rolemap.items())})
 (out/"vocab.json").write_text(json.dumps(vocab,sort_keys=True)+"\n")
 print("train vocabulary",vocab,flush=True)
 counts=collections.Counter()
 # All official test rows, no answers or support IDs used to derive events.
 for task in TASKS:
  with (out/f"qa{task}.jsonl").open("w") as file:
   for idx,text,a,s in read(archive,task,"test"):
    if a is not None:
     file.write(json.dumps(dict(id=idx,ask=query(text),gold=a,support=s))+"\n");continue
    ts,f,r=analyze(text);z=syntax(ts);event=None
    if z:
     p,head,group,d=z
     lemma=ts[p]["l"];place=ts[d]["l"]
     actors=[ts[i]["w"] for i in group]
     if lemma in moves and place in places and (all(a in people for a in actors) or (len(actors)==1 and actors[0].lower() in ("he","she","they"))):
      allowed=rolemap[lemma]
      learned=p in f and r.get((p,head)) in allowed[0] and r.get((p,d)) in allowed[1]
      event=dict(actors=actors,place=place,learned=learned)
    counts[str(task)+"_facts"]+=1;counts[str(task)+"_syntax"]+=bool(event);counts[str(task)+"_learned"]+=bool(event and event["learned"])
    file.write(json.dumps(dict(id=idx,event=event))+"\n")
 print("grounding",dict(counts),"unique cached sentences",len(cache),flush=True)
if __name__=="__main__":prepare(*sys.argv[1:])

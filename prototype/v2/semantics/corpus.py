"""Read pinned UP English-EWT head annotations and project onto raw parser tokens.
The parser receives text only; gold alignment is a laboratory operation.
"""
import collections,hashlib,json,sys
from pathlib import Path
DIGESTS={"train":"7be88e3ba470f65277582f05fa596805dd095a23477142a75db7f0f5190d5355","dev":"70588297850e6ce287d220dc1c24f4511268eb7c9000b9aa93ab9d2a56224c6a","test":"f511b4b39cf9525945fbb89660757b401d339d2deee805a36c3b4fc9ea2cd8b7"}
def read(root,split):
 b=(Path(root)/("en_ewt-up-"+split+".conllu")).read_bytes();assert hashlib.sha256(b).hexdigest()==DIGESTS[split]
 for block in b.decode().strip().split("\n\n"):
  rows=[l.split("\t") for l in block.splitlines() if not l.startswith("#") and l.split("\t")[0].isdigit()]
  if not rows:continue
  name=next((l[12:] for l in block.splitlines() if l.startswith("# sent_id = ")),"")
  text=next((l[9:] for l in block.splitlines() if l.startswith("# text = ")),"")
  preds=[i for i,r in enumerate(rows) if len(r)>10 and r[10]!="_"]
  valid=bool(name and text) and all(len(r)>=11 for r in rows)
  if preds:
   valid=valid and all(len(r)==11+len(preds) for r in rows)
   if valid:valid=all([i for i,r in enumerate(rows) if r[11+j]=="V"]==[p] for j,p in enumerate(preds))
  else:valid=valid and all(all(x in ("","_") for x in r[11:]) for r in rows)
  if not valid:
   yield dict(id=name,valid=False);continue
  roles=[(p,i,r[11+j]) for j,p in enumerate(preds) for i,r in enumerate(rows) if r[11+j] not in ("_","V","")]
  yield dict(id=name,valid=True,text=text,words=[r[1] for r in rows],frames=[(i,rows[i][10]) for i in preds],roles=roles)
def syntax(doc):
 return [dict(w=t.text,l=t.lemma_.lower(),pos=t.pos_,dep=t.dep_,head=t.head.i if t.head.i!=t.i else -1) for t in doc]
def align(a,b):
 # Match exact token boundaries in concatenated surface form; no semantic gold
 # enters parser. If concatenation differs, no safe alignment.
 if "".join(a)!="".join(b):return {}
 def spans(words):
  end=0;z={}
  for i,t in enumerate(words):
   k=(end,end+len(t));z[k]=i;end=k[1]
  return z
 x,y=spans(a),spans(b)
 return {i:y[k] for k,i in x.items() if k in y}
def prepare(root,out,split):
 import spacy
 nlp=spacy.load("en_core_web_sm",exclude=["ner"])
 src=list(read(root,split));valid=[r for r in src if r["valid"]]
 count=collections.Counter()
 with (Path(out)/(split+".jsonl")).open("w") as f:
  for row,doc in zip(valid,nlp.pipe((r["text"] for r in valid),batch_size=64)):
   # Exclude parser whitespace tokens, if any, while remapping dependency heads.
   tok=syntax(doc)
   keep=[i for i,t in enumerate(doc) if not t.is_space]
   remap={i:j for j,i in enumerate(keep)}
   tok=[dict(tok[i],head=remap.get(tok[i]["head"],-1)) for i in keep]
   m=align(row["words"],[t["w"] for t in tok])
   frames=[(m[i],v) for i,v in row["frames"] if i in m]
   roles=[(m[p],m[i],v) for p,i,v in row["roles"] if p in m and i in m]
   count["sent"]+=1;count["gold_frames"]+=len(row["frames"]);count["gold_roles"]+=len(row["roles"])
   count["mapped_frames"]+=len(frames);count["mapped_roles"]+=len(roles)
   count["fully_aligned"]+=len(m)==len(row["words"])==len(tok)
   f.write(json.dumps(dict(id=row["id"],tokens=tok,frames=frames,roles=roles,gold_frames=len(row["frames"]),gold_roles=len(row["roles"]),aligned=len(m)==len(row["words"])==len(tok)),ensure_ascii=False)+"\n")
 print(split,"source",len(src),"excluded_malformed",len(src)-len(valid),dict(count),flush=True)
if __name__=="__main__":prepare(*sys.argv[1:])

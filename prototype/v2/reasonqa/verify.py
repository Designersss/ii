"""Verify bounded comparison and evaluation accounting, not semantic truth."""
import json,sys,hashlib
from pathlib import Path
from reason import bind,date_goal,birth,dates,read
import docqa
assert bind("Who is older, Ada Lovelace or Grace Hopper?",["Ada Lovelace","Grace Hopper","Charles Babbage"])==(0,1)
assert bind("Who is older, Ada Lovelace or Grace Hopper?",["Ada Lovelace","Ada Lovelace (writer)","Grace Hopper"]) is None
assert date_goal("Who is older, A or B?")=="min"
assert date_goal("Who is younger, A or B?")=="max"
assert date_goal("Were A and B born in the same year?") is None
assert birth("Alice (born 12 May 1970) is a writer.")==1970
assert birth("Bob was born in 1980.")==1980
assert birth("The building opened in 1980.") is None
x={"titles":["Alice","Bob"],"sentences":[(0,0,"Alice (born 1970) is a writer."),(1,0,"Bob (born 1980) is a writer.")]}
assert dates({"question":"Who is older, Alice or Bob?"},x,(0,1))["answer"]=="Alice"
assert dates({"question":"Who is younger, Alice or Bob?"},x,(0,1))["answer"]=="Bob"
x["sentences"][1]=(1,0,"Bob (born 1970) is a writer.")
assert dates({"question":"Who is older, Alice or Bob?"},x,(0,1)) is None
x["sentences"][1]=(1,0,"Bob is a writer.")
assert dates({"question":"Who is older, Alice or Bob?"},x,(0,1)) is None
root,w=map(Path,sys.argv[1:3])
index={};n=0
train=docqa.read(root,"train",1000)+docqa.read(root,"train",1100)
dev=read(root,1000);test=read(root,1200)
for a,b in ((train,dev),(train,test),(dev,test)):
 assert not {x["id"] for x in a}&{x["id"] for x in b}
 assert not {docqa.norm(x["question"]) for x in a}&{docqa.norm(x["question"]) for x in b}
for offset in (1000,1200):
 raw=(w/f"metrics-{offset}.json").read_bytes()
 rows=json.loads(raw);ops=json.loads((w/f"ops-{offset}.json").read_bytes());source=read(root,offset)
 out={}
 for k,rs in rows.items():
  assert len(rs)==len(source)==100
  for r,s in zip(rs,source):
   assert r["id"]==s["id"] and 0<=r["sp_tp"]<=min(r["sp_pred"],r["sp_gold"])
   assert not r["joint"] or r["em"] and r["sp_em"]
   assert r["computed"] or r["answer_source_valid"]==r["answered"]
   n+=1
  for o in ops[k]:
   a,b=o["values"];assert a[0]!=b[0]
   win=(min if o["goal"]=="min" else max)([a,b],key=lambda t:t[0])
   # Check against source document and first sentence, independent of rank.
   s=source[o["row"]];t=s["context"]["title"];docs=s["context"]["sentences"]
   assert o["answer"]==__import__("re").sub(r"\s*\([^)]*\)\s*$","",t[win[1]])
   for year,di,si in (a,b):assert str(year) in docs[di][0]
  out[k]={"em":"".join("C" if r["em"] else "W" if r["answered"] else "R" for r in rs),"both":"".join("1" if r["both"] else "0" for r in rs),"joint":"".join("1" if r["joint"] else "0" for r in rs),"bound":"".join("1" if r["bound"] else "0" for r in rs),"computed":"".join("1" if r["computed"] else "0" for r in rs),"summary":docqa.report(rs)}
 index[str(offset)]={"sha256":hashlib.sha256(raw).hexdigest(),"results":out}
Path(sys.argv[3]).write_text(json.dumps(index,separators=(",",":"))+"\n")
print("12 controls PASS; metric accounting",n,"rows; train/dev/heldout IDs and exact normalized questions disjoint")
print("dev computed selected",[(o["row"],rows.get("compare:0.5",[])) for o in []])

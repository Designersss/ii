"""Export supervised train programs and all untouched development questions."""
import json,sys,hashlib
from pathlib import Path
src,dir=map(Path,sys.argv[1:])
assert hashlib.sha256(src.read_bytes()).hexdigest()=="17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465"
rows=[json.loads(l) for l in src.read_text().splitlines()]
fit=[];dev=[]
for l in (dir/"examples.jsonl").read_text().splitlines():
 r=json.loads(l)
 if r["split"]=="fit":
  fit.append(" ".join(r["question"].split())+"\t"+" ".join(r["program"]))
for i,r in enumerate(rows):
 key=" ".join(r["question"].casefold().split())
 if int(hashlib.sha256(key.encode()).hexdigest()[:8],16)%5==0:
  dev.append({"id":i,"question":" ".join(r["question"].split()),"gold":r["answer"].rsplit("####",1)[1].strip().replace(",","")})
(dir/"fit.tsv").write_text("\n".join(fit)+"\n")
(dir/"dev.jsonl").write_text("".join(json.dumps(x)+"\n" for x in dev))
print("fit",len(fit),"dev all",len(dev))

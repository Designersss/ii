"""Development comparison, then frozen fresh MathQA dev holdout.
Numeric free-answer evaluation, not the official multiple-choice metric."""
import collections,hashlib,json,math,re,subprocess,sys,time,zipfile
from pathlib import Path
from fractions import Fraction
from graph import Graph,tokenize
def numeric_gold(r):
 opts=dict((m.group(1),m.group(2).strip()) for m in re.finditer(r"(?:^|,\s*)([a-e])\s*\)\s*(.*?)(?=,\s*[a-e]\s*\)|$)",r["options"]))
 opt=opts.get(r["correct"].strip().lower(),"")
 if not re.fullmatch(r"[\s\$₹]*\d+(?:,\d{3})*(?:\.\d+)?\s*",opt):return None
 return Fraction(re.search(r"\d+(?:,\d{3})*(?:\.\d+)?",opt).group().replace(",",""))
def main():
 w,d=map(Path,sys.argv[1:3]);mode=sys.argv[3]
 g=Graph(w/"graph.npz")
 if mode=="dev":
  rows=[dict(id=r["id"],question=r["question"],gold=Fraction(r["gold"]),overlap=False) for r in map(json.loads,(d/"dev.jsonl").read_text().splitlines())]
  weights=(0.,.25,.5,1.)
 else:
  assert mode=="heldout";b=Path(sys.argv[4]).read_bytes()
  assert hashlib.sha256(b).hexdigest()=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
  with zipfile.ZipFile(sys.argv[4]) as z:allrows=json.loads(z.read("dev.json"))
  ids=sorted(range(len(allrows)),key=lambda i:hashlib.sha256(f"II-quantity-2026121514:{i}".encode()).digest())[:512]
  fit={" ".join(l.split("\t",1)[0].casefold().split()) for l in (d/"combined-fit.tsv").read_text().splitlines()}
  rows=[dict(id=i,question=allrows[i]["Problem"],gold=numeric_gold(allrows[i]),overlap=" ".join(allrows[i]["Problem"].casefold().split()) in fit) for i in ids]
  weights=(json.loads((w/"selection.json").read_text())["weight"],)
  print("MathQA dev size",len(allrows),"sample",len(rows),"scoreable",sum(r["gold"] is not None for r in rows),"overlap",sum(r["overlap"] for r in rows))
 t=time.perf_counter()
 lines=subprocess.run([str(d/"retrieval"),"predict",str(d/"retrieval.bin")],input="".join(" ".join(r["question"].split())+"\n" for r in rows)+"exit\n",text=True,capture_output=True,check=True).stdout.splitlines()
 assert len(lines)==len(rows)
 print("native baseline wall",round(time.perf_counter()-t,3))
 out=[];t=time.perf_counter()
 for r,line in zip(rows,lines):
  status,value,*_=line.split("\t");gold=r["gold"]
  z=dict(id=r["id"],scoreable=gold is not None,overlap=r["overlap"],baseline=dict(candidate=status=="candidate",correct=status=="candidate" and gold is not None and Fraction(value)==gold),ranks={})
  res=g.rank(r["question"],weights)
  if res:
   for weight,candidates in res.items():
    if not candidates:continue
    score,code,value=candidates[0];other=next((x for x in candidates if x[2]!=value),None)
    z["ranks"][weight]=dict(value=str(value),code=code,correct=gold is not None and value==gold,score=score,margin=score-other[0] if other else 0.,oracle32=gold is not None and any(v==gold for _,_,v in candidates[:32]),oracle128=gold is not None and any(v==gold for _,_,v in candidates))
  out.append(z)
 print("structured batch wall",round(time.perf_counter()-t,3))
 (w/(mode+"-raw.jsonl")).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in out))
 eligible=[r for r in out if r["scoreable"] and not r["overlap"]]
 print("scored rows",len(eligible),"baseline",sum(r["baseline"]["correct"] for r in eligible),"baseline candidates",sum(r["baseline"]["candidate"] for r in eligible))
 results=[]
 for weight in map(str,weights):
  a=[r["ranks"][weight] for r in eligible if weight in r["ranks"]]
  c=sum(x["correct"] for x in a)
  print("weight",weight,"candidates",len(a),"exact",c,"wrong",len(a)-c,"oracle32",sum(x["oracle32"] for x in a),"oracle128",sum(x["oracle128"] for x in a))
  results.append((c,-float(weight),weight,a))
 if mode=="dev":
  _,_,weight,a=max(results,key=lambda x:x[:2])
  opts=[]
  for s in (-5,-4,-3,-2,-1.5,-1,-.5,0,.5,1,2,3):
   for m in (0,.025,.05,.1,.2,.3,.5):
    x=[r for r in a if r["score"]>=s and r["margin"]>=m]
    if len(x)>=30 and sum(r["correct"] for r in x)/len(x)>=.75:opts.append((len(x),sum(r["correct"] for r in x),s,m))
  gate=max(opts,default=None)
  (w/"selection.json").write_text(json.dumps({"weight":float(weight),"gate":gate})+"\n");print("selection",weight,"gate",gate)
if __name__=="__main__":main()

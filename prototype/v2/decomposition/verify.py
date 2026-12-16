"""Independent structural scheduler parity; no operation execution or semantic claim."""
import collections,json,subprocess,sys,hashlib
from pathlib import Path
from plan import read,norm,devpart
root,w=map(Path,sys.argv[1:3]);binary=sys.argv[3]
plans=json.loads((w/"meta.json").read_text())["plans"]
train=list(read(root,"train"));dev=list(read(root,"dev"))
fit=[r for r in train if not devpart(r[1])];cal=[r for r in train if devpart(r[1])]
assert not {norm(q) for _,q,_ in fit}&{norm(q) for _,q,_ in cal}
overlap=len({norm(q) for _,q,_ in train}&{norm(q) for _,q,_ in dev})
id_overlap=len({i for i,_,_ in train}&{i for i,_,_ in dev})
print("train/dev exact normalized question overlap",overlap,"ID overlap",id_overlap)
lines=[];expected=[];total=collections.Counter();index={}
for split,source in (("cal",cal),("dev",dev)):
 b=(w/(split+"-records.json")).read_bytes();rows=json.loads(b);assert len(rows)==len(source)
 codes={}
 for i,(r,(_,q,gold)) in enumerate(zip(rows,source)):
  assert r["row"]==i
  for k,x in r["results"].items():
   pid=x["plan"];assert 0<=pid<len(plans)
   p=plans[pid];assert x["exact"]==(p is not None and tuple((a,tuple(b)) for a,b in p)==gold)
   codes.setdefault(k,[]).append("C" if x["exact"] else "W" if p else "R")
   if p is None:continue
   levels=[]
   for op,refs in p:levels.append(1+max((levels[r-1] for r in refs),default=-1))
   needed={len(p)}
   while True:
    old=len(needed);needed.update(r for j in list(needed) for r in p[j-1][1])
    if len(needed)==old:break
   lines.append(" ".join([str(len(p)),*(str(v) for op,refs in p for v in (op,len(refs),*refs))]))
   expected.append("unbound_plan"+"".join("\t"+str(x) for x in levels)+"\tR"+",".join(["",*map(str,sorted(needed))]))
   total["plans"]+=1;total["steps"]+=len(p);total["unused"]+=len(needed)!=len(p)
 index[split]={"sha256":hashlib.sha256(b).hexdigest(),"codes":{k:"".join(v) for k,v in codes.items()}}
p=subprocess.run([binary],input="\n".join(lines)+"\nexit\n",text=True,capture_output=True,check=True)
assert p.stdout.splitlines()==expected
for bad in ("1 bogus 0","1 select 1 1","2 select 0 filter 1 2","1 select 0 extra","0"):
 q=subprocess.run([binary],input=bad+"\n",text=True,capture_output=True)
 assert q.returncode!=0 and not q.stdout
print("native schedule parity",dict(total),"protocol controls 5 PASS","digest",hashlib.sha256(p.stdout.encode()).hexdigest())
Path(sys.argv[4]).write_text(json.dumps({"index":index,"counts":dict(total),"schedule_sha256":hashlib.sha256(p.stdout.encode()).hexdigest(),"overlap":overlap,"id_overlap":id_overlap},separators=(",",":"))+"\n")

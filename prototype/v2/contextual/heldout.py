"""One frozen 512-row MathQA test diagnostic; exact numeric options only, no options in prompts.
Selected by hash of index before scoring, never train on this data. No external model calls.
"""
import argparse,collections,hashlib,json,math,re,subprocess,time,zipfile
from pathlib import Path
from fractions import Fraction
import torch
from data import *
from evaluate import load,decode_batch
from rerank import score_batch
def gold(r):
 opts=dict((m.group(1),m.group(2).strip()) for m in re.finditer(r"(?:^|,\s*)([a-e])\s*\)\s*(.*?)(?=,\s*[a-e]\s*\)|$)",r["options"]))
 opt=opts.get(r["correct"].strip().lower(),"")
 if not re.fullmatch(r"[\s\$₹]*\d+(?:,\d{3})*(?:\.\d+)?\s*",opt):return None
 m=NUM.search(opt)
 return Fraction(m.group().replace(",","")) if m else None
def normalize(q):return " ".join(q.casefold().split())
def main():
 a=argparse.ArgumentParser()
 for k in ("checkpoint","archive","fit","candidates","retrieval","index","output"):a.add_argument(k)
 q=a.parse_args();torch.set_num_threads(2);torch.set_num_interop_threads(1)
 b=Path(q.archive).read_bytes();assert hashlib.sha256(b).hexdigest()=="7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a"
 with zipfile.ZipFile(q.archive) as z:d=json.loads(z.read("test.json"))
 ids=sorted(range(len(d)),key=lambda i:hashlib.sha256(f"II-context-2026121511:{i}".encode()).digest())[:512]
 fit={normalize(l.split("\t",1)[0]) for l in Path(q.fit).read_text().splitlines()}
 rows=[dict(id=i,question=" ".join(d[i]["Problem"].split()),gold=gold(d[i]),overlap=normalize(d[i]["Problem"]) in fit) for i in ids]
 print("MathQA test size",len(d),"frozen hash sample",len(rows),"numeric scoreable",sum(r["gold"] is not None for r in rows),"exact fit overlap",sum(r["overlap"] for r in rows),flush=True)
 cmd="".join(r["question"]+"\n" for r in rows)+"exit\n"
 t=time.perf_counter()
 old=subprocess.run([q.retrieval,"predict",q.index],input=cmd,text=True,capture_output=True,check=True).stdout.splitlines()
 print("native baseline batch wall",round(time.perf_counter()-t,3),flush=True)
 cand=subprocess.run([q.candidates,q.index],input=cmd,text=True,capture_output=True,check=True).stdout.splitlines()
 assert len(old)==len(cand)==len(rows)
 lists=[]
 for l in cand:
  items=[]
  if l!="-":
   for x in l.split("\t"):
    s,v,p=x.split("|");items.append((float(s),Fraction(v),p))
  lists.append(items)
 m,vocab,epoch=load(q.checkpoint);records=[];t=time.perf_counter()
 with torch.inference_mode():
  for i in range(0,len(rows),16):
   r=rows[i:i+16];c=lists[i:i+16];texts=[x["question"] for x in r]
   decoded=decode_batch(m,[tokenize(s) for s in texts],vocab)
   scored=score_batch(m,vocab,texts,c)
   for row,o,raw,generated,sc in zip(r,old[i:i+16],c,decoded,scored):
    status,v,_,_,p=o.split("\t");before=Fraction(v) if status=="candidate" else None
    ranked=sorted(sc,key=lambda x:(-(math.log(x["sim"])+.25*x["neural"]),x["program"]))
    proposed={"lexical":before,"context":Fraction(generated["value"]) if generated else None,"hybrid":Fraction(ranked[0]["value"]) if ranked else None}
    z={"id":row["id"],"scoreable":row["gold"] is not None,"overlap":row["overlap"],"oracle":row["gold"] is not None and any(v==row["gold"] for _,v,_ in raw)}
    for k,v in proposed.items():z[k]={"candidate":v is not None,"correct":v is not None and row["gold"] is not None and v==row["gold"],"value":str(v) if v is not None else "-"}
    records.append(z)
 print("context + hybrid batch wall",round(time.perf_counter()-t,3),flush=True)
 Path(q.output).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in records))
 for label,subset in [("all",records),("numeric_nonoverlap",[r for r in records if r["scoreable"] and not r["overlap"]])]:
  print(label,len(subset),"oracle",sum(r["oracle"] for r in subset))
  for k in ("lexical","context","hybrid"):print(k,"candidate",sum(r[k]["candidate"] for r in subset),"exact",sum(r[k]["correct"] for r in subset))
if __name__=="__main__":main()

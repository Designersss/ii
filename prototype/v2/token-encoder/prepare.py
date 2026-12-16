"""Fresh input-identity heldouts, no model tuning."""
import hashlib,json,re,sys
from pathlib import Path
import duckdb
SEED="II-token-encoder-20261216-v1"
PINS={"snli-test.parquet":"4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c","bool-dev.parquet":"52355d11524b4b874a9b9dcc278feb10f672d52c4f4eff9872e695ede59820f8","bool-train.parquet":"4f028e992c0bd4df30b9f056f4946b64f5c23028034ff0ed5ea467d8538cc623"}
def norm(x):return " ".join(re.findall(r"\w+",x.lower()))
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def main():
 old,new=map(lambda p:Path(p).resolve(),sys.argv[1:]);con=duckdb.connect();con.execute("SET threads=1")
 for k,v in PINS.items():
  p=(new if k.startswith("snli") else old)/k;assert hashlib.sha256(p.read_bytes()).hexdigest()==v
 def rows(p,cols):
  return [(i,*r) for i,r in enumerate(con.execute("select "+cols+" from read_parquet(?)",[str(p)]).fetchall())]
 def load(n):return json.loads((old/(n+".json")).read_text())
 sn=rows(new/"snli-test.parquet","premise,hypothesis,label")
 forbidden={norm(p) for _,p,q,y in load("snli-fit")+load("snli-val")}
 sp=[r for r in sn if r[3] in (0,1,2) and norm(r[1]) not in forbidden]
 b=rows(old/"bool-dev.parquet","passage,question,answer")
 prior=load("bool-fit")+load("bool-cal")+load("bool-hold")+b[:100]
 bp={norm(p) for _,p,q,y in prior};bq={norm(q) for _,p,q,y in prior}
 fp=[r for r in b[100:] if norm(r[1]) not in bp and norm(r[2]) not in bq]
 groups={"snli-fresh":sorted(sp,key=lambda r:h(SEED+"nli"+str(r[0])))[:1200],"bool-fresh":sorted(fp,key=lambda r:h(SEED+"bool"+str(r[0])))[:600]}
 manifest={"seed":SEED,"pins":PINS,"eligible":{"snli":len(sp),"bool":len(fp)},"ids":{k:[r[0] for r in v] for k,v in groups.items()}}
 for k,rs in groups.items():(new/(k+".json")).write_text(json.dumps(rs,ensure_ascii=False)+"\n")
 (new/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 print({k:len(v) for k,v in groups.items()},manifest["eligible"])
if __name__=="__main__":main()

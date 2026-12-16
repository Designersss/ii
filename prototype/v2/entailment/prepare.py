"""Private pinned data preparation; split by input identity, not outcome."""
import hashlib,json,re,sys
from pathlib import Path
import duckdb
PINS={"bool-train.parquet":"4f028e992c0bd4df30b9f056f4946b64f5c23028034ff0ed5ea467d8538cc623","bool-dev.parquet":"52355d11524b4b874a9b9dcc278feb10f672d52c4f4eff9872e695ede59820f8","snli-train.parquet":"ef9a7b25d97390a62aeda7abe26aec8640600f50b818eaeb9107097d60ac6620","snli-dev.parquet":"00f5ed8deaed007fef3022f0215b287efbab815b1bb31ac3f3ff4f4129d41ffe"}
SEED="II-entailment-20261216-v1"
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def norm(x):return " ".join(re.findall(r"\w+",x.lower()))
def main():
 w=Path(sys.argv[1]).resolve();con=duckdb.connect();con.execute("SET threads=1")
 for k,v in PINS.items():assert hashlib.sha256((w/k).read_bytes()).hexdigest()==v
 def rows(name,cols):
  return [(i,*r) for i,r in enumerate(con.execute("select "+cols+" from read_parquet(?)",[str(w/name)]).fetchall())]
 sd=rows("snli-dev.parquet","premise,hypothesis,label")
 st=rows("snli-train.parquet","premise,hypothesis,label")
 # Select by input index then filter invalid and premise overlap; no train premise equal to any dev premise.
 forbidden={norm(p) for _,p,q,y in sd}
 train=[r for r in st if r[3] in (0,1,2) and norm(r[1]) not in forbidden]
 snfit=sorted(train,key=lambda r:h(SEED+"snli-fit"+str(r[0])))[:30000]
 snval=sorted((r for r in sd if r[3] in (0,1,2)),key=lambda r:h(SEED+"snli-val"+str(r[0])))[:1200]
 bt=rows("bool-train.parquet","passage,question,answer");bd=rows("bool-dev.parquet","passage,question,answer")
 cal=[r for r in bt if int(h(SEED+norm(r[1]))[:8],16)%8==0]
 cp={norm(r[1]) for r in cal};cq={norm(r[2]) for r in cal}
 fit=[r for r in bt if norm(r[1]) not in cp and norm(r[2]) not in cq]
 assert not ({norm(r[1]) for r in fit}&cp or {norm(r[2]) for r in fit}&cq)
 # Exclude first 100 already exposed by #94, and exact passage or question matches to any training row or exposed dev.
 bp={norm(r[1]) for r in bt+bd[:100]};bq={norm(r[2]) for r in bt+bd[:100]}
 fresh=[r for r in bd[100:] if norm(r[1]) not in bp and norm(r[2]) not in bq]
 hold=sorted(fresh,key=lambda r:h(SEED+"bool-hold"+str(r[0])))[:600]
 groups={"snli-fit":snfit,"snli-val":snval,"bool-fit":fit,"bool-cal":cal,"bool-hold":hold}
 manifest={"seed":SEED,"pins":PINS,"selection":{k:[r[0] for r in v] for k,v in groups.items()},"counts":{k:len(v) for k,v in groups.items()},"bool_fresh_pool":len(fresh),"bool_fit_excluded":len(bt)-len(fit)-len(cal)}
 for k,rs in groups.items():
  (w/(k+".json")).write_text(json.dumps(rs,ensure_ascii=False)+"\n")
 (w/"manifest.json").write_text(json.dumps(manifest,separators=(",",":"))+"\n")
 print(manifest["counts"],"fresh pool",len(fresh),"fit excluded",manifest["bool_fit_excluded"],flush=True)
if __name__=="__main__":main()

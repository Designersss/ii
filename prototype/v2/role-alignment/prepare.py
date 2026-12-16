"""Deterministic subset identities; no fresh-label selection."""
import csv,hashlib,json,sys
from pathlib import Path
SEED="II-role-alignment-20261216-v1"
def sha(b):return hashlib.sha256(b).hexdigest()
def key(s):return sha((SEED+s).encode())
def main():
    old,previous,w=map(Path,sys.argv[1:])
    def load(p,n):return json.loads((p/(n+".json")).read_text())
    fit=sorted(load(old,"snli-fit"),key=lambda r:key("fit"+str(r[0])))[:2400]
    cal=load(old,"snli-val")
    # This pilot reuses #96 fresh1200 strictly as regression, reserving HANS as new family.
    regression=load(previous,"snli-fresh")
    raw=(w/"hans.tsv").read_bytes();assert sha(raw)=="c55b62feef9913070e88f38938dc2492018c945ac81f70139346472494124e79"
    data=list(csv.DictReader(raw.decode().splitlines(),delimiter="\t"));assert len(data)==30000
    # Uniform hash sample independently of gold.
    sample=sorted(data,key=lambda r:key("hans"+r["pairID"]))[:600]
    hans=[[r["pairID"],r["sentence1"],r["sentence2"],0 if r["gold_label"]=="entailment" else 1] for r in sample]
    groups={"fit":fit,"cal":cal,"regression":regression,"hans":hans}
    for k,v in groups.items():(w/(k+".json")).write_text(json.dumps(v,ensure_ascii=False)+"\n")
    (w/"hans-meta.json").write_text(json.dumps([{k:r[k] for k in ("pairID","heuristic","subcase")} for r in sample])+"\n")
    m={"seed":SEED,"ids":{k:[r[0] for r in v] for k,v in groups.items()},"hans_sha256":sha(raw)}
    (w/"manifest.json").write_text(json.dumps(m,separators=(",",":"))+"\n")
    print({k:len(v) for k,v in groups.items()},sha((w/"manifest.json").read_bytes()))
if __name__=="__main__":main()

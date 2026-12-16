"""Disjoint input manifests; no test outcomes used by router selection."""
import csv, hashlib, json, re, sys
from pathlib import Path
import duckdb
SEED = "II-selective-role-routing-20261216-v1"
def digest(b): return hashlib.sha256(b).hexdigest()
def norm(s): return " ".join(re.findall(r"\w+", s.lower()))
def load(p, name): return json.loads((p/(name+".json")).read_text())
def select(rows, name, n):
    return sorted(rows, key=lambda x: digest((SEED+name+str(x[0])).encode()))[:n]
def main():
    old, prev, role, work = map(Path, sys.argv[1:])
    work.mkdir(exist_ok=True)
    pins = {"snli-test.parquet": "4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c",
            "hans.tsv": "c55b62feef9913070e88f38938dc2492018c945ac81f70139346472494124e79"}
    for path in (prev/"snli-test.parquet", role/"hans.tsv"):
        assert digest(path.read_bytes()) == pins[path.name]
    excluded = {norm(p) for _, p, q, y in load(old,"snli-fit")+load(old,"snli-val")+load(prev,"snli-fresh")}
    conn = duckdb.connect()
    conn.execute("SET threads=1")
    sn = [(i,*r) for i,r in enumerate(conn.execute("select premise,hypothesis,label from read_parquet(?)",[str(prev/"snli-test.parquet")]).fetchall())]
    eligible = [r for r in sn if r[3] in (0,1,2) and norm(r[1]) not in excluded]
    hans_cal = load(role,"hans")
    blocked = {norm(r[1]) for r in hans_cal}
    prior_ids = {r[0] for r in hans_cal}
    raw = list(csv.DictReader((role/"hans.tsv").read_text().splitlines(),delimiter="\t"))
    pool = [[r["pairID"],r["sentence1"],r["sentence2"],0 if r["gold_label"]=="entailment" else 1]
            for r in raw if r["pairID"] not in prior_ids and norm(r["sentence1"]) not in blocked]
    groups = {"snli-cal":load(old,"snli-val"),"hans-cal":hans_cal,"snli-test":select(eligible,"snli",1200),"hans-test":select(pool,"hans",2400)}
    assert len(groups["snli-test"])==1200 and len(groups["hans-test"])==2400
    assert not {norm(r[1]) for r in groups["snli-test"]} & excluded
    assert not {norm(r[1]) for r in groups["hans-test"]} & blocked
    for name,rows in groups.items():
        (work/(name+".json")).write_text(json.dumps(rows,ensure_ascii=False)+"\n")
    meta = {r["pairID"]: [r["heuristic"],r["subcase"]] for r in raw}
    (work/"hans-meta.json").write_text(json.dumps({r[0]:meta[r[0]] for r in groups["hans-test"]})+"\n")
    manifest = {"seed":SEED,"pins":pins,"eligible":{"snli":len(eligible),"hans":len(pool)},"ids":{k:[r[0] for r in v] for k,v in groups.items()}}
    (work/"manifest.json").write_text(json.dumps(manifest,separators=(",",":"))+"\n")
    print(manifest["eligible"],digest((work/"manifest.json").read_bytes()))
if __name__=="__main__":main()

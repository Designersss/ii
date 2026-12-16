"""Frozen new-family diagnostic. Deterministic sampling based only on input identity."""
import hashlib,json,sys,xml.etree.ElementTree as ET,zipfile,re
from pathlib import Path
from fractions import Fraction
SEED="II-independent-20261216-v1"
PINS={"asdiv.xml":"ef8904068482919ac48c8eeaaf6df344b8a308ba66d048c2d4d87eab82dc4929","boolq.json":"3decb23d0a08673127d5c8ba12843c83b12152b637fba87d883b950b2b9fef36","drop.zip":"39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6"}
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(t):return " ".join(re.findall(r"\w+",t.lower()))
def flatten(t):return " ".join(t.split())
def request(q,p=None):
    r={"question":flatten(q)}
    if p is not None:r["document"]={"table":[],"pre_text":[p],"post_text":[]}
    return r
def choose(rows,n):
    assert len({r[0] for r in rows})==len(rows)
    return sorted(rows,key=lambda r:sha((SEED+r[0]).encode()))[:n]
def main():
    root,work=map(Path,sys.argv[1:]);data={k:(work/k).read_bytes() for k in PINS}
    assert all(sha(data[k])==v for k,v in PINS.items())
    # No exact question duplicates with the prior supervised program/FinQA training input.
    seen={norm(x.split("\t")[0]) for x in (root/"ii-v2-programs-build-20261215/combined-fit.tsv").read_text().splitlines()}
    seen.update(norm(json.loads(x)["question"]) for x in (root/"ii-v2-integrated-build-20261215/gsm-train.jsonl").read_text().splitlines())
    for k in ("train","dev","test"):
        seen.update(norm(x["qa"]["question"]) for x in json.loads((root/"ii-v2-finqa-20261216"/(k+".json")).read_bytes()))
    allmath=[]
    for p in ET.fromstring(data["asdiv.xml"]).iter("Problem"):
        allmath.append((p.attrib["ID"],request(p.findtext("Body","")+" "+p.findtext("Question","")),p.findtext("Answer","")))
    assert len(allmath)==2305
    math=[r for r in allmath if norm(r[1]["question"]) not in seen]
    boolq=[(str(r["row_idx"]),request(r["row"]["question"],r["row"]["passage"]),r["row"]["answer"]) for r in json.loads(data["boolq.json"])["rows"]]
    assert len(boolq)==100
    with zipfile.ZipFile(work/"drop.zip") as z:
        dev=json.loads(z.read("drop_dataset/drop_dataset_dev.json"))
    drop=[(pid+":"+str(i)+":"+q["query_id"],request(q["question"],p["passage"]),[q["answer"]]+q.get("validated_answers",[])) for pid,p in dev.items() for i,q in enumerate(p["qa_pairs"])]
    assert len(drop)==9536
    groups={"ASDiv":choose(math,200),"BoolQ":boolq,"DROP":choose(drop,200)}
    manifest={"seed":SEED,"sources":PINS,"selection":{"ASDiv":"first 200 by seeded SHA256 of ID after exact question overlap exclusion","BoolQ":"validation rows 0:100","DROP":"first 200 by seeded SHA256 of passage ID, within-passage position and query ID"},"overlap_excluded":{"ASDiv":len(allmath)-len(math)},"ids":{k:[r[0] for r in v] for k,v in groups.items()}}
    for k,rows in groups.items():
        (work/(k+"-inputs.json")).write_text(json.dumps([{"id":i,"request":r} for i,r,g in rows],ensure_ascii=False)+"\n")
        (work/(k+"-gold.json")).write_text(json.dumps([{"id":i,"gold":g} for i,r,g in rows],ensure_ascii=False)+"\n")
    (work/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print("sample manifest",sha((work/"manifest.json").read_bytes()),"ASDiv excluded",len(allmath)-len(math),{k:len(v) for k,v in groups.items()})
if __name__=="__main__":main()

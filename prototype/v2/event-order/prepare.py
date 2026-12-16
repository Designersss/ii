"""Pinned TORQUE v1 files; document-disjoint train/cal, untouched labeled dev."""
import ast, hashlib, json, re, sys
from pathlib import Path
SEED="II-event-order-20261216-v1"
PINS={"train.json":"ad939c59ea81ad1efdc0d0d4b66f78737293bcf15d77ae00191247a33ca2923d",
      "dev.json":"7a8dd84c984f28a5284bdfda57b447218e1269cd2eaf05b5e173394fc1522434"}
def sha(b):return hashlib.sha256(b).hexdigest()
def key(s):return sha((SEED+s).encode())
def docid(s):return s.rsplit("_sentid_",1)[0]
def norm(s):return " ".join(re.findall(r"\w+",s.lower()))
def cue(s):
    m=list(re.finditer(r"\b(before|after)\b",s,re.I))
    return m[0].group().lower() if len(m)==1 else None
def gold(text,a):
    spans=[]
    assert len(a["indices"])==len(a["spans"])
    for k,s in zip(a["indices"],a["spans"]):
        i,j=ast.literal_eval(k)
        assert 0<=i<j<=len(text) and text[i:j]==s
        spans.append([i,j])
    return sorted(set(map(tuple,spans)))
def main():
    data,w=map(Path,sys.argv[1:]);w.mkdir(exist_ok=True)
    for k,v in PINS.items():assert sha((data/k).read_bytes())==v
    train=json.loads((data/"train.json").read_text())
    dev=json.loads((data/"dev.json").read_text())
    blocked={docid(i) for i in dev};blocked_text={norm(p["passage"]) for p in dev.values()}
    tr={}
    for record in train:
        for p in record["passages"]:
            i=p["events"][0]["passageID"];t=p["passage"]
            if docid(i) in blocked or norm(t) in blocked_text:continue
            if i not in tr:tr[i]=[t,{}]
            assert tr[i][0]==t
            for q in p["question_answer_pairs"]:
                if q["isAnswered"] and cue(q["question"]):
                    tr[i][1].setdefault(q["question"],gold(t,q["answer"]))
    eligible=[i for i,(t,qs) in tr.items() if qs]
    cal=sorted((i for i in eligible if int(key(docid(i))[:8],16)%5==0),key=key)[:100]
    cal_text={norm(tr[i][0]) for i in cal}
    fit=sorted((i for i in eligible if int(key(docid(i))[:8],16)%5!=0 and norm(tr[i][0]) not in cal_text),key=key)[:400]
    assert len(fit)==400 and len(cal)==100
    assert not {docid(i) for i in fit}&{docid(i) for i in cal}
    groups={"fit":[[i,*tr[i]] for i in fit],"cal":[[i,*tr[i]] for i in cal]}
    groups["dev"]=[[i,p["passage"],{q:gold(p["passage"],v["answer"]) for q,v in p["question_answer_pairs"].items() if cue(q)}] for i,p in sorted(dev.items())]
    manifest={"seed":SEED,"pins":PINS,"ids":{k:[i for i,t,qs in v] for k,v in groups.items()},
              "counts":{k:[len(v),sum(len(qs) for i,t,qs in v)] for k,v in groups.items()}}
    for k,rows in groups.items():
        (w/(k+".json")).write_text(json.dumps(rows,ensure_ascii=False)+"\n")
    (w/"manifest.json").write_text(json.dumps(manifest,separators=(",",":"))+"\n")
    print(manifest["counts"],sha((w/"manifest.json").read_bytes()))
if __name__=="__main__":main()

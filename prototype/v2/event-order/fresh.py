"""A new document-held-out sample from unused TORQUE train records."""
import json,sys
from pathlib import Path
from prepare import PINS,sha,key,docid,norm,cue,gold
def main():
    data,w=map(Path,sys.argv[1:])
    for k,v in PINS.items():assert sha((data/k).read_bytes())==v
    known=[r for k in ("fit","cal","dev") for r in json.loads((w/(k+".json")).read_text())]
    docs={docid(r[0]) for r in known};texts={norm(r[1]) for r in known}
    tr={}
    for rec in json.loads((data/"train.json").read_text()):
        for p in rec["passages"]:
            i=p["events"][0]["passageID"];t=p["passage"]
            if docid(i) in docs or norm(t) in texts:continue
            if i not in tr:tr[i]=[t,{}]
            assert tr[i][0]==t
            for q in p["question_answer_pairs"]:
                if q["isAnswered"] and cue(q["question"]):
                    tr[i][1].setdefault(q["question"],gold(t,q["answer"]))
    ids=sorted((i for i,v in tr.items() if v[1]),key=lambda i:key("fresh"+i))[:150]
    assert len(ids)==150
    groups=[[i,*tr[i]] for i in ids]
    assert not {docid(i) for i,t,q in groups}&docs
    assert not {norm(t) for i,t,q in groups}&texts
    p=w/"fresh.json";p.write_text(json.dumps(groups,ensure_ascii=False)+"\n")
    m=w/"fresh-manifest.json";m.write_text(json.dumps({"ids":ids,"questions":sum(len(r[2]) for r in groups)},separators=(",",":"))+"\n")
    print(len(ids),sum(len(r[2]) for r in groups),sha(m.read_bytes()))
if __name__=="__main__":main()

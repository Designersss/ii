"""Train-only negative subsampling; fresh doc holdout and exposed dev regression."""
import hashlib,json,struct,sys
from pathlib import Path
import numpy as np
import spacy
from evaluate import features,logits,select,metrics,sparse,load,sha,controls,score,prediction

def sample(src,dest):
    counts=[0,0];seen=[0,0]
    with src.open("rb") as f,dest.open("wb") as out:
        i=0
        while head:=f.read(4):
            y,n=struct.unpack("<HH",head);body=f.read(2*n);assert len(body)==2*n and y in (0,1)
            seen[y]+=1
            keep=y==1 or int.from_bytes(hashlib.blake2s(("event-negative-20261216:"+str(i)).encode(),digest_size=4).digest(),"little")%5==0
            if keep:out.write(head+body);counts[y]+=1
            i+=1
    return seen,counts

def main():
    w,trainer=map(Path,sys.argv[1:]);nlp=spacy.load("en_core_web_sm",exclude=["ner"])
    assert spacy.__version__=="3.8.21" and nlp.meta["version"]=="3.8.0"
    controls(nlp)
    weights={};sizes={};initial=load(w,"results");chosen={}
    for m in ("b","g"):
        weights[m]=np.fromfile(w/(m+".weights"),dtype="<f4").reshape(sparse.H,2)
        assert sha((w/(m+".weights")).read_bytes())==initial["weights"][m]
        chosen[m]=initial["selection"][m]
        sizes[m]=sample(w/(m+".bin"),w/(m+"-balanced.bin"))
        weights[m+"-balanced"]=sparse.fit(trainer,w/(m+"-balanced.bin"),w/(m+"-balanced.weights"),2)
    assert sizes["b"]==sizes["g"]
    cal=list(features(nlp,load(w,"cal")))
    for name in ("b-balanced","g-balanced"):
        mode=name[0]
        s,g=select(cal,logits(weights[name],cal,mode),mode)
        chosen[name]={"selected":s,"grid":g}
    del cal
    (w/"balanced-selection.json").write_text(json.dumps(chosen,indent=2)+"\n")
    print("chosen",[(k,v["selected"]) for k,v in chosen.items()],flush=True)
    result={"training_counts":sizes,"weights":{m:sha((w/(m+".weights")).read_bytes()) for m in weights},
            "selection":chosen,"groups":{}}
    for group in ("dev","fresh"):
        rows=list(features(nlp,load(w,group)));y=np.array([bool(r["gold"]) for r in rows])
        out={"n":len(rows),"nonempty_gold":int(y.sum()),"empty_gold":int((~y).sum()),
             "anchor":sum(r["anchor"] for r in rows),"closure":sum(bool(r["closure"]) for r in rows),
             "multi_step":sum(r["chains"]>0 for r in rows),"gold_spans":sum(len(r["gold"]) for r in rows),
             "candidate_gold":sum(len(set(r["positions"])&r["gold"]) for r in rows),"metrics":{}}
        f1={"empty":(~y).astype(float)}
        for name in ("direct","closure","order",*weights):
            mode=name[0] if name in weights else name
            z=logits(weights[name],rows,mode) if name in weights else None
            t=chosen[name]["selected"]["threshold"] if name in chosen else 0.
            met,s=metrics(rows,mode,z,t)
            met["nonempty_gold_f1"]=float(s[y].mean());met["empty_gold_f1"]=float(s[~y].mean())
            out["metrics"][name]=met;f1[name]=s
        out["metrics"]["always-empty"]={"n":len(rows),"macro_f1":float((~y).mean()),"exact":int((~y).sum()),"nonempty_gold_f1":0.,"empty_gold_f1":1.}
        # Paired document bootstrap for descriptive uncertainty, deterministic.
        docs={}
        for i,r in enumerate(rows):docs.setdefault(r["doc"],[]).append(i)
        groups=list(docs.values());count=np.array(list(map(len,groups)))
        rng=np.random.default_rng(20261216);draws=rng.integers(len(groups),size=(1000,len(groups)))
        out["paired"]={}
        for a,b in (("b-balanced","b"),("g-balanced","g"),("g-balanced","b-balanced"),("g","b")):
            delta=f1[a]-f1[b];sums=np.array([delta[g].sum() for g in groups])
            distribution=sums[draws].sum(1)/count[draws].sum(1)
            out["paired"][a+"-minus-"+b]={"delta":float(delta.mean()),"ci95":np.percentile(distribution,[2.5,97.5]).tolist(),"docs":len(groups)}
        result["groups"][group]=out
        print(group,[(k,round(v["macro_f1"],4),v["exact"]) for k,v in out["metrics"].items()],out["paired"],flush=True)
        del rows
    (w/"balanced-results.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()

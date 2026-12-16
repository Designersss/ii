"""Reproducibility and paired diagnostics. No fitting or selection on holdout."""
import json,sys,math,hashlib,time
from pathlib import Path
import numpy as np
from train import H, load, stat, predict, bool_features, qfeatures, pairfeatures
from reader import Reader
def mcnemar(a,b):
    gains=sum(y and not x for x,y in zip(a,b));losses=sum(x and not y for x,y in zip(a,b));n=gains+losses
    p=min(1.,2*sum(math.comb(n,i) for i in range(min(gains,losses)+1))/2**n) if n else 1.
    return {"gains":gains,"losses":losses,"exact_two_sided_p":p}
def main():
    root,first,second=map(Path,sys.argv[1:]);a=json.loads((first/"results.json").read_text());b=json.loads((second/"results.json").read_text())
    for k in a:
        if k!="wall_s":assert a[k]==b[k],k
    rd=Reader(first,a["weights"]);hold=load(root,"bool-hold");ys=[int(y) for _,p,q,y in hold]
    models={k:np.fromfile(first/(k+".weights"),dtype="<f4").reshape(H,3 if k.startswith("nli") else 2) for k in a["weights"]}
    pred={k:stat(hold,models[k],models["nli-pair"],k)[1] for k in ("question","pair","transfer")}
    correct={k:[r[0]==y for r,y in zip(v,ys)] for k,v in pred.items()};correct["majority"]=[y==1 for y in ys]
    checks=0
    for (_,p,q,y),record in zip(hold,pred["pair"]):
        r={"task":"boolean","premise":p,"query":q};o=rd.ask(r,True)
        assert o["value"]==bool(record[0]) and o["margin"]==record[1] and not o["semantic_verified"]
        assert o["status"]=="candidate" and all(p[e["start"]:e["end"]]==e["text"] for e in o["source_spans"])
        assert rd.ask(r,False)["status"]=="unsupported";checks+=1
    nli=load(root,"snli-val")
    for _,p,q,y in nli:
        o=rd.ask({"task":"entailment","premise":p,"query":q},True)
        i,m=predict(models["nli-pair"],pairfeatures(p,q))
        assert o["value"]==("entailment","neutral","contradiction")[i] and o["margin"]==m
        checks+=1
    assert rd.ask({"task":"invalid","premise":"p","query":"q"},True)["status"]=="invalid"
    assert rd.ask({"task":"boolean","premise":"","query":"q"},True)["status"]=="invalid"
    assert rd.ask({"task":"boolean","premise":"p"*8193,"query":"q"},True)["status"]=="invalid"
    assert rd.ask({"task":"boolean","premise":"p","query":"q","answer":True},True)["status"]=="invalid"
    # Resident prediction timing, first 100 holdout rows, includes exact source spans/digest.
    ts=[]
    for _,p,q,y in hold[:100]:
        t=time.perf_counter_ns();rd.ask({"task":"boolean","premise":p,"query":q},True);ts.append((time.perf_counter_ns()-t)/1e6)
    ts.sort()
    report={"full_replay":True,"adapter_parity":checks,"input_controls":4,
            "paired":{k:mcnemar(correct[x],correct[y]) for k,x,y in (("pair_vs_majority","majority","pair"),("pair_vs_question","question","pair"),("transfer_vs_pair","pair","transfer"))},
            "resident_boolean_latency_ms":{"n":100,"p50":ts[49],"p95":ts[94],"max":ts[-1]}}
    (first/"verification.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":main()

"""Bounded typed text relation candidate adapter. No automatic task routing or promotion."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from train import H, predict, pairfeatures, bool_features
LABELS=("entailment","neutral","contradiction")
class Reader:
    def __init__(self,root,expected):
        root=Path(root);self.models={}
        for name,c in (("nli-pair",3),("pair",2),("transfer",2)):
            raw=(root/(name+".weights")).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=expected[name]["sha256"]:raise ValueError("model digest")
            w=np.frombuffer(raw,dtype="<f4").reshape(H,c)
            if not np.isfinite(w).all():raise ValueError("nonfinite model")
            self.models[name]=w
    def ask(self,r,research=False):
        if not isinstance(r,dict) or set(r)!={"task","premise","query"} or r["task"] not in ("entailment","boolean"):
            return {"status":"invalid","value":None}
        p,q=r["premise"],r["query"]
        if not isinstance(p,str) or not isinstance(q,str) or not p.strip() or not q.strip() or len(p)>8192 or len(q)>4096:
            return {"status":"invalid","value":None}
        if not research:return {"status":"unsupported","value":None,"reason":"semantic-gate-not-promoted"}
        if r["task"]=="entailment":
            i,m=predict(self.models["nli-pair"],pairfeatures(p,q))
            v=LABELS[i];sources=[(0,len(p))]
        else:
            f,ss=bool_features(p,q,self.models["nli-pair"],"pair");i,m=predict(self.models["pair"],f)
            v=bool(i);sources=[(a,b) for a,b,t in ss[:1]]
        return {"status":"candidate","value":v,"margin":m,"semantic_verified":False,
                "source_digest":hashlib.sha256(p.encode()).hexdigest(),"source_spans":[{"start":a,"end":b,"text":p[a:b]} for a,b in sources]}
if __name__=="__main__":
    r=Reader(sys.argv[1],json.loads(Path(sys.argv[2]).read_text())["weights"])
    for line in sys.stdin:
        try:o=r.ask(json.loads(line),"--research" in sys.argv)
        except (ValueError,TypeError):o={"status":"invalid","value":None}
        print(json.dumps(o,ensure_ascii=False),flush=True)

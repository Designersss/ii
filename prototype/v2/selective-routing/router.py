"""Calibrated routing among frozen NLI experts; research candidates only."""
import hashlib, json, math, sys, time
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/"role-alignment"))
from evaluate import relation, sparse, encoder
from extract import Extractor

THRESHOLDS=(0.,.25,.5,.75,1.,1.5,2.,3.,4.,6.)
CTX=(0.,.5,1.,2.,4.,1e9)
MODES=("none","overlap","entailment")
TARGET=.75

def digest(b): return hashlib.sha256(b).hexdigest()
def load(p,k): return json.loads((p/(k+".json")).read_text())

def pred_margin(z,binary):
    p=int(z.argmax())
    if binary:
        return int(p!=0),float(abs(z[0]-max(z[1:])))
    s=np.sort(z)
    return p,float(s[-1]-s[-2])

def overlap(p,q):
    a,b=sparse.words(p),sparse.words(q)
    x,y=sparse.content(a),sparse.content(b)
    return bool(y and y<=x and a!=b)

def route(z,n,flag,risk,binary,policy):
    """Callables evaluated only if selected; return label (-1 abstain), margin, calls."""
    if policy is None: return -1,0.,False,False
    context,mode,th=policy
    _,margin=pred_margin(z,binary)
    use_context=margin<context
    if use_context: z=z+.25*n()
    label,margin=pred_margin(z,binary)
    use_parse=(margin>=th and label==0 and
               (mode=="entailment" or (mode=="overlap" and risk)))
    if margin<th or (use_parse and flag()):
        label=-1
    return label,margin,use_context,use_parse

class Experts:
    def __init__(self,old,prev,sem):
        p=old/"run/nli-pair.weights";q=prev/"repro/nli.npz"
        assert digest(p.read_bytes())==load(old/"run","results")["weights"]["nli-pair"]["sha256"]
        assert digest(q.read_bytes())==load(prev,"results")["weights"]["nli"]["sha256"]
        self.s=np.fromfile(p,dtype="<f4").reshape(sparse.H,3)
        self.n=encoder.Model.load(q)
        self.parser=Extractor(sem)
    def sparse(self,p,q):return sparse.logits(self.s,sparse.pairfeatures(p,q))
    def context(self,p,q):
        a,b,_=encoder.encode([[0,p,q,0]])
        return self.n.forward(a,b)[0]
    def parse(self,p,q):
        a,b=self.parser.texts([p,q])
        return relation(a,b,"syntax")[1].get("swap",0)>0

def features(ex,rows):
    z=np.array([ex.sparse(p,q) for _,p,q,y in rows])
    a,b,_=encoder.encode(rows)
    n=np.concatenate([ex.n.forward(a[i:i+encoder.B],b[i:i+encoder.B]) for i in range(0,len(a),encoder.B)])
    texts=list(dict.fromkeys(t for _,p,q,y in rows for t in (p,q)))
    graphs=dict(zip(texts,ex.parser.texts(texts)))
    flags=[];multiple=[];risks=[]
    for _,p,q,y in rows:
        a,b=graphs[p],graphs[q]
        for s,g in ((p,a),(q,b)):
            assert all(s[t["start"]:t["end"]]==t["w"] for t in g["tokens"])
        flags.append(relation(a,b,"syntax")[1].get("swap",0)>0)
        multiple.append(sum(a["tokens"][e["p"]]["pos"]=="VERB" for e in a["syntax"])>=2)
        risks.append(overlap(p,q))
    return {"z":z,"n":n,"flag":np.array(flags),"multi":np.array(multiple),"risk":np.array(risks),"y":np.array([r[3] for r in rows])}

def batch(f,binary,policy):
    if policy is None:
        zero=np.zeros(len(f["y"]),bool)
        return np.full(len(zero),-1),np.zeros(len(zero)),zero,zero
    c,m,t=policy
    z=f["z"]; n=f["n"]
    def margins(x):
        if binary:return (x.argmax(1)!=0).astype(int),abs(x[:,0]-np.max(x[:,1:],axis=1))
        s=np.sort(x,axis=1);return x.argmax(1),s[:,-1]-s[:,-2]
    _,conf=margins(z)
    cn=conf<c
    z=z+.25*n*cn[:,None]
    p,conf=margins(z)
    pn=(p==0)&(conf>=t)&(f["risk"] if m=="overlap" else m=="entailment")
    p=np.where((conf<t)|(pn&f["flag"]),-1,p)
    return p,conf,cn,pn

def stats(f,p,cn,pn,mask=None):
    if mask is None:mask=np.ones(len(p),bool)
    y=f["y"][mask];p=p[mask];a=p>=0;correct=int((p==y).sum());accepted=int(a.sum())
    return {"n":len(p),"accepted":accepted,"correct":correct,"wrong":accepted-correct,
            "refused":len(p)-accepted,"precision":correct/accepted if accepted else None,
            "context_calls":int(cn[mask].sum()),"parse_calls":int(pn[mask].sum())}

def select(f,binary,kind):
    if kind=="sparse": policies=[(0.,"none",t) for t in THRESHOLDS]
    elif kind=="context": policies=[(1e9,"none",t) for t in THRESHOLDS]
    elif kind=="full-guard":policies=[(1e9,"entailment",t) for t in THRESHOLDS]
    else:policies=[(c,m,t) for c in CTX for m in MODES for t in THRESHOLDS]
    eligible=[];records=[]
    for pol in policies:
        p,_,cn,pn=batch(f,binary,pol);s=stats(f,p,cn,pn)
        records.append([pol,s])
        if s["accepted"]>=max(30,.2*s["n"]) and s["precision"]>=TARGET:
            # Cost proxy prioritizes fewer parses, then fewer context calls at equal correct/coverage.
            eligible.append((pol,s))
    selected=max(eligible,key=lambda v:(v[1]["correct"],v[1]["accepted"],-v[1]["parse_calls"],-v[1]["context_calls"])) if eligible else None
    return selected,records

def controls():
    z=np.array([3.,1.,0.]);calls=[]
    def n():calls.append("context");return np.array([-12.,0.,0.])
    def flag():calls.append("parse");return True
    assert route(z,n,flag,True,False,(0.,"none",1.))[0]==0 and calls==[]
    assert route(z,n,flag,True,False,(4.,"entailment",0.))[0]==1 and calls==["context"]
    calls.clear()
    assert route(z,n,flag,True,True,(0.,"overlap",0.))[0]==-1 and calls==["parse"]
    calls.clear()
    assert route(z,n,flag,False,True,(0.,"overlap",0.))[0]==0 and calls==[]
    assert route(z,n,flag,True,True,(0.,"entailment",4.))[0]==-1 and calls==[]
    assert route(z,n,flag,True,True,None)[0]==-1 and calls==[]

def main():
    old,prev,sem,w=map(Path,sys.argv[1:]);ex=Experts(old,prev,sem)
    controls()
    result={"controls":6,"target_precision":TARGET,"groups":{}}
    # Fit/select route hyperparameters on calibration data only, before reading holdout features.
    selected={}
    for task in ("snli","hans"):
        binary=task=="hans"
        f=features(ex,load(w,task+"-cal"))
        selected[task]={}
        for kind in ("sparse","context","full-guard","router"):
            pol,grid=select(f,binary,kind);selected[task][kind]=pol
            (w/(task+"-"+kind+"-grid.json")).write_text(json.dumps(grid,indent=2)+"\n")
        print("cal",task,selected[task],flush=True)
    (w/"selection.json").write_text(json.dumps(selected,indent=2)+"\n")
    result["selection"]=selected
    for task in ("snli","hans"):
        binary=task=="hans"
        rows=load(w,task+"-test");f=features(ex,rows)
        output={}
        policies={"sparse-all":(0.,"none",0.),"context-all":(1e9,"none",0.),"context-guard":(1e9,"entailment",0.)}
        policies.update({k+"-selected":v[0] if v is not None else None for k,v in selected[task].items()})
        if binary:
            meta=load(w,"hans-meta")
            masks={k:np.array([meta[r[0]][0]==k for r in rows]) for k in ("lexical_overlap","subsequence","constituent")}
            masks["subject-object-swap"]=np.array([meta[r[0]][1]=="ln_subject/object_swap" for r in rows])
        else:masks={}
        masks["multi-verb"]=f["multi"]
        masks["overlap"]=f["risk"]
        for name,policy in policies.items():
            p,conf,cn,pn=batch(f,binary,policy)
            # Verify scalar conditional implementation against vectorized evaluation on every input.
            for i in range(len(rows)):
                pl,_,c,q=route(f["z"][i],lambda:f["n"][i],lambda:f["flag"][i],f["risk"][i],binary,policy)
                assert (pl,c,q)==(p[i],cn[i],pn[i])
            output[name]=dict(stats(f,p,cn,pn),digest=digest(p.astype("<i4").tobytes()),
                              slices={k:stats(f,p,cn,pn,m) for k,m in masks.items()})
        # Binary forced veto is an accuracy reference, never an abstention policy.
        if binary:
            p,_,cn,pn=batch(f,binary,(1e9,"entailment",0.))
            p=np.where(p==-1,1,p)
            output["context-forced-veto"]=dict(stats(f,p,cn,pn),slices={k:stats(f,p,cn,pn,m) for k,m in masks.items()})
        # Post-hoc descriptive equal-coverage comparison on SNLI; no threshold tuning.
        # Rank unlabeled scores; use stable manifest order for ties.
        if not binary:
            result["snli_at_75pct_coverage"]={}
            for name in ("sparse","context","router"):
                v=selected[task][name]
                if v is None:continue
                c,m,_=v[0]
                p,conf,cn,pn=batch(f,binary,(c,m,0.))
                order=np.argsort(-conf,kind="stable")
                keep=[i for i in order if p[i]>=0][:900]
                pp=np.full(len(p),-1);pp[keep]=p[keep]
                result["snli_at_75pct_coverage"][name]=stats(f,pp,cn,pn)
        result["groups"][task]=output
        print("test",task,{k:{x:y for x,y in v.items() if x not in ("slices","digest")} for k,v in output.items()},flush=True)
    (w/"results.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()

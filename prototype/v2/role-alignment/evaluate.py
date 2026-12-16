"""Role-alignment ablation with frozen sparse baseline and calibration-only selection."""
import collections,hashlib,json,math,sys,subprocess
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/"entailment"))
import train as sparse
sys.path.insert(0,str(P/"token-encoder"))
import encoder
def digest(b):return hashlib.sha256(b).hexdigest()
def load(w,k):return json.loads((w/(k+".json")).read_text())
def events(g,mode):
    ts=g["tokens"];out=[]
    for e in g[mode]:
        t=ts[e["p"]];r=collections.defaultdict(set)
        for i,k,m in e["roles"]:r[k].add(ts[i]["l"])
        out.append((t["l"],e["sense"],e["neg"],r))
    return out
def relation(a,b,mode):
    aa,bb=events(a,mode),events(b,mode);f=["role:bias"]
    counts=collections.Counter()
    for v,s,n,r in bb:
        matches=[(u,t,m,z) for u,t,m,z in aa if u==v]
        if not matches:counts["missing_pred"]+=1;continue
        counts["matched_pred"]+=1
        # Maximal role match with stable order, not a proof of event identity.
        u,t,m,z=max(matches,key=lambda e:sum(len(r[k]&e[3].get(k,set())) for k in r))
        counts["neg_mismatch"]+=n!=m
        if s!="?" and t!="?":counts["sense_match"]+=s==t;counts["sense_diff"]+=s!=t
        for k,vs in r.items():
            same=z.get(k,set());other=set().union(*(x for j,x in z.items() if j!=k))
            counts[k+":match"]+=len(vs&same)
            counts[k+":missing"]+=len(vs-same)
            counts[k+":wrong_role"]+=len((vs-same)&other)
            counts[k+":different"]+=bool(same and not (same&vs))
        if r.get("ARG0") and r.get("ARG1") and z.get("ARG0") and z.get("ARG1"):
            if r["ARG0"]&z["ARG1"] and r["ARG1"]&z["ARG0"]:counts["swap"]+=1
            if r["ARG0"]&z["ARG0"] and r["ARG1"]&z["ARG1"]:counts["both_match"]+=1
    counts["p_events"]=len(aa);counts["q_events"]=len(bb)
    keys=["matched_pred","missing_pred","neg_mismatch","sense_match","sense_diff","swap","both_match","p_events","q_events"]+[r+":"+k for r in ("ARG0","ARG1","ARG2") for k in ("match","missing","wrong_role","different")]
    f+=["role:"+k+":"+str(min(4,counts[k])) for k in keys]
    f+=["role:any:"+k for k in keys if counts[k]]
    return f,dict(counts)
def rows(w,k):
    rs=load(w,k);gs=[]
    for i in range(0,len(rs),300 if k=="fit" else len(rs)):gs+=load(w,k+"-"+str(i))
    assert len(rs)==len(gs)
    for (i,p,q,y),(j,a,b) in zip(rs,gs):
        assert i==j
        for txt,g in ((p,a),(q,b)):
            assert all(txt[t["start"]:t["end"]]==t["w"] for t in g["tokens"])
        yield i,p,q,y,a,b
def logits(w,fs):return sparse.logits(w,fs)
def score(z,y,binary=False):
    pred=z.argmax(1)
    if binary:pred=(pred!=0).astype(int)
    return int((pred==y).sum())
def stats(z,y,binary=False):
    p=z.argmax(1)
    if binary:p=(p!=0).astype(int)
    return {"n":len(y),"correct":int((p==y).sum()),"pred_counts":np.bincount(p,minlength=2 if binary else 3).tolist()}
def main():
    old,previous,w=map(Path,sys.argv[1:]);modes=("syntax","events")
    fit=list(rows(w,"fit"));cal=list(rows(w,"cal"))
    base=np.fromfile(old/"run/nli-pair.weights",dtype="<f4").reshape(sparse.H,3)
    assert digest((old/"run/nli-pair.weights").read_bytes())==json.loads((old/"run/results.json").read_text())["weights"]["nli-pair"]["sha256"]
    neural_path=previous/"repro/nli.npz"
    assert digest(neural_path.read_bytes())==json.loads((previous/"results.json").read_text())["weights"]["nli"]["sha256"]
    neural=encoder.Model.load(neural_path)
    models={}
    for mode in modes:
        path=w/(mode+".bin")
        with path.open("wb") as f:
            for i,p,q,y,a,b in fit:sparse.write(f,y,relation(a,b,mode)[0])
        models[mode]=sparse.fit(old/"fit",path,w/(mode+".weights"),3)
    def evaluate(rs):
        y=np.asarray([r[3] for r in rs]);z=np.asarray([logits(base,sparse.pairfeatures(p,q)) for _,p,q,_,a,b in rs])
        zz={m:np.asarray([logits(models[m],relation(a,b,m)[0]) for _,p,q,_,a,b in rs]) for m in modes}
        return y,z,zz
    y,z,zz=evaluate(cal);selection={}
    for mode in modes:
        grid=[(score(z+alpha*zz[mode],y),alpha) for alpha in (0.,.25,.5,1.,2.)]
        best=sorted(grid,key=lambda x:(-x[0],x[1]))[0]
        selection[mode]={"grid":grid,"alpha":best[1],"role_only":stats(zz[mode],y)}
    (w/"selection.json").write_text(json.dumps(selection,indent=2)+"\n")
    result={"calibration":{"sparse":stats(z,y),"selection":selection},"groups":{},"weights":{m:digest((w/(m+".weights")).read_bytes()) for m in modes}}
    for k in ("regression","hans"):
        rs=list(rows(w,k));y,z,zz=evaluate(rs);binary=k=="hans"
        # Standard HANS mapping: neutral/contradiction -> non-entailment.
        data=encoder.encode([[i,p,q,y] for i,p,q,y,a,b in rs])
        a,b,_=data
        nz=np.concatenate([neural.forward(a[i:i+encoder.B],b[i:i+encoder.B]) for i in range(0,len(a),encoder.B)])
        # Frozen #96 alpha=.25, no selection on HANS.
        zs={"sparse":z,"context-blend":z+.25*nz}
        for m in modes:zs[m+"-only"]=zz[m];zs[m+"-blend"]=z+selection[m]["alpha"]*zz[m]
        # Binary veto: never infer contradiction merely from a role mismatch.
        pred=z.argmax(1);swaps={m:[] for m in modes}
        for _,p,q,_,a,b in rs:
            for m in modes:swaps[m].append(relation(a,b,m)[1].get("swap",0)>0)
        if binary:
            meta=load(w,"hans-meta");assert [m["pairID"] for m in meta]==[r[0] for r in rs]
            # Diagnostic rule: convert entailment to non-entailment on explicit reciprocal role swap.
            # Not used on ordinary three-way NLI (would conflate neutral/contradiction).
            for m in modes:
                v=z.copy();v[np.asarray(swaps[m]),0]=-1e9;zs[m+"-swap-veto"]=v
                v=zs["context-blend"].copy();v[np.asarray(swaps[m]),0]=-1e9;zs["context-"+m+"-swap-veto"]=v
        report={name:stats(v,y,binary) for name,v in zs.items()}
        for name,v in zs.items():
            p=v.argmax(1);p=(p!=0).astype(int) if binary else p
            basep=z.argmax(1);basep=(basep!=0).astype(int) if binary else basep
            report[name]["gains"]=int(((p==y)&(basep!=y)).sum());report[name]["losses"]=int(((p!=y)&(basep==y)).sum())
            report[name]["digest"]=digest(p.astype("<i4").tobytes())
            if binary:
                report[name]["by_heuristic"]={h:{"n":sum(t["heuristic"]==h for t in meta),"correct":int(sum(t["heuristic"]==h and a==b for t,a,b in zip(meta,p,y)))} for h in sorted({t["heuristic"] for t in meta})}
                ix=[i for i,t in enumerate(meta) if t["subcase"]=="ln_subject/object_swap"]
                report[name]["subject_object_swap"]={"n":len(ix),"correct":int(sum(p[i]==y[i] for i in ix))}
        result["groups"][k]={"metrics":report,"swap_flags":{m:{"n":sum(swaps[m]),"gold_nonentailment":int(sum(flag and label!=0 for flag,label in zip(swaps[m],y)))} for m in modes}}
    # Check synthetic structural pair features independently of parser.
    def g(a,b):
        return {"tokens":[{"l":"chase"},{"l":a},{"l":b}],"events":[{"p":0,"sense":"chase.01","neg":False,"roles":[[1,"ARG0",1.],[2,"ARG1",1.]]}]}
    assert relation(g("alice","bob"),g("bob","alice"),"events")[1]["swap"]==1
    assert relation(g("alice","bob"),g("alice","bob"),"events")[1].get("swap",0)==0
    assert relation(g("alice","bob"),g("alice","bob"),"events")[1]["both_match"]==1
    result["controls"]=3
    (w/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()

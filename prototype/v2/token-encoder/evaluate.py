"""Frozen calibration selection and fresh evaluation; no fit on test rows."""
import collections,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
from encoder import Model,encode,load_rows,sparse,B,check_grad
def digest(b):return hashlib.sha256(b).hexdigest()
def logits(m,data):
    a,b,y=data
    return np.concatenate([m.forward(a[i:i+B],b[i:i+B]) for i in range(0,len(y),B)])
def sparse_logits(rows,model,nli,boolean):
    return np.asarray([sparse.logits(model,sparse.bool_features(p,q,nli,"pair")[0] if boolean else sparse.pairfeatures(p,q)) for _,p,q,y in rows])
def stats(z,y,th=0):
    p=z.argmax(1);m=np.sort(z,axis=1);margin=m[:,-1]-m[:,-2];accepted=margin>=th
    return {"n":len(y),"accepted":int(accepted.sum()),"correct":int(((p==y)&accepted).sum()),"wrong":int(((p!=y)&accepted).sum()),"refused":int((~accepted).sum())}
def gate(z,y):
    grid=[{"threshold":t,**stats(z,y,t)} for t in (0.,.25,.5,.75,1.,1.5,2.,2.5,3.,4.)]
    good=[r for r in grid if r["accepted"]>=30 and r["correct"]/r["accepted"]>=.75]
    return max(good,key=lambda r:(r["accepted"],-r["threshold"])) if good else None
def mcnemar(a,b):
    g=int((~a&b).sum());l=int((a&~b).sum());n=g+l
    p=min(1.,2*sum(math.comb(n,i) for i in range(min(g,l)+1))/2**n) if n else 1.
    return {"gains":g,"losses":l,"p":p}
def main():
    old,w=map(Path,sys.argv[1:]);r=w/"repro";models={n:Model.load(r/(n+".npz")) for n in ("nli","direct","direct-early","transfer","transfer-early")}
    oldres=json.loads((old/"run/results.json").read_text())
    def frozen(k,c):
        f=old/"run"/(k+".weights");assert digest(f.read_bytes())==oldres["weights"][k]["sha256"]
        return np.fromfile(f,dtype="<f4").reshape(sparse.H,c)
    nli=frozen("nli-pair",3);boolean=frozen("pair",2)
    result={"calibration":{},"heldout":{},"weights":{},"gradient_controls":check_grad(),"repeat_training":{}}
    # Select blend and gate on already exposed calibration only, before reading fresh files.
    configs={}
    for task,calname,names,sp in (("SNLI","snli-val",["nli"],nli),("BoolQ","bool-cal",["direct","direct-early","transfer","transfer-early"],boolean)):
        cal=load_rows(old,calname);data=encode(cal,task=="BoolQ");y=data[2];z=sparse_logits(cal,sp,nli,task=="BoolQ")
        zs={n:logits(models[n],data) for n in names}
        candidates=[(stats(z,y)["correct"],"sparse",0.)]
        for n,nz in zs.items():
            candidates.extend((stats(z+alpha*nz,y)["correct"],n,alpha) for alpha in (.25,.5,1.,2.))
        # Prefer smaller added weight on ties.
        best=sorted(candidates,key=lambda x:(-x[0],x[2],x[1]))[0]
        chosen=z if best[1]=="sparse" else z+best[2]*zs[best[1]]
        result["calibration"][task]={"sparse":stats(z,y),"neural":{k:stats(v,y) for k,v in zs.items()},"blend_grid":candidates,"selected":list(best),"gate":gate(chosen,y),"sparse_gate":gate(z,y)}
        configs[task]=best
    (w/"selection.json").write_text(json.dumps(result["calibration"],indent=2)+"\n")
    for task,holdname,names,sp in (("SNLI","snli-fresh",["nli"],nli),("BoolQ","bool-fresh",["direct","direct-early","transfer","transfer-early"],boolean)):
        rows=load_rows(w,holdname);data=encode(rows,task=="BoolQ");y=data[2]
        z=sparse_logits(rows,sp,nli,task=="BoolQ");zs={n:logits(models[n],data) for n in names}
        best=configs[task];chosen=z if best[1]=="sparse" else z+best[2]*zs[best[1]]
        g=result["calibration"][task]["gate"]
        allz={"sparse":z,**zs,"selected":chosen}
        swapped=[(i,rows[(j+1)%len(rows)][1],q,label) for j,(i,p,q,label) in enumerate(rows)]
        swapped_data=encode(swapped,task=="BoolQ")
        sz=sparse_logits(swapped,sp,nli,task=="BoolQ")
        swapped_models={n:logits(models[n],swapped_data) for n in names}
        swapchosen=sz if best[1]=="sparse" else sz+best[2]*swapped_models[best[1]]
        record={k:{"all":stats(v,y),"record_digest":digest(v.astype("<f4").tobytes()),"paired_vs_sparse":mcnemar(z.argmax(1)==y,v.argmax(1)==y)} for k,v in allz.items()}
        record["selected"]["gate"]=stats(chosen,y,g["threshold"]) if g else None
        sg=result["calibration"][task]["sparse_gate"];record["sparse"]["gate"]=stats(z,y,sg["threshold"]) if sg else None
        record["selected"]["rotated_passage"]=stats(swapchosen,y)
        record["selected"]["changed_predictions"]=int((chosen.argmax(1)!=swapchosen.argmax(1)).sum())
        record["majority"]={"correct":int(np.bincount(y).max()),"n":len(y),"note":"hindsight majority label upper bound for constant classifier"}
        result["heldout"][task]=record
    for name in models:
        f=r/(name+".npz");result["weights"][name]={"sha256":digest(f.read_bytes()),"file_bytes":f.stat().st_size,"array_bytes":sum(x.nbytes for x in models[name].p.values())}
    for name in ("nli","direct","transfer"):
        result["repeat_training"][name]=(w/(name+".npz")).read_bytes()==(r/(name+".npz")).read_bytes() and (w/(name+"-history.json")).read_bytes()==(r/(name+"-history.json")).read_bytes()
        assert result["repeat_training"][name]
    # Compare resident inference including source extraction and tokenization, first 100 fresh BoolQ.
    rows=load_rows(w,"bool-fresh")[:100];best=configs["BoolQ"];times={k:[] for k in ("sparse","neural_early","selected")}
    for row in rows:
        _,p,q,y=row
        t=time.perf_counter_ns();spz=sparse_logits([row],boolean,nli,True);times["sparse"].append((time.perf_counter_ns()-t)/1e6)
        t=time.perf_counter_ns();a=encode([row],True);nz=logits(models["direct-early"],a);times["neural_early"].append((time.perf_counter_ns()-t)/1e6)
        t=time.perf_counter_ns();spz=sparse_logits([row],boolean,nli,True)
        if best[1]!="sparse":spz=spz+best[2]*logits(models[best[1]],encode([row],True))
        times["selected"].append((time.perf_counter_ns()-t)/1e6)
    result["latency_ms"]={k:{"n":100,"p50":float(np.median(v)),"p95":float(np.quantile(v,.95))} for k,v in times.items()}
    (w/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("calibration","weights","gradient_controls")},indent=2))
    print("CALIBRATION",json.dumps({k:{x:y for x,y in v.items() if x!="blend_grid"} for k,v in result["calibration"].items()}))
if __name__=="__main__":main()

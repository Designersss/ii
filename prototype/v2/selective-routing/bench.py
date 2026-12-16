"""Resident serial route latency, with all experts already loaded."""
import json, sys, time
from pathlib import Path
import numpy as np
from router import Experts, route, overlap, load, batch, features, stats

def main():
    old,prev,sem,w=map(Path,sys.argv[1:])
    start=time.perf_counter();ex=Experts(old,prev,sem)
    load_ms=(time.perf_counter()-start)*1000
    selected=load(w,"selection")
    results={}
    for task in ("snli","hans"):
        binary=task=="hans"
        rows=load(w,task+"-test")[:120]
        f=features(ex,rows)
        policies={"sparse-all":(0.,"none",0.),"context-all":(1e9,"none",0.),"context-guard":(1e9,"entailment",0.)}
        policies.update({k+"-selected":v[0] for k,v in selected[task].items() if v is not None})
        output={}
        for name,policy in policies.items():
            expected,*_=batch(f,binary,policy)
            def run(row):
                _,p,q,y=row
                t=time.perf_counter_ns()
                pred,margin,c,s=route(ex.sparse(p,q),lambda:ex.context(p,q),
                                      lambda:ex.parse(p,q),overlap(p,q),binary,policy)
                return pred,c,s,(time.perf_counter_ns()-t)/1e6
            for row in rows[:8]:run(row)
            values=[];cn=pn=0
            for _ in range(2):
                live=[run(row) for row in rows]
                assert [v[0] for v in live]==expected.tolist()
                cn+=sum(v[1] for v in live);pn+=sum(v[2] for v in live)
                values.extend(v[3] for v in live)
            output[name]={"n":len(rows),"repeats":2,"p50_ms":float(np.percentile(values,50)),
                          "p95_ms":float(np.percentile(values,95)),"total_ms":float(sum(values)),
                          "context_calls":cn,"parse_calls":pn,"parity":True}
        results[task]=output
    (w/"latency.json").write_text(json.dumps({"load_ms":load_ms,"groups":results},indent=2)+"\n")
    print(json.dumps(results),flush=True)
if __name__=="__main__":main()

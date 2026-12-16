"""Regression on previously exposed TAT-QA rows; no quality tuning or claims."""
import hashlib,json,statistics,subprocess,sys,time
from pathlib import Path
import numpy as np
from dispatch import Dispatcher,learn,branches

def main():
    old,work,out=map(Path,sys.argv[1:4])
    model=learn.load(work)
    weights=np.fromfile(old/"pair.weights",dtype="<f4").reshape(learn.s.H,2)
    pair=weights[:,1]-weights[:,0]
    rows=[r for r,g in learn.external(work/"tatqa-dev.json")][:200]
    # Frozen original implementation remains unchanged.
    t=time.perf_counter()
    expected=[learn.predict(r,model,pair,"beam") for r in rows]
    reference_s=time.perf_counter()-t
    assert [branches.predict(r,model,pair,"beam") for r in rows]==expected
    result={"questions":len(rows),"candidate_programs":sum(map(len,expected)),
            "reference_s":reference_s,"modes":{},"controls":0}
    # Exact score, candidate order, source provenance and command parity.
    for name,workers,threshold in [("serial",1,120),("always",2,0),("adaptive",2,120)]:
        durations=[]
        for _ in range(3):
            t=time.perf_counter()
            with Dispatcher(model,pair,workers,threshold) as dispatcher:
                actual=[dispatcher.predict(r) for r in rows]
            durations.append(time.perf_counter()-t)
            assert actual==expected
        result["modes"][name]={"samples_s":durations,"median_s":statistics.median(durations),
            "delegated":dispatcher.delegated,"inline":dispatcher.inline}
    # Execute every ordered candidate using the unchanged native rational kernel.
    commands=[p[3] for group in expected for p in group]
    def run(binary):
        return subprocess.check_output([str(binary)],input="\n".join(commands)+"\nexit\n",text=True)
    trace=run(work/"rational")
    assert trace==run(work/"rational-ubsan")
    assert len(trace.splitlines())==len(commands)
    result["trace_sha256"]=hashlib.sha256(trace.encode()).hexdigest()
    result["controls"]+=1
    try: Dispatcher(model,pair,5)
    except ValueError: result["controls"]+=1
    else: raise AssertionError("worker cap")
    try: Dispatcher(model,pair,2,-1)
    except ValueError: result["controls"]+=1
    else: raise AssertionError("negative threshold")
    with Dispatcher(model,pair,1) as d:
        assert d.predict({"qa":{"question":""},"table":[],"pre_text":[],"post_text":[]})==[]
    result["controls"]+=1
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()

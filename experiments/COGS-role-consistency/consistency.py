"""Exploratory post-hoc role consistency check; compare abstention and repair."""
import argparse, collections, importlib.util, json, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"COGS-roles/roles.py"
spec=importlib.util.spec_from_file_location("roles",p)
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
P=R.P
SINGLE={("agent",),("theme",)}

def check(s,y,ev,mode):
    if y is None:return y,"unchanged"
    words=s.lower().split()
    replacements={}
    for i,(verb,sig) in R.signatures(y).items():
        if sig not in SINGLE or i>=len(words):continue
        observed=set(ev.get((words[i],verb),{})) & SINGLE
        if len(observed)==1 and sig not in observed:
            replacements[(verb,i,sig[0])]=next(iter(observed))[0]
    if not replacements:return y,"unchanged"
    if mode=="guard":return None,"contradiction"
    def replace(m):
        key=(m[1],int(m[3]),m[2])
        role=replacements.get(key)
        if role is None:return m[0]
        return f"{m[1]} . {role} ( x _ {m[3]} , {m[4]} )"
    return R.L.EVENT.sub(replace,y),"repaired"

def controls():
    y="run . theme ( x _ 1 , Emma )"
    a="run . agent ( x _ 1 , Emma )"
    s="Emma ran ."
    ev={("ran","run"):{("agent",):3}}
    assert check(s,y,ev,"guard")== (None,"contradiction")
    assert check(s,y,ev,"repair")== (a,"repaired")
    assert check(s,a,ev,"repair")== (a,"unchanged")
    assert check(s,y,{},"repair")== (y,"unchanged")
    assert check(s,y,{("ran","run"):{("agent",):3,("theme",):2}},"repair")== (y,"unchanged")
    b=a+" AND run . theme ( x _ 1 , Noah )"
    assert check(s,b,ev,"repair")== (b,"unchanged")
    assert check(s,None,ev,"repair")== (None,"unchanged")
    assert check("Emma walked .",y,ev,"repair")== (y,"unchanged")
    nested="hope . agent ( x _ 1 , Emma ) AND hope . ccomp ( x _ 1 , x _ 4 ) AND run . theme ( x _ 4 , Noah )"
    assert check("Emma hoped that Noah ran .",nested,ev,"repair")[0]==nested.replace("run . theme","run . agent")
    print("controls=9 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["control","fit","predict","score"])
    a.add_argument("first",nargs="?");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls();return
    if q.mode=="fit":
        t=time.perf_counter_ns()
        m={"base":R.L.fit(q.first),"evidence":R.evidence(q.first)}
        P.dump(q.second,m)
        print(f"state_bytes={Path(q.second).stat().st_size} fit_ns={time.perf_counter_ns()-t}")
    elif q.mode=="predict":
        m=R.model(json.loads(Path(q.first).read_text()))
        ev=m.base.expanded.ev
        sentences=Path(q.second).read_text().splitlines()
        t=time.perf_counter_ns()
        baseline=[m.predict(s,"clause")[0] for s in sentences]
        print(f"baseline_batch_ns={time.perf_counter_ns()-t}")
        out={"baseline":baseline}
        for mode in ("guard","repair"):
            t=time.perf_counter_ns();reasons=collections.Counter();pred=[]
            for s,y in zip(sentences,baseline):
                z,r=check(s,y,ev,mode);pred.append(z);reasons[r]+=1
            print(f"{mode}_extra_ns={time.perf_counter_ns()-t} reasons={dict(reasons)}")
            out[mode]=pred
        P.dump(q.third,out)
    else:
        rows=list(P.rows(q.first));pred=json.loads(Path(q.second).read_text())
        for mode,ys in pred.items():
            assert len(rows)==len(ys)
            print(mode,P.metrics(rows,ys))
            if mode!="baseline":
                changes=collections.Counter()
                for (_,lf,_),before,after in zip(rows,pred["baseline"],ys):
                    if before!=after:
                        state=lambda y:"refused" if y is None else "exact" if y==lf else "wrong"
                        changes[(state(before),state(after))]+=1
                print("paired",sorted(changes.items()))
if __name__=="__main__":main()

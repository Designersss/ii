"""Frozen COGS-trained parsers evaluated zero-shot on SLOG COGS-LF."""
import argparse, collections, importlib.util, json, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"COGS-role-consistency/consistency.py"
spec=importlib.util.spec_from_file_location("consistency",p)
C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
R=C.R; P=C.P

def rows(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        a=line.split("\t")
        if len(a) not in (2,3):raise ValueError("unexpected TSV width")
        yield a[0],a[1],a[2] if len(a)==3 else "unspecified"

def norm(s):return " ".join(s.split())
def status(y,lf):return "refused" if y is None else "exact" if norm(y)==norm(lf) else "wrong"

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["fit","inputs","predict","score","control"])
    a.add_argument("first",nargs="?");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":
        assert status(None,"a")=="refused"
        assert status("a  b","a b")=="exact"
        assert status("a","b")=="wrong"
        print("controls=3 PASS");return
    if q.mode=="fit":
        t=time.perf_counter_ns()
        P.dump(q.second,{"base":R.L.fit(q.first),"evidence":R.evidence(q.first)})
        print(f"state_bytes={Path(q.second).stat().st_size} fit_ns={time.perf_counter_ns()-t}")
    elif q.mode=="inputs":
        P.dump(q.second,[s for s,_,_ in rows(q.first)])
    elif q.mode=="predict":
        m=R.model(json.loads(Path(q.first).read_text()))
        ev=m.base.expanded.ev
        ss=json.loads(Path(q.second).read_text())
        t=time.perf_counter_ns(); base=[m.predict(s,"clause")[0] for s in ss]
        print(f"queries={len(ss)} base_ns={time.perf_counter_ns()-t}")
        out={"baseline":base}
        for mode in ("guard","repair"):
            t=time.perf_counter_ns();out[mode]=[C.check(s,y,ev,mode)[0] for s,y in zip(ss,base)]
            print(f"{mode}_extra_ns={time.perf_counter_ns()-t}")
        P.dump(q.third,out)
    else:
        rr=list(rows(q.first));pred=json.loads(Path(q.second).read_text())
        train={norm(s).lower() for s,_,_ in P.rows(q.third)}
        print("rows",len(rr),"unique_inputs",len({norm(s).lower() for s,_,_ in rr}),"train_overlap",sum(norm(s).lower() in train for s,_,_ in rr))
        for mode,ys in pred.items():
            assert len(rr)==len(ys)
            counts=collections.defaultdict(collections.Counter)
            transitions=collections.Counter()
            for (s,lf,cat),y,b in zip(rr,ys,pred["baseline"]):
                st=status(y,lf)
                counts["all"][st]+=1
                if norm(s).lower() not in train:counts["novel"][st]+=1
                counts["category:"+cat][st]+=1
                if y!=b:transitions[(status(b,lf),st)]+=1
            for key,vals in sorted(counts.items()):
                print(mode,key,dict(sorted(vals.items())))
            print(mode,"paired",sorted(transitions.items()))
if __name__=="__main__":main()

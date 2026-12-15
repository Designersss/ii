"""Resolve bounded template ambiguity using train-only lexical role evidence."""
import argparse, collections, importlib.util, itertools, json, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"COGS-clauses/clauses.py"
spec=importlib.util.spec_from_file_location("clauses",p)
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
P=L.P

def signatures(lf):
    return {i:(verb,tuple(sorted(r for r,_ in roles))) for (verb,i),roles in L.event_groups(lf).items()}

def evidence(path):
    counts=collections.defaultdict(collections.Counter)
    for s,lf,_ in P.rows(path):
        w=s.lower().split()
        for i,(verb,roles) in signatures(lf).items():
            if i<len(w):counts[(w[i],verb)][roles]+=1
    return [[w,v,[[list(k),n] for k,n in sorted(c.items())]] for (w,v),c in sorted(counts.items())]

class Resolver(P.Predictor):
    def __init__(self,m,ev):
        super().__init__(m)
        self.ev={(w,v):{tuple(k):n for k,n in roles} for w,v,roles in ev}
    def decide(self,words,outputs):
        if not outputs:return None,"uncovered"
        if len(outputs)==1:return next(iter(outputs)),"accepted"
        sig={y:signatures(y) for y in outputs}
        positions=set().union(*(s.keys() for s in sig.values()))
        varying={i for i in positions if len({s.get(i) for s in sig.values()})>1}
        if not varying:return None,"ambiguous"
        good=[]
        for y,s in sig.items():
            ok=True
            for i in varying:
                if i not in s or i>=len(words):ok=False;break
                v,roles=s[i]; seen=self.ev.get((words[i],v),{})
                # No majority guess and no rejection of unambiguous unseen uses.
                if len(seen)!=1 or roles not in seen:ok=False;break
            if ok:good.append(y)
        return (good[0],"role_resolved") if len(good)==1 else (None,"ambiguous")
    def predict(self,s):
        words=s.lower().split();matches=[self.root]
        for w in words:
            keys=[w]+["@"+r for r in "NVP" if (w,r) in self.lex]
            matches=[node[k] for node in matches for k in keys if k in node]
            if not matches:return None,"uncovered"
            if len(matches)>256:return None,"budget"
        outputs=set(); work=0
        for node in matches:
            for t,_ in node.get("END",[]):
                slots=sorted({(m[1],int(m[2])) for m in P.SLOT.finditer(t)})
                vals=[self.lex.get((words[i],r),[]) for r,i in slots]
                if not all(vals):continue
                for combo in itertools.product(*vals):
                    work+=1
                    if work>256:return None,"budget"
                    bind=dict(zip(slots,combo))
                    outputs.add(P.SLOT.sub(lambda m:bind[m[1],int(m[2])],t))
        return self.decide(words,outputs)

def model(m):
    result=L.Model(m["base"])
    b=m["base"]["base"]
    result.base.expanded=Resolver({"lex":b["lex"],"templates":b["base"]["templates"]},m["evidence"])
    return result

def controls():
    a="run . agent ( x _ 1 , Emma )"
    t="run . theme ( x _ 1 , Emma )"
    b="walk . agent ( x _ 1 , Emma )"
    def r(ev):return Resolver({"lex":[],"templates":[]},ev)
    w=["emma","ran","."]
    assert r([["ran","run",[[["agent"],2]]]]).decide(w,{a,t})==(a,"role_resolved")
    assert r([["ran","run",[[["agent"],2],[["theme"],1]]]]).decide(w,{a,t})==(None,"ambiguous")
    assert r([]).decide(w,{a,t})==(None,"ambiguous")
    assert r([]).decide(w,{t})==(t,"accepted")
    assert r([["ran","run",[[["agent"],2]]],["ran","walk",[[["agent"],2]]]]).decide(w,{a,b})==(None,"ambiguous")
    assert r([["ran","run",[[["agent"],2]]]]).decide(w,{a,a.replace("Emma","Noah")})==(None,"ambiguous")
    print("controls=6 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["fit","predict","control"])
    a.add_argument("first",nargs="?");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls();return
    start=time.perf_counter_ns()
    if q.mode=="fit":
        m={"base":L.fit(q.first),"evidence":evidence(q.first)}
        P.dump(q.second,m)
        print(f"role_bindings={len(m['evidence'])} fit_ns={time.perf_counter_ns()-start} state_bytes={Path(q.second).stat().st_size}")
    else:
        m=model(json.loads(Path(q.first).read_text()))
        data=Path(q.second).read_text().splitlines();pred=[];reasons=collections.Counter()
        start=time.perf_counter_ns()
        for s in data:
            y,r=m.predict(s,"clause");pred.append(y);reasons[r]+=1
        elapsed=time.perf_counter_ns()-start
        P.dump(q.third,pred)
        print(f"queries={len(data)} batch_ns={elapsed} reasons={dict(sorted(reasons.items()))}")
if __name__=="__main__":main()

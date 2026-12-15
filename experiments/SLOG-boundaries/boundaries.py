"""Explore relative-clause boundaries with train-derived unary role evidence."""
import argparse, collections, importlib.util, json, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"SLOG-relative-gaps/gaps.py"
spec=importlib.util.spec_from_file_location("gaps",p)
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
T=G.T;R=G.R;P=G.P

class Local:
    def __init__(self,old,strict):
        self.old=old;self.m=old.m;self.ev=old.ev;self.strict=strict
    def unary(self,s):
        w=s.split()
        if len(w)!=4 or w[-1]!="." or w[0].lower() not in self.m.base.det:return None
        noun=self.m.base.noun(w[1])
        if noun is None:return None
        options=set()
        for verb in self.m.base.lex.get((w[2].lower(),"V"),[]):
            for roles in self.ev.get((w[2].lower(),verb),{}):
                if roles in (("agent",),("theme",)):options.add((verb,roles[0]))
        if len(options)!=1:return None
        verb,role=next(iter(options))
        decl=f"{noun} ( x _ 1 )"
        return ("* "+decl+" ; " if self.m.base.det[w[0].lower()] else decl+" AND ")+f"{verb} . {role} ( x _ 2 , x _ 1 )"
    def predict(self,s):
        y,r=self.old.predict(s)
        if y is None:
            y=self.unary(s)
            if y is not None:r="unary_evidence"
        if y is not None and self.strict:
            w=s.lower().split()
            for i,(verb,roles) in R.signatures(y).items():
                if i>=len(w):return None,"index"
                observed=self.ev.get((w[i],verb),{})
                if observed and roles not in observed:return None,"unseen_frame"
        return y,r

class Parser:
    def __init__(self,state):
        self.base=G.Parser(state)
        self.variants={}
        for mode in ("expand","frames"):
            g=G.Parser(state)
            g.old=Local(g.old,mode=="frames")
            self.variants[mode]=g
    def predict(self,s):
        y,r=self.base.base.predict(s)
        if y is not None:return {"baseline":y,"expand":y,"frames":y}
        return {"baseline":self.base.gap(s)[0],**{k:m.gap(s)[0] for k,m in self.variants.items()}}

def controls(path):
    examples=[
      ("Emma saw a dog .","see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"),
      ("A dog saw Emma .","dog ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , Emma )"),
      ("A dog rolled .","dog ( x _ 1 ) AND roll . theme ( x _ 2 , x _ 1 )"),
      ("Emma rolled a dog .","roll . agent ( x _ 1 , Emma ) AND roll . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"),
      ("Emma gave a cake to a dog .","give . agent ( x _ 1 , Emma ) AND give . theme ( x _ 1 , x _ 3 ) AND give . recipient ( x _ 1 , x _ 6 ) AND cake ( x _ 3 ) AND dog ( x _ 6 )")]
    Path(path).write_text("".join(s+"\t"+lf+"\ttoy\n" for s,lf in examples))
    m=Parser({"base":R.L.fit(path),"evidence":R.evidence(path)})
    l=m.variants["expand"].old
    assert l.unary("a dog rolled .")=="dog ( x _ 1 ) AND roll . theme ( x _ 2 , x _ 1 )"
    assert l.unary("a dog invented .") is None
    assert l.unary("a dog rolled Emma .") is None
    assert l.unary("Emma rolled .") is None
    assert m.predict(examples[0][0])=={k:examples[0][1] for k in ("baseline","expand","frames")}
    l.ev[("rolled","roll")][("agent",)]=1
    assert l.unary("a dog rolled .") is None
    print("boundary_controls=6 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["control","predict"]);a.add_argument("first");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls(q.first);return
    m=Parser(json.loads(Path(q.first).read_text()))
    ss=json.loads(Path(q.second).read_text())
    out={"baseline":[],"expand":[],"frames":[]};t=time.perf_counter_ns()
    for s in ss:
        for mode,y in m.predict(s).items():out[mode].append(y)
    print(f"queries={len(ss)} combined_batch_ns={time.perf_counter_ns()-t}")
    P.dump(q.third,out)
if __name__=="__main__":main()

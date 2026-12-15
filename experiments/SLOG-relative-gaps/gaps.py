"""Compose additional bounded relative-clause gaps using declarative reconstruction."""
import argparse, collections, importlib.util, json, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"SLOG-questions/questions.py"
spec=importlib.util.spec_from_file_location("questions",p)
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
T=Q.T;R=Q.R;P=Q.P;N=Q.N
class Parser:
    def __init__(self,state):
        self.base=Q.Parser(state)
        self.old=self.base.base
    def candidate(self,w,h,end,mode):
        start=h+2
        head=w[h-1:h+1]
        span=w[start:end]
        if mode=="recipient":
            if not span or span[-1].lower()!="to":return None
            local=span+head+["."]
            mapping=list(range(start,end))+[h-1,h,end]
            hole=len(span)+1
        else:
            if not span:return None
            local=head+span+["."]
            mapping=[h-1,h]+list(range(start,end))+[end]
            hole=1
        y,_=self.old.predict(" ".join(local))
        if y is None:return None
        groups=R.L.event_groups(y)
        if not groups:return None
        root=min(i for _,i in groups)
        allowed={"recipient"} if mode=="recipient" else {"theme","recipient"} if span[0].lower() in ("was","were") else {"agent","theme"}
        roles={r for (v,i),rs in groups.items() if i==root for r,arg in rs if arg==f"x _ {hole}"}
        if len(roles)!=1 or not roles<=allowed:return None
        d,m=N.atoms(y)
        def transform(a):
            decl=N.DECL.fullmatch(a)
            if decl and int(decl[3])==hole:return None
            return N.VAR.sub(lambda x:"x _ "+str(mapping[int(x[1])]),a)
        try:
            d=[a for x in d if (a:=transform(x)) is not None]
            m=[a for x in m if (a:=transform(x)) is not None]
            keep=list(range(h+1))+list(range(end,len(w)))
            reduced=" ".join(w[i] for i in keep)
            z,_=self.old.predict(reduced)
            if z is None:return None
            z=N.VAR.sub(lambda x:"x _ "+str(keep[int(x[1])]),z)
            bd,bm=N.atoms(z)
            noun=self.old.m.base.noun(w[h])
            if not any((a:=N.DECL.fullmatch(x)) and int(a[3])==h and a[2]==noun for x in bd+bm):return None
            m.insert(0,f"{noun} . nmod ( x _ {h} , x _ {mapping[root]} )")
            def key(x):return int(N.VAR.search(x)[1])
            return " ; ".join(sorted(bd+d,key=key)+[" AND ".join(sorted(bm+m,key=key))])
        except (IndexError,TypeError,AttributeError):return None
    def gap(self,s):
        w=s.split();low=[x.lower() for x in w]
        if len(w)>128 or not w or w[-1]!=".":return None,"not_gap"
        heads=[i for i in range(1,len(w)-1) if low[i-1] in self.old.m.base.det and self.old.m.base.noun(w[i]) and low[i+1]=="that"]
        if len(heads)!=1:return None,"not_gap"
        h=heads[0];outputs=set()
        # A bounded, single relative constituent; no label/category input.
        for end in range(h+3,min(len(w),h+18)):
            for mode in ("subject","recipient"):
                if y:=self.candidate(w,h,end,mode):outputs.add(y)
                if len(outputs)>1:return None,"gap_ambiguous"
        return (next(iter(outputs)),"gap") if outputs else (None,"gap_unsupported")
    def predict(self,s):
        y,r=self.base.predict(s)
        return (y,r) if y is not None else self.gap(s)

def controls(path):
    examples=[
      ("Emma saw a dog .","see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"),
      ("A dog saw Emma .","dog ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , Emma )"),
      ("A dog slept .","dog ( x _ 1 ) AND sleep . agent ( x _ 2 , x _ 1 )"),
      ("Emma gave a cake to a dog .","give . agent ( x _ 1 , Emma ) AND give . theme ( x _ 1 , x _ 3 ) AND give . recipient ( x _ 1 , x _ 6 ) AND cake ( x _ 3 ) AND dog ( x _ 6 )"),
      ("A dog was seen by Emma .","dog ( x _ 1 ) AND see . theme ( x _ 3 , x _ 1 ) AND see . agent ( x _ 3 , Emma )")]
    Path(path).write_text("".join(s+"\t"+lf+"\ttoy\n" for s,lf in examples))
    m=Parser({"base":R.L.fit(path),"evidence":R.evidence(path)})
    y,r=m.predict("Emma saw a dog that slept .")
    assert r=="gap" and y=="see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 ) AND dog . nmod ( x _ 3 , x _ 5 ) AND sleep . agent ( x _ 5 , x _ 3 )",(y,r)
    y,r=m.predict("Emma saw a dog that Emma gave a cake to .")
    assert r=="gap" and y=="see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 ) AND dog . nmod ( x _ 3 , x _ 6 ) AND give . agent ( x _ 6 , Emma ) AND give . theme ( x _ 6 , x _ 8 ) AND give . recipient ( x _ 6 , x _ 3 ) AND cake ( x _ 8 )",(y,r)
    y,r=m.predict("A dog that was seen by Emma slept .")
    assert r=="gap" and y=="dog ( x _ 1 ) AND dog . nmod ( x _ 1 , x _ 4 ) AND see . theme ( x _ 4 , x _ 1 ) AND see . agent ( x _ 4 , Emma ) AND sleep . agent ( x _ 7 , x _ 1 )",(y,r)
    assert m.predict("Emma saw a dog that invented .")[0] is None
    assert m.predict("Emma saw a dog that .")[0] is None
    assert m.predict(examples[0][0])[0]==examples[0][1]
    print("gap_controls=6 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["control","predict"]);a.add_argument("first");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls(q.first);return
    m=Parser(json.loads(Path(q.first).read_text()))
    ss=json.loads(Path(q.second).read_text())
    out={"baseline":[],"gaps":[]};reasons=collections.Counter();t=time.perf_counter_ns()
    for s in ss:
        y,r=m.base.predict(s);out["baseline"].append(y)
        if y is None:y,r=m.gap(s)
        out["gaps"].append(y);reasons[r]+=1
    print(f"queries={len(ss)} combined_batch_ns={time.perf_counter_ns()-t} reasons={dict(sorted(reasons.items()))}")
    P.dump(q.third,out)
if __name__=="__main__":main()

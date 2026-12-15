"""Bounded recursive object-gap relative clauses, composed with frozen parser."""
import argparse, collections, importlib.util, json, time, re
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"SLOG-transfer/transfer.py"
spec=importlib.util.spec_from_file_location("transfer",p)
T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
R=T.R; P=R.P; C=T.C; N=R.L.C

class Parser:
    def __init__(self,state):
        self.m=R.model(state);self.ev=self.m.base.expanded.ev
        self.lex=self.m.base.lex;self.det=self.m.base.det
    def old(self,s):
        y,r=self.m.predict(s,"clause")
        return C.check(s,y,self.ev,"repair")[0],r
    def relative(self,s):
        w=s.split();low=[x.lower() for x in w]
        if len(w)>128:return None,"budget"
        defs=[];atoms=[];removed=set();heads=set()
        def noun(i):
            return self.m.base.noun(w[i])
        def np(i,depth):
            if depth>16 or i>=len(w):raise ValueError("budget_or_np")
            if low[i] in self.det and i+1<len(w) and (n:=noun(i+1)):
                h=i+1; ref=f"x _ {h}"
                decl=f"{n} ( {ref} )"
                (defs if self.det[low[i]] else atoms).append(("* " if self.det[low[i]] else "")+decl)
                end=h+1
                if end<len(w) and low[end]=="that":
                    end=rc(h,end,depth+1)
                return ref,end
            names=self.lex.get((low[i],"P"),[])
            if len(names)==1:return names[0],i+1
            raise ValueError("np")
        def rc(head,that,depth):
            if depth>16:raise ValueError("budget")
            subject,i=np(that+1,depth)
            if i>=len(w):raise ValueError("missing_verb")
            verbs=[v for v in self.lex.get((low[i],"V"),[]) if ("agent","theme") in self.ev.get((low[i],v),{})]
            if len(verbs)!=1:raise ValueError("transitive_evidence")
            verb=verbs[0]; n=noun(head)
            if not n:raise ValueError("head")
            atoms.extend([f"{n} . nmod ( x _ {head} , x _ {i} )",
                          f"{verb} . agent ( x _ {i} , {subject} )",
                          f"{verb} . theme ( x _ {i} , x _ {head} )"])
            return i+1
        try:
            i=0
            while i+2<len(w):
                if low[i] in self.det and noun(i+1) and low[i+2]=="that":
                    end=rc(i+1,i+2,1);heads.add(i+1)
                    removed.update(range(i+2,end));i=end
                else:i+=1
            if not heads:return None,"no_relative"
            keep=[i for i in range(len(w)) if i not in removed]
            reduced=" ".join(w[i] for i in keep)
            y,r=self.old(reduced)
            if y is None:return None,"reduced_"+r
            if not N.VAR.search(y):return None,"no_index"
            y=N.VAR.sub(lambda m:"x _ "+str(keep[int(m[1])]),y)
            bd,bm=N.atoms(y)
            declared={}
            for atom in bd+bm:
                if d:=N.DECL.fullmatch(atom):declared[int(d[3])]=d[2]
            if any(declared.get(h)!=noun(h) for h in heads):return None,"unbound_head"
            def key(atom):
                m=N.VAR.search(atom)
                if not m:raise ValueError("unindexed")
                return int(m[1])
            return " ; ".join(sorted(bd+defs,key=key)+[" AND ".join(sorted(bm+atoms,key=key))]),"relative"
        except (ValueError,IndexError) as e:
            return None,"relative_unsupported"
    def predict(self,s):
        y,r=self.old(s)
        if y is not None:return y,r
        return self.relative(s)

def controls(path):
    examples=[
       ("Emma saw a dog .","see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"),
       ("Noah liked a cat .","like . agent ( x _ 1 , Noah ) AND like . theme ( x _ 1 , x _ 3 ) AND cat ( x _ 3 )"),
       ("A cat saw a dog .","cat ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , x _ 4 ) AND dog ( x _ 4 )"),
       ("The dog liked a cat .","* dog ( x _ 1 ) ; like . agent ( x _ 2 , x _ 1 ) AND like . theme ( x _ 2 , x _ 4 ) AND cat ( x _ 4 )"),
    ]
    Path(path).write_text("".join(s+"\t"+lf+"\ttoy\n" for s,lf in examples))
    m=Parser({"base":R.L.fit(path),"evidence":R.evidence(path)})
    y,r=m.predict("Emma saw a dog that Noah liked .")
    assert r=="relative" and y=="see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 ) AND dog . nmod ( x _ 3 , x _ 6 ) AND like . agent ( x _ 6 , Noah ) AND like . theme ( x _ 6 , x _ 3 )",(y,r)
    y,r=m.predict("Emma saw a dog that the dog that Noah liked saw .")
    assert r=="relative" and y=="* dog ( x _ 6 ) ; see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 ) AND dog . nmod ( x _ 3 , x _ 10 ) AND dog . nmod ( x _ 6 , x _ 9 ) AND like . agent ( x _ 9 , Noah ) AND like . theme ( x _ 9 , x _ 6 ) AND see . agent ( x _ 10 , x _ 6 ) AND see . theme ( x _ 10 , x _ 3 )",(y,r)
    y,r=m.predict("A cat that Noah liked saw a dog .")
    assert r=="relative" and "cat . nmod ( x _ 1 , x _ 4 )" in y and "see . agent ( x _ 5 , x _ 1 )" in y,(y,r)
    assert m.predict("Emma saw a dog that Noah invented .")[0] is None
    assert m.predict("Emma saw a dog that Noah .")[0] is None
    assert m.predict("Emma saw a dog .")[0]==examples[0][1]
    assert m.predict("Emma saw a dog "+"that a dog "*18+"liked "*18+".")[0] is None
    print("relative_controls=7 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["control","predict","score"])
    a.add_argument("first");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls(q.first);return
    if q.mode=="predict":
        m=Parser(json.loads(Path(q.first).read_text()))
        ss=json.loads(Path(q.second).read_text())
        out={"baseline":[],"relative":[]};reasons=collections.Counter()
        t=time.perf_counter_ns()
        for s in ss:
            y,r=m.old(s);out["baseline"].append(y)
            if y is None:y,r=m.relative(s)
            out["relative"].append(y);reasons[r]+=1
        print(f"queries={len(ss)} combined_batch_ns={time.perf_counter_ns()-t} reasons={dict(sorted(reasons.items()))}")
        P.dump(q.third,out)
    else:
        rr=list(T.rows(q.first));pred=json.loads(Path(q.second).read_text())
        train={T.norm(s).lower() for s,_,_ in P.rows(q.third)}
        print("rows",len(rr),"train_overlap",sum(T.norm(s).lower() in train for s,_,_ in rr))
        for mode,ys in pred.items():
            assert len(rr)==len(ys)
            counts=collections.defaultdict(collections.Counter);pairs=collections.Counter();cases=0
            for (s,lf,cat),y,b in zip(rr,ys,pred["baseline"]):
                st=T.status(y,lf);counts["all"][st]+=1;counts[cat][st]+=1
                if y is not None and st=="wrong" and T.norm(y).lower()==T.norm(lf).lower():cases+=1
                if y!=b:pairs[(T.status(b,lf),st)]+=1
            for k,v in sorted(counts.items()):print(mode,k,dict(sorted(v.items())))
            print(mode,"paired",sorted(pairs.items()),"case_only",cases)
if __name__=="__main__":main()

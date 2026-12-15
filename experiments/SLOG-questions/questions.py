"""Compose bounded wh-questions through declarative parsing and explicit gap binding."""
import argparse, collections, importlib.util, json, time, re
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"SLOG-relative/relative.py"
spec=importlib.util.spec_from_file_location("relative",p)
A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
T=A.T;R=A.R;P=A.P;N=A.N

class Parser:
    def __init__(self,state):
        self.base=A.Parser(state)
        self.forms=collections.defaultdict(list)
        for (word,lemma),roles in self.base.ev.items():
            if ("agent","theme") in roles or ("agent","recipient","theme") in roles:
                self.forms[lemma].append(word)
        self.lex=self.base.lex
        self.names=sorted({v[0] for (w,r),v in self.lex.items() if r=="P" and len(v)==1})
        self.nouns=sorted({w for (w,r),v in self.lex.items() if r=="N" and len(v)==1 and w.isalpha()})
    def placeholders(self,words):
        low={w.lower() for w in words}
        # One fresh name and one fresh nominal, with no collision in input.
        name=next((x for x in self.names if x.lower() not in low),None)
        noun=next((x for x in self.nouns if x not in low),None)
        if name:yield [name]
        if noun and "a" in self.base.det:yield ["a",noun]
    def reconstruct(self,words,mapping,hole,role):
        y,_=self.base.predict(" ".join(words))
        if y is None:return None
        defs,main=N.atoms(y)
        name=words[hole] if mapping[hole] is None and (len(words[hole])>0 and words[hole][0].isupper()) else None
        gap=f"x _ {hole}"
        hits=[]
        def transform(atom):
            decl=N.DECL.fullmatch(atom)
            if decl and int(decl[3])==hole:return None
            event=R.L.EVENT.fullmatch(atom)
            if event and event[4] in (gap,name):
                hits.append((int(event[3]),event[2]))
            if name:
                atom=re.sub(r"(?<=, )"+re.escape(name)+r"(?= \))","?",atom)
            def var(m):
                i=int(m[1])
                if i==hole:return "?"
                if i>=len(mapping) or mapping[i] is None:raise ValueError("unmapped")
                return "x _ "+str(mapping[i])
            return N.VAR.sub(var,atom)
        try:
            d=[a for x in defs if (a:=transform(x)) is not None]
            m=[a for x in main if (a:=transform(x)) is not None]
            if not hits or not any(r in role for _,r in hits):return None
            if any(r not in role for _,r in hits):return None
            # A theme gap in a ditransitive wh-question precedes recipient.
            if role=={"theme"}:
                for idx,r in hits:
                    event_idx=mapping[idx]
                    places=[i for i,a in enumerate(m) if any(f" . {r} ( x _ {event_idx} ," in a for r in ("agent","theme","recipient"))]
                    if len(places)==3:
                        sorted_atoms=sorted((m[i] for i in places),key=lambda a:{"agent":0,"theme":1,"recipient":2}[a.split(" . ")[1].split()[0]])
                        for i,a in zip(places,sorted_atoms):m[i]=a
            return " ; ".join(d+[" AND ".join(m)])
        except (ValueError,IndexError):return None
    def question(self,s):
        w=s.split();low=[x.lower() for x in w]
        if len(w)<3 or len(w)>128 or low[0] not in ("who","what") or w[-1]!="?":return None,"not_question"
        outputs=set()
        for fill in self.placeholders(w):
            if low[1]!="did":
                words=fill+w[1:-1]+["."]
                mapping=[None]*len(fill)+list(range(1,len(w)))
                role={"theme","recipient"} if low[1] in ("was","were") else {"agent","theme"}
                if y:=self.reconstruct(words,mapping,len(fill)-1,role):outputs.add(y)
                continue
            # Choose terminal clause verb by observed lemma + simple NP subject.
            start=max([i+1 for i,x in enumerate(low) if x=="that"]+[2])
            i=start+2 if start<len(w) and low[start] in self.base.det else start+1
            if i>=len(w)-1:continue
            lemmas=set(self.lex.get((low[i],"V"),[]))
            if low[i] in self.forms:lemmas.add(low[i])
            forms=sorted({f for v in lemmas for f in self.forms[v]} | {low[i]})
            trailing_to=low[-2]=="to"
            role={"recipient"} if trailing_to else {"theme"}
            # For a remaining to-NP insert theme before to; otherwise append
            # after an overt recipient or directly after verb.
            places=[len(w)-1]
            if not trailing_to and i+1<len(w)-1 and low[i+1]=="to":places=[i+1]
            for f in forms[:32]:
                for pos in places:
                    words=w[2:pos]+fill+w[pos:-1]+["."]
                    words[i-2]=f
                    mapping=list(range(2,pos))+[None]*len(fill)+list(range(pos,len(w)))
                    if y:=self.reconstruct(words,mapping,pos-2+len(fill)-1,role):outputs.add(y)
        if len(outputs)==1:return next(iter(outputs)),"question"
        return None,"question_ambiguous" if outputs else "question_unsupported"
    def predict(self,s):
        y,r=self.base.predict(s)
        if y is not None:return y,r
        return self.question(s)

def controls(path):
    examples=[
       ("Emma saw a dog .","see . agent ( x _ 1 , Emma ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )"),
       ("Noah liked a cat .","like . agent ( x _ 1 , Noah ) AND like . theme ( x _ 1 , x _ 3 ) AND cat ( x _ 3 )"),
       ("A cat saw a dog .","cat ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , x _ 4 ) AND dog ( x _ 4 )"),
       ("The dog liked a cat .","* dog ( x _ 1 ) ; like . agent ( x _ 2 , x _ 1 ) AND like . theme ( x _ 2 , x _ 4 ) AND cat ( x _ 4 )"),
       ("Emma liked Noah .","like . agent ( x _ 1 , Emma ) AND like . theme ( x _ 1 , Noah )")]
    Path(path).write_text("".join(s+"\t"+lf+"\ttoy\n" for s,lf in examples))
    m=Parser({"base":R.L.fit(path),"evidence":R.evidence(path)})
    assert m.predict("Who saw a dog ?")[0]=="see . agent ( x _ 1 , ? ) AND see . theme ( x _ 1 , x _ 3 ) AND dog ( x _ 3 )",m.predict("Who saw a dog ?")
    assert m.predict("What did Emma see ?")[0]=="see . agent ( x _ 3 , Emma ) AND see . theme ( x _ 3 , ? )",m.predict("What did Emma see ?")
    assert m.predict("What did a cat see ?")[0]=="cat ( x _ 3 ) AND see . agent ( x _ 4 , x _ 3 ) AND see . theme ( x _ 4 , ? )"
    assert m.predict("What did Emma invent ?")[0] is None
    assert m.predict("Who ?")[0] is None
    assert m.predict(examples[0][0])[0]==examples[0][1]
    print("question_controls=6 PASS")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("mode",choices=["control","predict"])
    a.add_argument("first");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?")
    q=a.parse_args()
    if q.mode=="control":controls(q.first);return
    m=Parser(json.loads(Path(q.first).read_text()))
    ss=json.loads(Path(q.second).read_text())
    out={"baseline":[],"questions":[]};reasons=collections.Counter()
    t=time.perf_counter_ns()
    for s in ss:
        y,r=m.base.predict(s);out["baseline"].append(y)
        if y is None:y,r=m.question(s)
        out["questions"].append(y);reasons[r]+=1
    print(f"queries={len(ss)} combined_batch_ns={time.perf_counter_ns()-t} reasons={dict(sorted(reasons.items()))}")
    P.dump(q.third,out)
if __name__=="__main__":main()

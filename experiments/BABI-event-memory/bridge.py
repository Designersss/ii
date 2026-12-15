"""Bounded event-memory bridge and external bAbI QA5 evaluation."""
import argparse, collections, importlib.util, json, re, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"SLOG-boundaries/boundaries.py"
spec=importlib.util.spec_from_file_location("boundaries",p)
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
R=B.R;P=B.P;G=B.G;N=G.N
ROLES=("agent","theme","recipient")
VERBS={"give","hand","pass"}
FACT=re.compile(r"(\w+) (gave|handed|passed) the (\w+) to (\w+)\.")
QUESTIONS=[
 (re.compile(r"What did (\w+) give to (\w+)\?"),lambda m:(m[1],"?",m[2])),
 (re.compile(r"Who gave the (\w+) to (\w+)\?"),lambda m:("?",m[1],m[2])),
 (re.compile(r"Who did (\w+) give the (\w+) to\?"),lambda m:(m[1],m[2],"?")),
 (re.compile(r"Who received the (\w+)\?"),lambda m:(None,m[1],"?"))]
def direct(s,query):
    if not query:
        m=FACT.fullmatch(s)
        return (m[1],m[3],m[4]) if m else None
    for rx,fn in QUESTIONS:
        if m:=rx.fullmatch(s):return fn(m)
    return None

def records(path):
    story=0
    for line in Path(path).read_text().splitlines():
        idx,tail=line.split(" ",1);idx=int(idx)
        if idx==1:story+=1
        a=tail.split("\t");s=a[0].strip()
        if len(a)==1:yield story,idx,s,None,None
        elif len(a)==3:yield story,idx,s,a[1].strip(),[int(x) for x in a[2].split()]
        else:raise ValueError("bad corpus row")

def norm(s):return re.sub(r"([.?])$"," "+r"\1",s.strip())

def extract(lf,query):
    if lf is None:return None
    defs,main=N.atoms(lf)
    nouns={}
    for a in defs+main:
        d=N.DECL.fullmatch(a)
        if d:nouns[f"x _ {d[3]}"]=d[2]
    groups=collections.defaultdict(list)
    event=re.compile(R.L.EVENT.pattern.replace("|[A-Z][a-z]+)", "|[A-Z][a-z]+|[?])"))
    for atom in main:
        if N.DECL.fullmatch(atom):continue
        m=event.fullmatch(atom)
        if not m:return None
        groups[(m[1],int(m[3]))].append((m[2],m[4]))
    if len(groups)!=1:return None
    (v,_),pairs=next(iter(groups.items()))
    if v not in VERBS:return None
    fields=dict(pairs)
    if len(fields)!=3 or set(fields)!=set(ROLES):return None
    values=tuple(nouns.get(fields[r],fields[r]) for r in ROLES)
    if any(x.startswith("x _ ") for x in values):return None
    if sum(x=="?" for x in values)!=(1 if query else 0):return None
    return values

class Memory:
    def __init__(self):self.facts={}
    def add(self,i,frame):
        if frame is not None:self.facts[i]=tuple(frame)
    def answer(self,q):
        if q is None or q.count("?")!=1:return None
        index=q.index("?")
        for i,v in reversed(self.facts.items()):
            if all(a in (None,"?") or a==b for a,b in zip(q,v)):
                return {"answer":v[index],"source":i}
        return None
    def verify(self,q,a):
        if a is None:return False
        # Independently enumerate eligible source identifiers; verify latest.
        eligible=[i for i,v in self.facts.items() if all(x is None or x=="?" or x==y for x,y in zip(q,v))]
        return bool(eligible) and a["source"]==max(eligible) and self.facts[a["source"]][q.index("?")]==a["answer"]

class Bridge:
    def __init__(self,state,lexical):
        self.model=B.Parser(state)
        self.lexical=lexical
    def frozen(self,s,query):
        y=self.model.predict(norm(s))["frames"]
        return extract(y,query)
    def adapted(self,s,query):
        # Domain adapter: vocabulary slots learned only from raw train statements.
        if query and (m:=QUESTIONS[3][0].fullmatch(s)):
            return (None,m[1],"?") if m[1] in self.lexical["items"] else None
        aliases=self.lexical["aliases"]
        inverse={v:k for k,v in aliases.items()}
        words=norm(s).split()
        converted=[aliases.get(w,w) for w in words]
        converted=[("gave" if w in ("handed","passed") else w) for w in converted]
        v=self.frozen(" ".join(converted).replace(" .",".").replace(" ?","?"),query)
        if v is None:return None
        return tuple(inverse.get(x,x) for x in v)

def train(cogs,babi,dest):
    state={"base":R.L.fit(cogs),"evidence":R.evidence(cogs)}
    model=B.Parser(state)
    lex=model.base.old.m.base.lex
    names=set();items=set();transfers=0
    for _,_,s,a,_ in records(babi):
        if a is None and (m:=FACT.fullmatch(s)):
            names.update((m[1],m[4]));items.add(m[3]);transfers+=1
    # Deterministic injective lexical substitution, not semantic inference.
    available_names=sorted({v[0] for (w,r),v in lex.items() if r=="P" and len(v)==1 and v[0] not in names})
    available_items=sorted({w for (w,r),v in lex.items() if r=="N" and len(v)==1 and w.isalpha() and w not in items})
    assert len(available_names)>=len(names) and len(available_items)>=len(items)
    alias=dict(zip(sorted(names),available_names));alias.update(zip(sorted(items),available_items))
    lexical={"aliases":alias,"items":sorted(items)}
    P.dump(dest,{"state":state,"lexical":lexical})
    print("train_transfers",transfers,"aliases",alias,"state_bytes",Path(dest).stat().st_size)

def predict(model,src,out):
    saved=json.loads(Path(model).read_text());bridge=Bridge(saved["state"],saved["lexical"])
    result=[];t=time.perf_counter_ns();counts=collections.Counter()
    current=None
    for story,i,s,query in json.loads(Path(src).read_text()):
        if story!=current:
            mem={k:Memory() for k in ("frozen","adapted","direct")};current=story
        f={"frozen":bridge.frozen(s,query),"adapted":bridge.adapted(s,query),"direct":direct(s,query)}
        row={"story":story,"i":i}
        for mode,v in f.items():
            counts[(mode,"query" if query else "fact","parsed" if v is not None else "refused")]+=1
            if query:
                a=mem[mode].answer(v)
                if a is not None:assert mem[mode].verify(v,a)
                row[mode]=a
            else:mem[mode].add(i,v)
        if query:result.append(row)
    P.dump(out,result)
    print("pipeline_ns",time.perf_counter_ns()-t,"counts",sorted(counts.items()))
def score(src,out):
    gold=[(story,i,a,sup) for story,i,s,a,sup in records(src) if a is not None]
    pred=json.loads(Path(out).read_text());assert len(gold)==len(pred)
    counts=collections.Counter()
    for (story,i,a,sup),row in zip(gold,pred):
        assert (story,i)==(row["story"],row["i"])
        for mode in ("frozen","adapted","direct"):
            z=row[mode];status="refused" if z is None else "exact" if z["answer"].lower()==a.lower() else "wrong"
            counts[mode,status]+=1
            if z is not None:counts[mode,"support_match" if z["source"] in sup else "support_mismatch"]+=1
    print("questions",len(gold),"results",sorted(counts.items()))

def controls():
    m=Memory();m.add(1,("Emma","cake","Noah"));m.add(2,("Emma","cake","Liam"))
    q=("Emma","cake","?")
    assert m.answer(q)=={"answer":"Liam","source":2}
    assert m.verify(q,m.answer(q))
    assert not m.verify(q,{"answer":"Noah","source":1})
    assert m.answer(("Liam","cake","?")) is None
    assert Memory().answer(q) is None
    assert m.answer((None,"cake","?"))["answer"]=="Liam"
    assert extract("give . agent ( x _ 1 , Emma ) AND give . theme ( x _ 1 , x _ 3 ) AND give . recipient ( x _ 1 , Noah ) AND cake ( x _ 3 )",False)==("Emma","cake","Noah")
    assert extract("give . agent ( x _ 1 , Emma ) AND give . theme ( x _ 1 , ? ) AND give . recipient ( x _ 1 , Noah )",True)==("Emma","?","Noah")
    assert extract("give . agent ( x _ 1 , Emma ) AND give . theme ( x _ 1 , x _ 3 )",False) is None
    assert direct("Who received the cake?",True)==(None,"cake","?")
    print("bridge_controls=10 PASS")

def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["control","fit","inputs","predict","score"]);a.add_argument("args",nargs="*");q=a.parse_args()
    if q.mode=="control":controls()
    elif q.mode=="fit":train(*q.args)
    elif q.mode=="inputs":P.dump(q.args[1],[(story,i,s,a is not None) for story,i,s,a,_ in records(q.args[0])])
    elif q.mode=="predict":predict(*q.args)
    else:score(*q.args)
if __name__=="__main__":main()

"""Learn position-aligned semantic templates from annotated COGS train only."""
import argparse, collections, itertools, json, re, time
from pathlib import Path
ATOM=re.compile(r"([A-Za-z][A-Za-z_-]*)(?P<roles>(?: \. [A-Za-z_-]+)*) \( x _ (\d+)")
NAME=re.compile(r"(?<=, )([A-Z][a-z]+)(?= \))")
SLOT=re.compile(r"@([NVP])(\d+)@")
def rows(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        a=line.split("\t")
        if len(a)!=3: raise ValueError("TSV")
        yield a
def align(sentence,lf):
    words=sentence.split()
    bindings={}
    def bind(i,role,value):
        if i>=len(words) or not re.fullmatch(r"[A-Za-z][A-Za-z_-]*",words[i]): raise ValueError("index")
        b=(role,value)
        if i in bindings and bindings[i]!=b: raise ValueError("ambiguous slot")
        bindings[i]=b
        return "@"+role+str(i)+"@"
    def atom(m):
        roles=m["roles"]
        role="N" if not roles or roles.startswith(" . nmod") else "V"
        i=int(m[3])
        return bind(i,role,m[1])+m[0][len(m[1]):]
    try:
        if "@" in lf or not ATOM.search(lf):return None
        temp=ATOM.sub(atom,lf)
        def name(m):
            where=[i for i,w in enumerate(words) if w==m[1]]
            if len(where)!=1: raise ValueError("name alignment")
            return bind(where[0],"P",m[1])
        temp=NAME.sub(name,temp)
        if not bindings:return None
        pattern=tuple("@"+bindings[i][0] if i in bindings else w.lower() for i,w in enumerate(words))
        restored=SLOT.sub(lambda m:bindings[int(m[2])][1],temp)
        if restored!=lf:raise ValueError("roundtrip")
        return pattern,temp,[(words[i].lower(),role,value) for i,(role,value) in bindings.items()]
    except ValueError:return None
def fit(path):
    lex=collections.defaultdict(set);templates=collections.defaultdict(collections.Counter);memo=collections.defaultdict(set)
    n=aligned=0
    for s,lf,_ in rows(path):
        n+=1;memo[s].add(lf)
        a=align(s,lf)
        if a is None:continue
        aligned+=1;p,t,bindings=a
        templates[p][t]+=1
        for word,role,value in bindings:lex[(word,role)].add(value)
    model={"lex":[[w,r,sorted(v)] for (w,r),v in sorted(lex.items())],"templates":[[list(p),sorted(t.items())] for p,t in sorted(templates.items())]}
    baseline={k:sorted(v) for k,v in sorted(memo.items())}
    print(f"train={n} aligned={aligned} patterns={len(templates)} template_variants={sum(len(v) for v in templates.values())} lexical_bindings={len(lex)} ambiguous_lex={sum(len(v)>1 for v in lex.values())}")
    return model,baseline
class Predictor:
    def __init__(self,m):
        self.lex={(w,r):v for w,r,v in m["lex"]}
        self.root={}
        for pattern,variants in m["templates"]:
            node=self.root
            for key in pattern:node=node.setdefault(key,{})
            node["END"]=variants
    def predict(self,s):
        words=s.lower().split();matches=[self.root]
        for w in words:
            keys=[w]+["@"+r for r in "NVP" if (w,r) in self.lex]
            matches=[node[k] for node in matches for k in keys if k in node]
            if not matches:return None,"uncovered"
            if len(matches)>256:return None,"budget"
        outputs=set()
        for node in matches:
            for t,_ in node.get("END",[]):
                slots=sorted({(m[1],int(m[2])) for m in SLOT.finditer(t)})
                vals=[self.lex.get((words[i],r),[]) for r,i in slots]
                if not all(vals):continue
                for j,combo in enumerate(itertools.product(*vals)):
                    if j>=256:return None,"budget"
                    bind=dict(zip(slots,combo))
                    outputs.add(SLOT.sub(lambda m:bind[m[1],int(m[2])],t))
                    if len(outputs)>1:return None,"ambiguous"
        return (next(iter(outputs)),"accepted") if outputs else (None,"uncovered")
def dump(path,obj):
    Path(path).write_text(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n")
def metrics(rows_,preds):
    total=len(rows_);right=sum(y==lf for (_,lf,_),y in zip(rows_,preds));covered=sum(y is not None for y in preds)
    return dict(total=total,exact=right,wrong=covered-right,refused=total-covered,coverage=covered)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["fit","predict","score","control"])
    p.add_argument("first");p.add_argument("second");p.add_argument("third",nargs="?")
    a=p.parse_args()
    if a.mode=="fit":
        start=time.perf_counter_ns();m,b=fit(a.first);dump(a.second,m);dump(a.third,b)
        print(f"fit_ns={time.perf_counter_ns()-start} model_bytes={Path(a.second).stat().st_size} memo_bytes={Path(a.third).stat().st_size}")
    elif a.mode=="predict":
        # inputs contain only raw sentences, never labels or category.
        model=json.loads(Path(a.first).read_text());m=Predictor(model["template"]) if "template" in model else None
        sentences=Path(a.second).read_text().splitlines();pred=[];reasons=collections.Counter();start=time.perf_counter_ns()
        for s in sentences:
            if m:y,r=m.predict(s)
            else:
                v=model["memo"].get(s,[]);y=v[0] if len(v)==1 else None;r="accepted" if y is not None else "uncovered_or_ambiguous"
            pred.append(y);reasons[r]+=1
        elapsed=time.perf_counter_ns()-start
        dump(a.third,pred);print(f"queries={len(pred)} batch_ns={elapsed} reasons={dict(sorted(reasons.items()))}")
    elif a.mode=="score":
        data=list(rows(a.first));pred=json.loads(Path(a.second).read_text());assert len(data)==len(pred)
        print(json.dumps(metrics(data,pred),sort_keys=True))
        for cat in sorted(set(r[2] for r in data)):
            indices=[i for i,r in enumerate(data) if r[2]==cat]
            print(cat,json.dumps(metrics([data[i] for i in indices],[pred[i] for i in indices]),sort_keys=True))
    else:
        # Gold-independent toy controls for role substitution and ambiguity.
        pth=Path(a.first);pth.write_text("A dog ran .\tdog ( x _ 1 ) AND run . agent ( x _ 2 , x _ 1 )\ttoy\nA cat slept .\tcat ( x _ 1 ) AND sleep . agent ( x _ 2 , x _ 1 )\ttoy\n")
        m,_=fit(pth);pred=Predictor(m)
        assert pred.predict("A cat ran .")[0]=="cat ( x _ 1 ) AND run . agent ( x _ 2 , x _ 1 )"
        assert pred.predict("A zebra ran .")[0] is None
        assert pred.predict("A cat ran")[0] is None
        m["templates"][0][1].append(["wrong",1])
        assert Predictor(m).predict("A cat ran .")[1]=="ambiguous"
        print("controls=4 PASS")
if __name__=="__main__":main()

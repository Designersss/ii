"""Train-derived primitive lexicon and right-branching nominal PP composition."""
import argparse, collections, importlib.util, json, re, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"COGS-pilot/pilot.py"
spec=importlib.util.spec_from_file_location("pilot",p); P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
NMOD=re.compile(r"([A-Za-z][A-Za-z_-]*) \. nmod \. ([A-Za-z_-]+) \( x _ (\d+) , x _ (\d+) \)")
DECL=re.compile(r"(\* )?([A-Za-z][A-Za-z_-]*) \( x _ (\d+) \)")
VAR=re.compile(r"x _ (\d+)")
PRIM_N=re.compile(r"LAMBDA a \. ([A-Za-z][A-Za-z_-]*) \( a \)")
PRIM_V=re.compile(r"([A-Za-z][A-Za-z_-]*) \. (?:agent|theme|recipient) \( e ,")
def atoms(lf):
    chunks=lf.split(" ; ")
    return chunks[:-1],chunks[-1].split(" AND ")
def fit(path):
    base,_=P.fit(path)
    lex={(w,r):set(v) for w,r,v in base["lex"]}
    added=0; prim=0; preps=collections.Counter();det=collections.defaultdict(set)
    for s,lf,cat in P.rows(path):
        w=s.split(); lower=[x.lower() for x in w]
        if len(w)==1 and cat=="primitive":
            prim+=1;match=PRIM_N.fullmatch(lf)
            if match:r,v="N",match[1]
            elif lf==s and s[0].isupper():r,v="P",s
            elif lf.startswith("LAMBDA ") and (match:=PRIM_V.search(lf)):r,v="V",match[1]
            else:continue
            key=(s.lower(),r)
            added+=v not in lex.get(key,set())
            lex.setdefault(key,set()).add(v)
            continue
        if not VAR.search(lf):continue
        for atom in sum((x for x in atoms(lf)),[]):
            m=DECL.fullmatch(atom)
            if m:
                i=int(m[3])
                if 0<i<len(w) and re.fullmatch(r"[a-z]+",lower[i-1]):
                    det[lower[i-1]].add(bool(m[1]))
        for m in NMOD.finditer(lf):
            i,j=map(int,(m[3],m[4]))
            if j==i+3 and j<len(w) and lower[i+1]==m[2]:
                preps[m[2]]+=1
    model={"base":base,"lex":[[w,r,sorted(v)] for (w,r),v in sorted(lex.items())],
           "preps":sorted(preps),"det":{k:next(iter(v)) for k,v in sorted(det.items()) if len(v)==1 and k in {"a","the"}}}
    print(f"primitive_rows={prim} new_bindings={added} preps={dict(preps)} determiner_rules={model['det']}")
    return model
class Model:
    def __init__(self,m):
        self.base=P.Predictor(m["base"])
        self.expanded=P.Predictor({"lex":m["lex"],"templates":m["base"]["templates"]})
        self.lex=self.expanded.lex;self.preps=set(m["preps"]);self.det=m["det"]
    def noun(self,w):
        v=self.lex.get((w.lower(),"N"),[])
        return v[0] if len(v)==1 else None
    def compose(self,s):
        w=s.split()
        if len(w)>128:return None,"budget"
        low=[x.lower() for x in w];keep=[];links=[];i=0
        while i<len(w):
            if i+1<len(w) and low[i] in self.det and self.noun(w[i+1]):
                keep.extend([i,i+1]);head=i+1;i+=2
                while i+2<len(w) and low[i] in self.preps and low[i+1] in self.det and self.noun(w[i+2]):
                    target=i+2
                    links.append((head,low[i],target,self.det[low[i+1]]))
                    head=target;i+=3
            else:keep.append(i);i+=1
        if not links:return None,"no_composition"
        reduced=" ".join(w[i] for i in keep)
        y,r=self.expanded.predict(reduced)
        if y is None:return None,"reduced_"+r
        if not VAR.search(y):return None,"unsupported_lf"
        try:
            y=VAR.sub(lambda m:"x _ "+str(keep[int(m[1])]),y)
        except IndexError:return None,"index"
        defs,main=atoms(y)
        declared={}
        for atom in defs+main:
            if m:=DECL.fullmatch(atom):declared[int(m[3])]=m[2]
        for head,prep,target,definite in links:
            noun=self.noun(w[head]);child=self.noun(w[target])
            if declared.get(head)!=noun or target in declared:return None,"head"
            declared[target]=child
            decl=f"{child} ( x _ {target} )"
            if definite:defs.append("* "+decl)
            else:main.append(decl)
            main.append(f"{noun} . nmod . {prep} ( x _ {head} , x _ {target} )")
        def key(atom):
            m=VAR.search(atom)
            if not m:raise ValueError("unindexed atom")
            return int(m[1])
        try:
            # Stable ordering by first variable; noun before its new modifiers.
            return " ; ".join(sorted(defs,key=key)+[" AND ".join(sorted(main,key=key))]),"composed"
        except ValueError:return None,"ordering"
    def predict(self,s,mode):
        if mode=="primitive":return self.expanded.predict(s)
        y,r=self.expanded.predict(s)
        if y is not None or r!="uncovered":return y,r
        return self.compose(s)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["fit","predict","control"]);a.add_argument("first");a.add_argument("second");a.add_argument("third",nargs="?");a.add_argument("fourth",nargs="?");args=a.parse_args()
    if args.mode=="fit":
        start=time.perf_counter_ns();m=fit(args.first);P.dump(args.second,m);print(f"fit_ns={time.perf_counter_ns()-start} state_bytes={Path(args.second).stat().st_size}")
    elif args.mode=="predict":
        m=Model(json.loads(Path(args.first).read_text()));data=Path(args.second).read_text().splitlines();pred=[];reasons=collections.Counter();start=time.perf_counter_ns()
        for s in data:
            y,r=m.predict(s,args.fourth);pred.append(y);reasons[r]+=1
        elapsed=time.perf_counter_ns()-start;P.dump(args.third,pred);print(f"queries={len(data)} batch_ns={elapsed} reasons={dict(sorted(reasons.items()))}")
    else:
        f=Path(args.first);f.write_text("A dog saw a cat in the box .\tdog ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , x _ 4 ) AND cat ( x _ 4 ) AND cat . nmod . in ( x _ 4 , x _ 7 )\ttoy\n".replace("\tdog"," \t* box ( x _ 7 ) ; dog").replace(". \t",".\t")+"A dog saw a cat .\tdog ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , x _ 4 ) AND cat ( x _ 4 )\ttoy\n"+"rat\tLAMBDA a . rat ( a )\tprimitive\n")
        m=Model(fit(f))
        assert m.predict("A rat saw a cat .","primitive")[0]=="rat ( x _ 1 ) AND see . agent ( x _ 2 , x _ 1 ) AND see . theme ( x _ 2 , x _ 4 ) AND cat ( x _ 4 )"
        y,r=m.predict("A dog in the box saw a cat .","compose")
        assert r=="composed" and y=="* box ( x _ 4 ) ; dog ( x _ 1 ) AND dog . nmod . in ( x _ 1 , x _ 4 ) AND see . agent ( x _ 5 , x _ 1 ) AND see . theme ( x _ 5 , x _ 7 ) AND cat ( x _ 7 )",(y,r)
        y,r=m.predict("A dog saw a cat in the box in a rat .","compose")
        assert r=="composed" and "box . nmod . in ( x _ 7 , x _ 10 )" in y,(y,r)
        assert m.predict("A dog saw a zebra .","compose")[0] is None
        print("controls=4 PASS")
if __name__=="__main__":main()

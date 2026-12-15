"""Bounded clausal composition and train-derived single-role evidence (COGS)."""
import argparse, collections, importlib.util, json, re, time
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"COGS-composition/compose.py"
spec=importlib.util.spec_from_file_location("compose",p); C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
P=C.P
EVENT=re.compile(r"([A-Za-z][A-Za-z_-]*) \. (agent|theme|recipient|ccomp|xcomp) \( x _ (\d+) , (x _ \d+|[A-Z][a-z]+) \)")
def event_groups(lf):
    d=collections.defaultdict(list)
    for a in C.atoms(lf)[1]:
        m=EVENT.fullmatch(a)
        if m:d[(m[1],int(m[3]))].append((m[2],m[4]))
    return d
def fit(path):
    base=C.fit(path); prefixes=collections.defaultdict(set); singles=collections.defaultdict(set)
    for s,lf,_ in P.rows(path):
        w=s.split();groups=event_groups(lf)
        for (verb,i),roles in groups.items():
            if len(roles)==1 and roles[0][0] in ("agent","theme"):
                singles[verb].add(roles[0][0])
            if i+1>=len(w) or w[i+1].lower()!="that":continue
            if len(roles)!=2 or {r for r,_ in roles}!={"agent","ccomp"}:continue
            start=max([j+1 for j in range(i) if w[j].lower()=="that"]+[0])
            subj=dict(roles)["agent"]; shape=None
            if i-start==1 and subj==w[start]:shape="P"
            elif i-start==2 and subj=="x _ "+str(start+1) and w[start].lower() in base["det"]:shape="N"
            if shape:prefixes[(w[i].lower(),shape)].add(verb)
    model={"base":base,"prefix":[[w,s,sorted(v)] for (w,s),v in sorted(prefixes.items())],
           "single_roles":{k:sorted(v) for k,v in sorted(singles.items())}}
    print(f"prefix_bindings={len(prefixes)} single_role_lemmas={len(singles)} ambiguous_single_roles={sum(len(v)>1 for v in singles.values())}")
    return model
class Model:
    def __init__(self,m):
        self.base=C.Model(m["base"])
        self.prefix={(w,s):v for w,s,v in m["prefix"]}
        self.single=m["single_roles"]
    def clause(self,s):
        w=s.split()
        cuts=[i for i,x in enumerate(w) if x.lower()=="that"]
        if len(w)>128 or len(cuts)>16:return None,"budget"
        if not cuts:return None,"no_clause"
        starts=[0]+[i+1 for i in cuts]
        prefixes=[];defs=[];main=[]
        for start,end in zip(starts,cuts):
            i=end-1;v=w[i].lower() if i>=start else ""
            if i-start==1:
                shape="P";names=self.base.lex.get((w[start].lower(),"P"),[])
                if len(names)!=1:return None,"subject"
                subject=names[0]
            elif i-start==2 and w[start].lower() in self.base.det:
                shape="N";noun=self.base.noun(w[start+1])
                if not noun:return None,"subject"
                subject="x _ "+str(start+1);decl=f"{noun} ( {subject} )"
                if self.base.det[w[start].lower()]:defs.append("* "+decl)
                else:main.append(decl)
            else:return None,"prefix_shape"
            verbs=self.prefix.get((v,shape),[])
            if len(verbs)!=1:return None,"prefix_verb"
            prefixes.append((verbs[0],i,subject))
        offset=starts[-1]
        if offset>=len(w):return None,"missing_clause"
        y,r=self.base.predict(" ".join(w[offset:]),"compose")
        if y is None:return None,"tail_"+r
        groups=event_groups(y)
        if not groups:return None,"tail_root"
        root=min(i for _,i in groups)+offset
        y=C.VAR.sub(lambda m:"x _ "+str(int(m[1])+offset),y)
        td,tm=C.atoms(y)
        for j,(verb,i,subj) in enumerate(prefixes):
            nxt=prefixes[j+1][1] if j+1<len(prefixes) else root
            main.extend([f"{verb} . agent ( x _ {i} , {subj} )",f"{verb} . ccomp ( x _ {i} , x _ {nxt} )"])
        def key(atom):return int(C.VAR.search(atom)[1])
        return " ; ".join(sorted(defs+td,key=key)+[" AND ".join(sorted(main+tm,key=key))]),"clause"
    def predict(self,s,mode):
        y,r=self.base.predict(s,"compose")
        if y is None and r!="ambiguous" and r!="reduced_ambiguous":
            y,r=self.clause(s)
        if mode=="guard" and y is not None:
            for (verb,_),roles in event_groups(y).items():
                if len(roles)==1 and roles[0][0] in ("agent","theme"):
                    if roles[0][0] not in self.single.get(verb,[]):return None,"role_unseen"
        return y,r
def control(path):
    Path(path).write_text(
      "Emma hoped that a dog ran .\thope . agent ( x _ 1 , Emma ) AND hope . ccomp ( x _ 1 , x _ 5 ) AND dog ( x _ 4 ) AND run . agent ( x _ 5 , x _ 4 )\ttoy\n"+
      "A dog ran .\tdog ( x _ 1 ) AND run . agent ( x _ 2 , x _ 1 )\ttoy\n"+
      "A dog hoped that Emma ran .\tdog ( x _ 1 ) AND hope . agent ( x _ 2 , x _ 1 ) AND hope . ccomp ( x _ 2 , x _ 5 ) AND run . agent ( x _ 5 , Emma )\ttoy\n"+
      "Emma ran .\trun . agent ( x _ 1 , Emma )\ttoy\n")
    model=fit(path);m=Model(model)
    y,r=m.predict("Emma hoped that a dog hoped that Emma ran .","clause")
    assert r=="clause" and y=="hope . agent ( x _ 1 , Emma ) AND hope . ccomp ( x _ 1 , x _ 5 ) AND dog ( x _ 4 ) AND hope . agent ( x _ 5 , x _ 4 ) AND hope . ccomp ( x _ 5 , x _ 8 ) AND run . agent ( x _ 8 , Emma )",(y,r)
    s="Emma hoped that "*8+"a dog ran ."
    y,r=m.predict(s,"clause");assert r=="clause" and y.count(" . ccomp ")==8
    assert m.predict("Emma hoped that a zebra ran .","clause")[0] is None
    assert m.predict("Emma hoped that","clause")[0] is None
    assert m.predict("Emma hoped that "*17+"Emma ran .","clause")[0] is None
    model["single_roles"]["run"]=["theme"]
    assert Model(model).predict("Emma ran .","guard")== (None,"role_unseen")
    print("controls=6 PASS")
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["fit","predict","control"]);a.add_argument("first");a.add_argument("second",nargs="?");a.add_argument("third",nargs="?");a.add_argument("fourth",nargs="?");args=a.parse_args()
    if args.mode=="control":control(args.first)
    elif args.mode=="fit":
        t=time.perf_counter_ns();P.dump(args.second,fit(args.first));print(f"fit_ns={time.perf_counter_ns()-t} state_bytes={Path(args.second).stat().st_size}")
    else:
        m=Model(json.loads(Path(args.first).read_text()));data=Path(args.second).read_text().splitlines();pred=[];reasons=collections.Counter();t=time.perf_counter_ns()
        for s in data:
            y,r=m.predict(s,args.fourth);pred.append(y);reasons[r]+=1
        elapsed=time.perf_counter_ns()-t;P.dump(args.third,pred);print(f"queries={len(data)} batch_ns={elapsed} reasons={dict(sorted(reasons.items()))}")
if __name__=="__main__":main()

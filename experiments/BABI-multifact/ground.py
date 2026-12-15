"""Bounded QA2 grounding; gold never enters native executor."""
import argparse,collections,json,re
from pathlib import Path
MOVE=re.compile(r"(\w+) (?:moved|travelled|journeyed|went|went back) to the (\w+)\.")
TAKE=re.compile(r"(\w+) (?:got|grabbed|took|picked up) the (\w+) there\.")
DROP=re.compile(r"(\w+) (?:left|discarded|dropped|put down) the (\w+)(?: there)?\.")
QUERY=re.compile(r"Where is the (\w+)\?")
def rows(path):
    story=0
    for line in Path(path).read_text().splitlines():
        idx,s=line.split(" ",1);idx=int(idx)
        if idx==1:story+=1
        a=s.split("\t");assert len(a) in (1,3)
        yield story,idx,a[0].strip(),a[1].strip() if len(a)==3 else None,[int(x) for x in a[2].split()] if len(a)==3 else []
def frame(s,q):
    if q:
        m=QUERY.fullmatch(s)
        return ("Q",m[1],"-") if m else ("Q","-","-")
    for rx,op in [(MOVE,"M"),(TAKE,"T"),(DROP,"D")]:
        if m:=rx.fullmatch(s):return op,m[1],m[2]
    return None
def fit(path,dest):
    counts=collections.Counter();vocab=[set(),set(),set()]
    for _,_,s,a,_ in rows(path):
        f=frame(s,a is not None)
        if a is not None:continue
        if not f:counts["unsupported"]+=1;continue
        op,x,y=f;counts[op]+=1;vocab[0].add(x);vocab[1 if op=="M" else 2].add(y)
    Path(dest).write_text(json.dumps([sorted(x) for x in vocab],sort_keys=True))
    print("train_statements",dict(counts),"vocabulary_sizes",list(map(len,vocab)))
def export(path,model,dest):
    people,places,items=map(set,json.loads(Path(model).read_text()))
    counts=collections.Counter()
    with open(dest,"w") as out:
        for story,i,s,a,_ in rows(path):
            q=a is not None;f=frame(s,q)
            if f:
                op,x,y=f
                valid=x in items if q else x in people and y in (places if op=="M" else items)
                if valid:
                    print(story,i,op,x,y,file=out);counts[op]+=1;continue
            counts["query_refused" if q else "fact_refused"]+=1
            if q:print(story,i,"Q - -",file=out)
    print("grounded",dict(counts))
def baseline(path,dest):
    # Independent state-update baseline with source line pairs.
    cur=None;out=[]
    for l in Path(path).read_text().splitlines():
        s,i,op,x,y=l.split();s=int(s);i=int(i)
        if s!=cur:cur=s;people={};items={}
        if op=="M":people[x]=(y,i)
        elif op=="T":items[y]=("held",x,i)
        elif op=="D":items[y]=("placed",people.get(x),i)
        else:
            f=items.get(x);result=None
            if f:
                kind,target,source=f
                loc=people.get(target) if kind=="held" else target
                if loc:result=(loc[0],source,loc[1])
            out.append((s,i,*result) if result else (s,i,"-",0,0))
    Path(dest).write_text("".join("\t".join(map(str,r))+"\n" for r in out))
def score(src,native,ref):
    gold=[(s,i,a,p) for s,i,_,a,p in rows(src) if a is not None]
    pred=Path(native).read_text().splitlines();base=Path(ref).read_text().splitlines()
    assert len(gold)==len(pred)==len(base)
    c=collections.Counter()
    for (s,i,a,p),line,b in zip(gold,pred,base):
        assert line==b,(line,b)
        ss,ii,x,e1,e2=line.split();assert (s,i)==(int(ss),int(ii))
        c["paired"]+=1;c["refused" if x=="-" else "exact" if x==a else "wrong"]+=1
        if x!="-":c["support_exact" if {int(e1),int(e2)}==set(p) else "support_mismatch"]+=1
    print("score",dict(c))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["fit","export","baseline","score"]);a.add_argument("args",nargs="*");q=a.parse_args()
    globals()[q.mode](*q.args)

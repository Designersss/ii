"""TRACIE contrastive temporal relationship diagnostic; no MATRES text or labels."""
import collections as C
import hashlib as H
import json
import re
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"entailment"))
import train as sparse

PINS={"tracie_train.txt":"7f8774abf836655bcf83ddd453eb08cba53dfa47b2eba960515d8757cc89d3ec",
      "tracie_test.txt":"63b3c217028a21e05b9d0eabb223671a23532e326f4550765cf6e015bb5d9070"}
SEED="II-TRACIE-20261217-v1"
def sha(b):return H.sha256(b).hexdigest()
def norm(t):return " ".join(sparse.words(t))
def key(t):return sha((SEED+norm(t)).encode())
def load(path):
    raw=path.read_bytes()
    assert sha(raw)==PINS[path.name]
    g={}
    for line in raw.decode().splitlines():
        p=re.fullmatch(r"event: (.*?) story: (.*?)\s*\t\s*answer: (positive|negative)\s*",line)
        assert p
        q,story,y=p.groups()
        m=re.fullmatch(r"(.*?) (starts|ends) (before|after) (.*)",q)
        assert m
        a,b,d,z=m.groups()
        pair=g.setdefault((story,a,b,z),{})
        assert d not in pair
        pair[d]=y
    assert all(set(v)=={"before","after"} and set(v.values())=={"positive","negative"} for v in g.values())
    return [(s,a,b,z,int(v["after"]=="positive")) for (s,a,b,z),v in g.items()]
def align(s,event):
    e=sparse.content(sparse.words(event))
    ranked=[]
    for i,(start,end,t) in enumerate(s):
        w=sparse.content(sparse.words(t))
        ranked.append((len(e&w)/max(1,len(e)),i,start,end))
    ranked.sort(reverse=True)
    score,i,start,end=ranked[0]
    if score<.35 or (len(ranked)>1 and score==ranked[1][0]):return None
    return score,i,start,end
def features(row,mode,story=None):
    s,a,b,z,_=row
    s=s if story is None else story
    f=["bias","boundary:"+b]
    if mode=="prior":return f
    for name,v in (("a",a),("z",z)):
        w=sparse.words(v)
        f += [name+":"+sparse.stem(x) for x in w[:24] if x not in sparse.STOP]
        f += [name+"big:"+x+" "+y for x,y in zip(w[:20],w[1:20])]
    if mode=="lexical":return f
    spans=[]
    for m in re.finditer(r"[^.!?]+(?:[.!?]+|$)",s):
        if m.group().strip():spans.append((m.start(),m.end(),m.group()))
    if not spans:return f
    x,y=align(spans,a),align(spans,z)
    g=["context", "ground:"+str(bool(x))+":"+str(bool(y))]
    for n,hit in (("a",x),("z",y)):
        if hit:
            score,i,l,r=hit
            g += [n+"pos:"+str(min(6,i)),n+"score:"+str(int(5*score))]
            words=sparse.words(s[l:r])
            for cue in ("before","after","then","while","when","until","already","later","first","finally","because","but"):
                if cue in words:g.append(n+"cue:"+cue)
    if x and y:
        d=max(-5,min(5,x[1]-y[1]))
        g += ["order:"+str(d),"boundaryorder:"+b+":"+str(d)]
    return g+f
def stats(pred,rows,threshold=0.):
    accepted=[(p,y) for (p,m),(*_,y) in zip(pred,rows) if m>=threshold]
    correct=sum(p==y for p,y in accepted)
    labels=[]
    for c in (0,1):
        tp=sum(p==y==c for p,y in accepted)
        fp=sum(p==c and y!=c for p,y in accepted)
        fn=sum(y==c for *_,y in rows)-tp
        labels.append(2*tp/max(1,2*tp+fp+fn))
    stories=C.defaultdict(list)
    for (p,m),r in zip(pred,rows):stories[r[0]].append(p==r[-1] and m>=threshold)
    return dict(n=len(rows),accepted=len(accepted),correct=correct,wrong=len(accepted)-correct,
                refused=len(rows)-len(accepted),accuracy=correct/len(rows),
                precision=correct/max(1,len(accepted)),macro_f1=sum(labels)/2,
                story_exact=sum(all(v) for v in stories.values()),stories=len(stories),
                starts_correct=sum(p==y and m>=threshold for (p,m),(_,_,b,_,y) in zip(pred,rows) if b=="starts"),
                starts_n=sum(r[2]=="starts" for r in rows),
                digest=sha(json.dumps([[p,m>=threshold] for p,m in pred],separators=(",",":")).encode()))
def controls():
    r=("Alice packed. Bob arrived later.","Alice packed","starts","Bob arrived",0)
    f=features(r,"context")
    assert "order:-1" in f
    assert "order:-1" not in features(r,"lexical")
    assert "order:1" in features(r,"context","Bob arrived. Alice packed.")
    assert align([(0,3,"cat"),(4,7,"cat")],"cat") is None
    assert stats([(0,.1)],[r],.2)["refused"]==1
    assert stats([(0,.1)],[r])["correct"]==1
def main():
    data,out,trainer=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True)
    controls()
    tr=load(data/"tracie_train.txt")
    ids=sorted({norm(r[0]) for r in tr},key=key)
    calids=set(ids[:max(1,len(ids)//5)])
    fit=[r for r in tr if norm(r[0]) not in calids];cal=[r for r in tr if norm(r[0]) in calids]
    assert set(map(lambda r:norm(r[0]),fit)).isdisjoint(calids)
    result={"controls":6,"fit":len(fit),"cal":len(cal),"fit_stories":len(ids)-len(calids),"cal_stories":len(calids),"manifest":sha(json.dumps(ids).encode()),"models":{}}
    models={}
    majority=C.Counter(r[-1] for r in fit).most_common(1)[0][0]
    for mode in ("prior","lexical","context"):
        p=out/(mode+".bin");w=out/(mode+".weights")
        with p.open("wb") as f:
            for r in fit:sparse.write(f,r[-1],features(r,mode))
        models[mode]=sparse.fit(trainer,p,w,2)
        replay=out/(mode+".replay")
        sparse.fit(trainer,p,replay,2)
        assert w.read_bytes()==replay.read_bytes()
        pred=[sparse.predict(models[mode],features(r,mode)) for r in cal]
        grid=[(t,stats(pred,cal,t)) for t in (0.,.1,.2,.3,.5,.75,1.,1.5,2.)]
        valid=[(t,z) for t,z in grid if z["precision"]>=.75 and z["accepted"]>=20]
        threshold=max(valid,key=lambda k:(k[1]["accepted"],k[1]["precision"],-k[0]))[0] if valid else 1e9
        result["models"][mode]={"weight_sha":sha(w.read_bytes()),"bytes":w.stat().st_size,"replay":True,"threshold":threshold,
                                 "cal":stats(pred,cal),"cal_gated":stats(pred,cal,threshold)}
    test=load(data/"tracie_test.txt")
    assert not {norm(r[0]) for r in test}&set(ids)
    result["test_stories"]=len({norm(r[0]) for r in test})
    result["majority"]=stats([(majority,1.)]*len(test),test)
    preds={}
    for mode,w in models.items():
        pred=[sparse.predict(w,features(r,mode)) for r in test]
        preds[mode]=pred
        m=result["models"][mode]
        m["test"]=stats(pred,test);m["test_gated"]=stats(pred,test,m["threshold"])
    # Context perturbation: cycle over distinct test stories (not exposure to training).
    stories=sorted({r[0] for r in test},key=key);shift={s:stories[(i+1)%len(stories)] for i,s in enumerate(stories)}
    pred=[sparse.predict(models["context"],features(r,"context",shift[r[0]])) for r in test]
    result["context_swapped"]=stats(pred,test)
    groups=C.defaultdict(list)
    for i,r in enumerate(test):groups[r[0]].append(i)
    delta=np.array([int(p[0]==r[-1])-int(q[0]==r[-1]) for r,p,q in zip(test,preds["context"],preds["lexical"])])
    sums=np.array([delta[g].sum() for g in groups.values()]);counts=np.array([len(g) for g in groups.values()])
    rng=np.random.default_rng(20261217);sample=rng.integers(len(groups),size=(1000,len(groups)))
    diff=sums[sample].sum(1)/counts[sample].sum(1)
    result["paired_context_minus_lexical"]={"delta":float(delta.mean()),"ci95":np.percentile(diff,[2.5,97.5]).tolist()}
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()

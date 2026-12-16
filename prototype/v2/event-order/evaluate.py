"""Token-level answer selection with a sparse baseline and temporal graph features."""
import collections, hashlib, json, math, sys
from pathlib import Path
import numpy as np
import spacy
from graph import graph,paths,verify,anchor,EVENT_POS
from prepare import cue,docid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"entailment"))
import train as sparse
THRESHOLDS=(-2.,-1.5,-1.,-.5,0.,.5,1.,1.5,2.)
def load(w,k):return json.loads((w/(k+".json")).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def span(t):return t.idx,t.idx+len(t.text)
def bin_dist(n):return str(max(-5,min(5,n))) if abs(n)<6 else ("far+" if n>0 else "far-")
def base(t,q,direction,a):
    lemmas={x.lemma_ for x in q if not x.is_stop and not x.is_punct}
    pre=["bias","cue:"+direction,"pos:"+t.pos_,"dep:"+t.dep_,"tag:"+t.tag_,
         "lemma:"+t.lemma_,"cuepos:"+direction+":"+t.pos_,"questmatch:"+str(t.lemma_ in lemmas),
         "head:"+t.head.lemma_,"headpos:"+t.head.pos_,"eventpos:"+str(t.pos_ in EVENT_POS)]
    for k in (-2,-1,1,2):
        j=t.i+k
        if 0<=j<len(t.doc):
            v=t.doc[j]
            pre += ["near:"+str(k)+":"+v.lemma_,"nearpos:"+str(k)+":"+v.pos_]
    pre.extend(["child:"+x.dep_+":"+x.lemma_ for x in t.children])
    if a is None:pre.append("anchor:none")
    else:
        pos=bin_dist(t.i-a)
        pre += ["distance:"+pos,"directiondist:"+direction+":"+pos,"anchorlemma:"+t.doc[a].lemma_,
                "anchorself:"+str(t.i==a),"same_sent:"+str(t.sent.start==t.doc[a].sent.start)]
    pre+=["q:"+x.lemma_ for x in q if not x.is_punct]
    pre+=["qpos:"+direction+":"+x.lemma_+":"+t.pos_ for x in q if not x.is_stop and not x.is_punct]
    return pre

def features(nlp,rows):
    for pid,text,questions in rows:
        if not questions:continue
        d=nlp(text);edges=graph(d)
        candidates=[t for t in d if not t.is_space and not t.is_punct]
        for question,q in zip(questions,nlp.pipe(questions,batch_size=32)):
            direction=cue(question);rev=direction=="before";a=anchor(d,q)
            ps=paths(edges,a,rev) if a is not None else {}
            opposite=paths(edges,a,not rev) if a is not None else {}
            for target,steps in ps.items():assert verify(d,edges,a,target,rev,steps)
            positions=[span(t) for t in candidates]
            assert all(text[i:j]==t.text for (i,j),t in zip(positions,candidates))
            b=[];g=[]
            for t in candidates:
                f=base(t,q,direction,a)
                rel="forward" if t.i in ps else "opposite" if t.i in opposite else "unknown"
                length=len(ps.get(t.i,opposite.get(t.i,())))
                # Prefix graph features so the 128-feature cap never silently removes them.
                gf=["graph:"+rel,"graph_len:"+str(min(4,length)),
                    "gpos:"+rel+":"+t.pos_,"gedge:"+str(bool(edges)),
                    "ganchor:"+str(a is not None)]+f
                b.append(f);g.append(gf)
            yield {"doc":docid(pid),"id":pid,"question":question,"gold":set(map(tuple,questions[question])),
                   "positions":positions,"b":b,"g":g,"anchor":a is not None,"edges":len(edges),
                   "direct":{span(d[t]) for t,s in ps.items() if len(s)==1},
                   "closure":{span(d[t]) for t in ps},
                   "order":{span(t) for t in candidates if a is not None and t.pos_ in EVENT_POS and ((t.i<a) if rev else (t.i>a))},
                   "chains":sum(len(s)>1 for s in ps.values())}
def score(pred,gold,refused=False):
    if refused:return (0.,0)
    if not pred and not gold:return (1.,1)
    return (2*len(pred&gold)/(len(pred)+len(gold)),int(pred==gold))
def prediction(row,mode,w,t):
    if mode in ("direct","closure","order"):
        p=row[mode];return p,not p
    values=w
    assert len(values)==len(row["positions"])
    return {s for s,v in zip(row["positions"],values) if v>=t},False
def logits(w,rows,mode):
    return [np.asarray([sparse.logits(w,f) for f in r[mode]],dtype=np.float32).reshape(-1,2) @ np.asarray([-1,1],np.float32) for r in rows]
def select(rows,z,mode):
    grid=[]
    for t in THRESHOLDS:
        a=[score(*[prediction(r,mode,v,t)[0],r["gold"]]) for r,v in zip(rows,z)]
        grid.append({"threshold":t,"f1":float(np.mean([x[0] for x in a])),"exact":sum(x[1] for x in a)})
    return max(grid,key=lambda x:(x["f1"],x["exact"],x["threshold"])),grid

def metrics(rows,mode,z=None,t=0.):
    records=[];correct=refused=wrong=empty=hits=goldn=0;f1=[]
    for i,r in enumerate(rows):
        p,abstain=prediction(r,mode,z[i] if z is not None else None,t)
        s,e=score(p,r["gold"],abstain)
        correct+=e;refused+=abstain;wrong+=not e and not abstain;empty+=not p and not abstain
        hits+=len(p&r["gold"]);goldn+=len(r["gold"]);f1.append(s)
        records.append([r["id"],r["question"],sorted(p),abstain])
    return {"n":len(rows),"macro_f1":float(np.mean(f1)),"exact":correct,"wrong":wrong,"refused":refused,
            "empty_prediction":empty,"answer_span_recall":hits/max(1,goldn),
            "digest":sha(json.dumps(records,separators=(",",":")).encode())},np.array(f1)

def controls(nlp):
    d=nlp("Alice ate before Bob left.")
    e=graph(d);i=next(t.i for t in d if t.lemma_=="eat");j=next(t.i for t in d if t.lemma_=="leave")
    p=paths(e,i);assert j in p and verify(d,e,i,j,False,p[j])
    assert i in paths(e,j,True) and not verify(d,e,j,i,False,p[j])
    d=nlp("After Alice ate, Bob left.")
    e=graph(d);i=next(t.i for t in d if t.lemma_=="eat");j=next(t.i for t in d if t.lemma_=="leave")
    assert j in paths(e,i) and verify(d,e,i,j,False,paths(e,i)[j])
    assert paths([(0,1,3),(1,2,4)],0)[2]==(0,1)
    assert paths([(0,1,3),(1,0,4)],0)=={}
    assert anchor(nlp("Alice left. Bob left."),nlp("What happened before Bob left?")) is None
    assert not graph(nlp("Alice left. Bob arrived."))
def main():
    w,trainer=map(Path,sys.argv[1:]);nlp=spacy.load("en_core_web_sm",exclude=["ner"])
    assert spacy.__version__=="3.8.21" and nlp.meta["version"]=="3.8.0"
    controls(nlp)
    weights={};train_count=collections.Counter()
    with (w/"b.bin").open("wb") as fb,(w/"g.bin").open("wb") as fg:
        for r in features(nlp,load(w,"fit")):
            for i,s in enumerate(r["positions"]):
                y=int(s in r["gold"]);train_count[y]+=1
                sparse.write(fb,y,r["b"][i]);sparse.write(fg,y,r["g"][i])
    for m in ("b","g"):weights[m]=sparse.fit(trainer,w/(m+".bin"),w/(m+".weights"),2)
    cal=list(features(nlp,load(w,"cal")));choices={}
    for m in ("b","g"):
        value,grid=select(cal,logits(weights[m],cal,m),m);choices[m]={"selected":value,"grid":grid}
    (w/"selection.json").write_text(json.dumps(choices,indent=2)+"\n")
    print("selection",[(m,c["selected"]) for m,c in choices.items()],flush=True)
    # No dev question or answer used to train or choose thresholds.
    dev=list(features(nlp,load(w,"dev")));result={"controls":7,"train_rows":dict(train_count),"selection":choices,
        "coverage":{"anchor":sum(r["anchor"] for r in dev),"nonempty_edge_graph":sum(r["edges"]>0 for r in dev),
                    "direct_nonempty":sum(bool(r["direct"]) for r in dev),"closure_nonempty":sum(bool(r["closure"]) for r in dev),
                    "multi_step_questions":sum(r["chains"]>0 for r in dev),"gold_spans":sum(len(r["gold"]) for r in dev),
                    "candidate_gold":sum(len(set(r["positions"])&r["gold"]) for r in dev)},
        "weights":{m:sha((w/(m+".weights")).read_bytes()) for m in ("b","g")},"metrics":{}}
    fs={}
    for m in ("order","direct","closure","b","g"):
        val=logits(weights[m],dev,m) if m in weights else None
        threshold=choices[m]["selected"]["threshold"] if m in choices else 0.
        met,fs[m]=metrics(dev,m,val,threshold)
        result["metrics"][m]=met
    # Paired document bootstrap (questions within one document are correlated).
    rng=np.random.default_rng(20261216)
    grouped=collections.defaultdict(list)
    for i,r in enumerate(dev):grouped[r["doc"]].append(i)
    groups=list(grouped.values())
    sums=np.array([sum((fs["g"]-fs["b"])[i] for i in g) for g in groups]);counts=np.array(list(map(len,groups)))
    sample=rng.integers(len(groups),size=(1000,len(groups)))
    diff=sums[sample].sum(1)/counts[sample].sum(1)
    result["paired_f1"]={"graph_minus_base":float(np.mean(fs["g"]-fs["b"])),"doc_bootstrap_95":np.percentile(diff,[2.5,97.5]).tolist(),"documents":len(groups)}
    (w/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print("result",result["coverage"],result["metrics"],result["paired_f1"],flush=True)
if __name__=="__main__":main()

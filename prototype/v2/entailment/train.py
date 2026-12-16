"""Small learned text relation model, no pretrained weights. Research-only."""
import collections,hashlib,json,math,re,struct,subprocess,sys,time
from pathlib import Path
import numpy as np
H=32768
NEG={"not","no","never","none","nothing","neither","without","cannot","n't"}
STOP=set("a an the of to in on at for and or with is are was were be been being has have had do does did this that these those it its as by from".split())
def words(x):return re.findall(r"\w+(?:'\w+)?",x.lower())[:512]
def stem(w):
    if len(w)>5 and w.endswith("ing"):return w[:-3]
    if len(w)>4 and w.endswith("ed"):return w[:-2]
    if len(w)>3 and w.endswith("s"):return w[:-1]
    return w
def hashf(x):return int.from_bytes(hashlib.blake2s(x.encode(),digest_size=4).digest(),"little")%H
def encode(fs):
    # Ordered caps keep small relation features before lexical expansions.
    return list(dict.fromkeys(hashf(x) for x in fs))[:128]
def qfeatures(q):
    ws=words(q)
    return ["bias","qlen:"+str(min(10,len(ws)//3))]+["q:"+w for w in ws[:40]]+["qb:"+a+" "+b for a,b in zip(ws[:40],ws[1:40])]+["qfirst:"+str(i)+":"+w for i,w in enumerate(ws[:3])]
def content(ws):return {stem(w) for w in ws if w not in STOP}
def sentence_candidates(p,q):
    # Exact original source offsets. Split only punctuation followed by whitespace.
    xs=[];last=0
    for m in re.finditer(r"[.!?](?:\s+|$)",p):
        end=m.start()+1
        if p[last:end].strip():xs.append((last,end,p[last:end]))
        last=m.end()
    if p[last:].strip():xs.append((last,len(p),p[last:]))
    if not xs:xs=[(0,len(p),p)]
    qt=content(words(q))
    def score(x):
        ws=words(x[2]);pt=content(ws)
        return len(qt&pt)/max(1,len(qt))-.05*len(pt)/max(1,len(qt)+len(pt))
    return sorted(xs,key=lambda x:(-score(x),x[0]))[:2]
def pairfeatures(p,q):
    pw=words(p);qw=words(q);ps=content(pw);qs=content(qw);common=ps&qs
    pn={x for x in pw if x.isdigit()};qn={x for x in qw if x.isdigit()}
    pneg=any(x in NEG or x.endswith("n't") for x in pw);qneg=any(x in NEG or x.endswith("n't") for x in qw)
    pb=set(zip(pw,pw[1:]));qb=set(zip(qw,qw[1:]))
    f=["pair:bias","overlap:"+str(int(10*len(common)/max(1,len(qs)))),"precision:"+str(int(10*len(common)/max(1,len(ps)))),
       "bigram:"+str(min(8,len(pb&qb))),"missing:"+str(min(10,len(qs-ps))),"neg:"+str(pneg)+":"+str(qneg),
       "num:"+str(bool(pn))+":"+str(bool(qn))+":"+str(bool(qn-pn)),"length:"+str(min(10,len(pw)//5))+":"+str(min(10,len(qw)//5)),
       "subset:"+str(qs<=ps),"same:"+str(pw==qw)]
    f+=qfeatures(q)
    f+=["match:"+w for w in sorted(common)[:25]]+["missing:"+w for w in sorted(qs-ps)[:25]]
    # Local lexical alignment including nearby context around shared anchors.
    for i,w in enumerate(qw[:24]):
        if stem(w) not in common:continue
        j=next((k for k,t in enumerate(pw) if stem(t)==stem(w)),None)
        if j is None:continue
        for d in (-1,1):
            if 0<=i+d<len(qw) and 0<=j+d<len(pw):
                f.append("near:"+str(d)+":"+pw[j+d]+":"+qw[i+d])
    f+=["p:"+w for w in pw[:35]]
    return f
def write(f,y,fs):
    a=encode(fs);assert 0<len(a)<=128
    f.write(struct.pack("<HH",y,len(a))+struct.pack("<"+"H"*len(a),*a))
def logits(w,fs):
    a=encode(fs);return w[a].sum(0)/math.sqrt(len(a))
def predict(w,fs):
    z=logits(w,fs);idx=int(z.argmax());return idx,float(z[idx]-max(z[i] for i in range(len(z)) if i!=idx))
def fit(trainer,path,w,c):
    subprocess.run([str(trainer),str(path),str(c),str(w),"6"],check=True)
    return np.fromfile(w,dtype="<f4").reshape(H,c)
def bool_features(p,q,nli,mode):
    if mode=="question":return qfeatures(q),[]
    ss=sentence_candidates(p,q)
    base=pairfeatures(ss[0][2],q)
    base=["bool:bias"]+base[:100]
    if mode=="transfer":
        # Scores are learned hypotheses, not truth. Raw question is not a declarative proposition.
        fs=[]
        for i,(_,_,text) in enumerate(ss):
            z=logits(nli,pairfeatures(text,q))
            for k,val in enumerate(z):fs.append("nli:"+str(i)+":"+str(k)+":"+str(max(-8,min(8,int(float(val)*2)))))
            fs.append("nliarg:"+str(i)+":"+str(int(z.argmax())))
        base=fs+base
    return base,ss
def load(w,name):return json.loads((w/(name+".json")).read_text())
def stat(rows,ws,nli,mode,th=0.,swap=False):
    n=len(rows);ct=collections.Counter();records=[]
    for i,(_,p,q,y) in enumerate(rows):
        if swap:p=rows[(i+1)%n][1]
        f,ss=bool_features(p,q,nli,mode);pred,margin=predict(ws,f)
        accept=margin>=th;ct["n"]+=1;ct["accepted"]+=accept;ct["correct"]+=accept and pred==int(y)
        ct["wrong"]+=accept and pred!=int(y);ct["refused"]+=not accept
        for a,b,t in ss:assert p[a:b]==t
        records.append([pred,margin,accept,[[a,b] for a,b,_ in ss]])
    return dict(ct),records
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
    w=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True)
    trainer=w/"fit";t=time.perf_counter()
    # Train NLI both full and hypothesis-only; no validation inputs in training.
    sn=load(w,"snli-fit");models={}
    for mode in ("nli-question","nli-pair"):
        path=out/(mode+".bin")
        with path.open("wb") as f:
            for _,p,q,y in sn:write(f,y,qfeatures(q) if mode=="nli-question" else pairfeatures(p,q))
        models[mode]=fit(trainer,path,out/(mode+".weights"),3)
    del sn
    nli=models["nli-pair"]
    nval=load(w,"snli-val");nr={}
    for mode,m in models.items():
        pred=[predict(m,qfeatures(q) if mode=="nli-question" else pairfeatures(p,q))[0] for _,p,q,y in nval]
        confusion=[[sum(int(y)==i and a==j for (_,p,q,y),a in zip(nval,pred)) for j in range(3)] for i in range(3)]
        nr[mode]={"n":len(nval),"correct":sum(a==y for (_,p,q,y),a in zip(nval,pred)),"confusion":confusion}
    bf=load(w,"bool-fit");cal=load(w,"bool-cal");modes=("question","pair","transfer");selection={}
    for mode in modes:
        path=out/(mode+".bin")
        with path.open("wb") as f:
            for _,p,q,y in bf:write(f,int(y),bool_features(p,q,nli,mode)[0])
        m=fit(trainer,path,out/(mode+".weights"),2);models[mode]=m
        c,records=stat(cal,m,nli,mode)
        grid=[]
        for th in (0.,.25,.5,.75,1.,1.5,2.,2.5,3.,4.):
            a=sum(r[1]>=th for r in records);b=sum(r[1]>=th and r[0]==int(y) for r,(_,p,q,y) in zip(records,cal))
            grid.append(dict(threshold=th,accepted=a,correct=b))
        eligible=[r for r in grid if r["accepted"]>=30 and r["correct"]/r["accepted"]>=.75]
        gate=max(eligible,key=lambda r:(r["accepted"],-r["threshold"])) if eligible else None
        selection[mode]={"cal":c,"gate":gate,"grid":grid}
    (out/"selection.json").write_text(json.dumps(selection,indent=2)+"\n")
    print("FROZEN",json.dumps({"nli":nr,"selection":selection}),flush=True)
    # No holdout selection. All model variants reported.
    hold=load(w,"bool-hold");hr={}
    for mode in modes:
        a,records=stat(hold,models[mode],nli,mode)
        swapped,sr=stat(hold,models[mode],nli,mode,swap=True)
        g=selection[mode]["gate"];gated=stat(hold,models[mode],nli,mode,g["threshold"])[0] if g else None
        hr[mode]={"all":a,"gate":gated,"shuffled_passage":swapped,"changed_prediction":sum(x[0]!=y[0] for x,y in zip(records,sr)),"record_digest":digest(json.dumps(records,separators=(",",":")).encode())}
    # Basic representation controls, no semantic correctness assertion.
    assert encode(pairfeatures("A cat is asleep.","Is the cat asleep?"))==encode(pairfeatures("A cat is asleep.","Is the cat asleep?"))
    assert encode(pairfeatures("A cat is asleep.","Is the cat asleep?"))!=encode(pairfeatures("A cat is not asleep.","Is the cat asleep?"))
    assert encode(pairfeatures("A cat is asleep.","Is the cat asleep?"))!=encode(pairfeatures("A dog is running.","Is the cat asleep?"))
    assert sentence_candidates("One. Two cats.","cats")[0][2]=="Two cats."
    result={"nli":nr,"selection":selection,"holdout":hr,"majority":{"cal":sum(y for _,p,q,y in cal),"hold":sum(y for _,p,q,y in hold)},"weights":{k:{"sha256":digest((out/(k+".weights")).read_bytes()),"bytes":(out/(k+".weights")).stat().st_size} for k in models},"controls":4,"wall_s":time.perf_counter()-t}
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n");print("RESULT",json.dumps({k:v for k,v in result.items() if k!="selection"}),flush=True)
if __name__=="__main__":main()

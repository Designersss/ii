"""Research-only local process supervision for frozen register candidates."""
import hashlib,json,math,re,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"multistep"))
import learn as l
s=l.s
PIN="2df6e722cdbaaa37efcbfb280f5c9a15be29a6ec18f618ef936fe63cc6d07c69"
SEED="20261216-stepcheck-v1"
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def norm(q):return " ".join(s.words(q))
def years(x):return set(re.findall(r"\b(?:19|20)\d{2}\b",x))
def unit(raw,label):
    # Only explicit local labels. Unknown does not imply dimensionless.
    t=label.lower()
    if raw.endswith("%") or re.search(r"\b(?:percent|percentage)\b",t) or "%" in t:return "ratio"
    if re.search(r"\b(?:usd|dollars?)\b",t) or "$" in t:return "USD"
    if re.search(r"\b(?:eur|euros?)\b",t) or "€" in t:return "EUR"
    if re.search(r"\b(?:gbp|pounds sterling)\b",t) or "£" in t:return "GBP"
    if re.search(r"\b(?:employees|people|headcount)\b",t):return "people"
    if re.search(r"\bshares\b",t):return "shares"
    return None
def scale(label):
    a=set(re.findall(r"\b(thousand|million|billion)s?\b",label.lower()))
    return next(iter(a)) if len(a)==1 else None
def dim(u):return None if u is None else () if u=="ratio" else ((u,1),)
def combine(a,b,op):
    if op in ("add","subtract","greater"):
        conflict=a is not None and b is not None and a!=b
        return (a if a==b and op!="greater" else None),conflict
    if a is None or b is None:return None,False
    d=dict(a)
    for k,v in b:d[k]=d.get(k,0)+v*(1 if op=="multiply" else -1)
    return tuple(sorted((k,v) for k,v in d.items() if v)),False
def leaf(c):
    value,loc,start,end,raw,ctx,parts,sim=c
    label=parts[0] if loc[0]=="table" else raw
    return (value,dim(unit(raw,label)),scale(label),years(parts[1] if loc[0]=="table" else ctx),s.terms(ctx),{loc[:2]},False)
def literal(v):return (v,(),None,set(),set(),set(),False)
def vector(row,p,cs):
    q=row["qa"]["question"];qt=s.terms(q);qy=years(q)
    leaves=list(map(leaf,cs));regs=[];features=[];violations=[]
    def get(t):return leaves[int(t[1:])] if t.startswith("v") else literal(l.CONST[t[1:]]) if t.startswith("c") else regs[int(t[1:])]
    for k,(op,a,b) in enumerate(p):
        x,y=get(a),get(b);d,conf=combine(x[1],y[1],op)
        scconf=op in ("add","subtract","greater") and x[2] is not None and y[2] is not None and x[2]!=y[2]
        val=s.expected(s.OPS.index(op),x[0],y[0])
        ct=x[4]|y[4];period=x[3]|y[3]
        f=[1.,k/6,len(p)/6,len(cs)/6]+[float(op==o) for o in s.OPS[1:]]
        f += [float(a.startswith("r")),float(b.startswith("r")),float(a.startswith("c")),float(b.startswith("c")),
            float(x[1] is not None),float(y[1] is not None),float(conf),float(scconf),
            float(bool(x[3]&y[3])),float(bool(qy)),len(qy&period)/max(1,len(qy)),
            len(qt&ct)/max(1,len(qt)),len(qt&x[4])/max(1,len(qt)),len(qt&y[4])/max(1,len(qt)),
            float(bool(x[5]&y[5])),float(bool(x[6] or y[6])),
            float(x[0]==y[0]),float(x[0]>y[0]),float(val==0),
            min(1.,math.log10(float(abs(val))+1)/12),
            float("percent" in qt or "percentage" in qt),
            float(bool(qt&{"change","increase","decrease","difference"})),
            float(bool(qt&{"total","sum","combined"})),
            float(bool(qt&{"ratio","average","per"})),
            float(qy and not qy&period or False)]
        bad=conf or scconf or x[6] or y[6];violations.append(bool(bad))
        regs.append((val,d,x[2] if op in ("add","subtract") and x[2]==y[2] else None,period,ct,x[5]|y[5],bad))
        features.append(f)
    return np.array(features,dtype=np.float64),violations,[r[0] for r in regs]
def labels(row,p,cs):
    gold=l.parse(row["qa"]["program"])
    if gold is None:return None
    gp,gv=gold;ok=[];gsrc=row["qa"]["gold_inds"]
    def token(t,vals):return ("value",vals[int(t[1:])]) if t.startswith("v") else (t[0],t[1:])
    for k,(op,a,b) in enumerate(p):
        good=k<len(gp) and op==gp[k][0]
        if good:
            for t,g in zip((a,b),gp[k][1:]):
                good=good and token(t,[c[0] for c in cs])==token(g,gv)
                if t.startswith("r"):good=good and ok[int(t[1:])]
                if t.startswith("v"):
                    loc=cs[int(t[1:])][1]
                    good=good and loc[0]+"_"+str(loc[1]) in gsrc
        ok.append(bool(good))
    return ok
def fit(X,y,balanced=False):
    X=np.asarray(X);y=np.asarray(y,dtype=float);w=np.zeros(X.shape[1])
    weights=np.where(y==1,len(y)/(2*y.sum()),len(y)/(2*(len(y)-y.sum()))) if balanced else np.ones(len(y))
    # Deterministic full-batch logistic, L2 regularized.
    for _ in range(600):
        z=np.clip(X@w,-30,30);pr=1/(1+np.exp(-z))
        w-=.3*(X.T@(weights*(pr-y))/len(y)+.002*np.r_[0.,w[1:]])
    return w
def probability(f,w):return 1/(1+np.exp(-np.clip(f@w,-30,30)))
def gather(rows,model,pair,binary,annotated):
    allp=[];commands=[]
    for row,g in rows:
        # Only question and report passed to the frozen predictor.
        raw={**row,"qa":{"question":row["qa"]["question"]}}
        ps=l.predict(raw,model,pair,"beam");allp.append(ps);commands.extend(x[3] for x in ps)
    inp="\n".join(commands)+"\nexit\n"
    trace=subprocess.check_output([str(binary)],input=inp,text=True)
    lines=iter(trace.splitlines());out=[];sourcechecks=0;stepchecks=0
    for (row,g),ps in zip(rows,allp):
        group=[]
        for score,p,cs,cmd in ps:
            line=next(lines)
            if not line.startswith("bound_result\t"):continue
            for value,loc,start,end,raw,*_ in cs:
                source=row["table"][loc[1]][loc[2]] if loc[0]=="table" else (row["pre_text"]+row["post_text"])[loc[1]]
                assert source[start:end]==raw and s.num(raw)==value;sourcechecks+=1
            f,bad,vs=vector(row,p,cs)
            trace_values=line.split("\t")[1:]
            nodes=cmd.split()[2:]
            assert len(nodes)==3*len(trace_values)
            actual=[v for i,v in enumerate(trace_values) if nodes[3*i]!="literal"]
            assert len(actual)==len(vs)
            for v,observed in zip(vs,actual):
                assert (str(v).lower()==observed if isinstance(v,bool) else v==Fraction(observed))
                stepchecks+=1
            v=vs[-1]
            gold=g.get("exe_ans",g.get("answer"));numeric=isinstance(gold,(int,float)) and not isinstance(gold,bool)
            if not annotated and numeric and g.get("scale")=="percent":gold=gold/100
            correct=s.match(v,gold) if annotated or numeric else False
            lab=labels(row,p,cs) if annotated else None
            group.append(dict(score=score,f=f,bad=any(bad),correct=correct,labels=lab,value=str(v),p=p))
        out.append(group)
    assert next(lines,None) is None
    return out,dict(executions=len(commands),sources=sourcechecks,steps=stepchecks,trace=hashlib.sha256(trace.encode()).hexdigest())
def choose(group,w,mode,alpha=1.):
    if not group:return None
    if mode=="baseline":return group[0]
    def rank(x):
        pr=probability(x["f"],w)
        return x["score"]+alpha*math.log(max(1e-8,float(pr.min())))
    return max(group,key=rank)
def metrics(groups,rows,w,mode,alpha=1.,threshold=0.):
    accepted=correct=wrong=unscored=0;numeric=sum(isinstance(g.get("answer"),(float,int)) and not isinstance(g.get("answer"),bool) for _,g in rows)
    numeric_correct=numeric_accepted=0
    for group,(r,g) in zip(groups,rows):
        x=choose(group,w,mode,alpha)
        if x is None:continue
        if mode=="selective" and (x["bad"] or probability(x["f"],w).min()<threshold):continue
        accepted+=1;correct+=x["correct"]
        isnum=isinstance(g.get("answer"),(float,int)) and not isinstance(g.get("answer"),bool)
        numeric_correct+=isnum and x["correct"];numeric_accepted+=isnum
        unscored+=("exe_ans" not in g and not isnum)
    return dict(n=len(rows),accepted=accepted,correct=correct,wrong_or_unscored=accepted-correct,refused=len(rows)-accepted,numeric=numeric,numeric_accepted=numeric_accepted,numeric_correct=numeric_correct,unscored_accepted=unscored)
def diagnostics(groups):
    nonempty=[g for g in groups if g]
    return dict(candidate_questions=len(nonempty),oracle_correct=sum(any(x["correct"] for x in g) for g in nonempty),
        first_correct=sum(g[0]["correct"] for g in nonempty),
        first_unit_warning=sum(g[0]["bad"] for g in nonempty),
        first_correct_unit_warning=sum(g[0]["bad"] and g[0]["correct"] for g in nonempty),
        candidate_unit_warnings=sum(x["bad"] for g in nonempty for x in g))
def controls():
    assert combine(dim("USD"),dim("EUR"),"add")[1]
    assert not combine(dim("USD"),None,"subtract")[1]
    assert combine(dim("USD"),dim("USD"),"divide")== ((),False)
    assert combine(dim("USD"),dim("people"),"divide")[0]==(("USD",1),("people",-1))
    assert combine(dim("USD"),(), "multiply")== (dim("USD"),False)
    assert unit("3%","revenue")=="ratio" and unit("3","revenue") is None
    assert scale("in millions")=="million" and scale("million or thousand") is None
    assert years("2019 versus 2020")=={"2019","2020"}
    c=lambda v,label,col:(Fraction(v),("table",1,col),0,len(str(v)),str(v),label,(label,"2020"),.1)
    f,bad,vs=vector({"qa":{"question":"total in dollars 2020"}},(("add","v0","v1"),("multiply","r0","c2")),[c(3,"USD",1),c(4,"EUR",2)])
    assert bad==[True,True] and vs==[7,14]
    f,bad,vs=vector({"qa":{"question":"change in USD"}},(("subtract","v0","v1"),("divide","r0","v1")),[c(8,"USD",1),c(4,"USD",2)])
    assert bad==[False,False] and vs==[4,1]
    return 10
def main():
    root,old,work,out=map(Path,sys.argv[1:5]);out.mkdir(exist_ok=True)
    model=l.load(work);a=np.fromfile(old/"pair.weights",dtype="<f4").reshape(s.H,2);pair=a[:,1]-a[:,0]
    train=s.read(root,"train");cal=[r for r in train if s.cal(r)]
    fitrows=[(r,r["qa"]) for r in cal if int(digest(SEED+r["filename"])[:8],16)%3!=0]
    valrows=[(r,r["qa"]) for r in cal if int(digest(SEED+r["filename"])[:8],16)%3==0]
    assert not {r["filename"] for r,g in fitrows}&{r["filename"] for r,g in valrows}
    fg,fc=gather(fitrows,model,pair,work/"rational",True);vg,vc=gather(valrows,model,pair,work/"rational",True)
    X=[];y=[]
    for group in fg:
        for x in group:
            if x["labels"] is not None:X.extend(x["f"]);y.extend(x["labels"])
    balanced="--initial" not in sys.argv
    w=fit(X,y,balanced);assert np.array_equal(w,fit(X,y,balanced))
    np.save(out/"verifier.npy",w)
    valsteps=[(float(pr),lab) for group in vg for x in group if x["labels"] is not None for pr,lab in zip(probability(x["f"],w),x["labels"])]
    options=[]
    for alpha in (0.,.5,1.,2.,4.):
        m=metrics(vg,valrows,w,"rerank",alpha);options.append((m["correct"],-alpha))
    alpha=-max(options)[1]
    gates=[]
    for th in (.1,.2,.3,.4,.5,.6,.7,.8,.9):
        m=metrics(vg,valrows,w,"selective",alpha,th)
        if m["accepted"]>=20 and m["correct"]/m["accepted"]>=.75:gates.append((m["accepted"],th))
    gate=max(gates)[1] if gates else None
    # Freeze all choices before opening new external questions.
    selection=dict(balanced=balanced,alpha=alpha,gate=gate,fit_questions=len(fitrows),cal_questions=len(valrows),step_examples=len(y),positive=sum(y),step_cal_examples=len(valsteps),step_cal_positive=sum(lab for pr,lab in valsteps),step_cal_accuracy=sum((pr>=.5)==lab for pr,lab in valsteps),step_cal_tp=sum(pr>=.5 and lab for pr,lab in valsteps),step_cal_fp=sum(pr>=.5 and not lab for pr,lab in valsteps),step_cal_auc=sum((p>n)+.5*(p==n) for p,l in valsteps if l for n,k in valsteps if not k)/(sum(l for p,l in valsteps)*sum(not l for p,l in valsteps)),fit_checks=fc,cal_checks=vc,validation={m:metrics(vg,valrows,w,m,alpha) for m in ("baseline","rerank")},controls=controls(),diagnostic=diagnostics(vg))
    (out/"selection.json").write_text(json.dumps(selection,indent=2)+"\n")
    print("FROZEN",json.dumps(selection),flush=True)
    b=(out/"tatqa-train.json").read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
    seen={norm(r["qa"]["question"]) for r in train+s.read(root,"dev")+l.j.read(root,"test")}
    seen.update(norm(r["qa"]["question"]) for r,g in l.external(work/"tatqa-dev.json"))
    fresh=[]
    for r in json.loads(b):
        for g in r["questions"]:
            q=g["question"]
            if norm(q) not in seen:
                fresh.append(({"id":g["uid"],"table":r["table"]["table"],"pre_text":[p["text"] for p in r["paragraphs"]],"post_text":[],"qa":{"question":q}},g))
    offset=400 if balanced else 0
    fresh=sorted(fresh,key=lambda z:digest(SEED+z[0]["id"]))[offset:offset+400]
    assert len(fresh)==400
    eg,ec=gather(fresh,model,pair,work/"rational",False)
    eg2,ec2=gather(fresh,model,pair,work/"rational-ubsan",False)
    assert ec==ec2
    assert diagnostics(eg)==diagnostics(eg2)
    result=dict(selection=selection,external_checks=ec,external_uid_digest=digest("\n".join(r["id"] for r,g in fresh)),external={m:metrics(eg,fresh,w,m,alpha) for m in ("baseline","rerank")},external_diagnostic=diagnostics(eg),external_gate=metrics(eg,fresh,w,"selective",alpha,gate) if gate is not None else None,weight_sha256=hashlib.sha256((out/"verifier.npy").read_bytes()).hexdigest())
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()

"""Bounded local evidence retrieval interleaved with register execution; research only."""
import collections,hashlib,json,math,re,sys,time
from pathlib import Path
from fractions import Fraction
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"multistep"))
import learn as l
s=l.s;j=l.j
SEED="20261216-stepcheck-v1"
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def norm(q):return " ".join(s.words(q))
def execute(op,x,y):
    if isinstance(x,bool) or isinstance(y,bool) or (op=="divide" and not y):return None
    v=s.expected(s.OPS.index(op),x,y)
    if not isinstance(v,bool) and (abs(v.numerator)>10**12 or v.denominator>10**12):return None
    return v
def select(row,model,pair,mode,forced=None):
    plans,w,delta=model;q=row["qa"]["question"];qf=s.qfeatures(q)
    z=w[qf].sum(0)/math.sqrt(len(qf));order=np.argsort(-z,kind="stable")
    if forced is None and not order[0]:return [],collections.Counter()
    cs=s.candidates(row)
    if not cs:return [],collections.Counter()
    ds=list(map(j.descriptor,cs));qt=s.terms(q);qy=re.findall(r"\b(?:19|20)\d{2}\b",q)
    counters=collections.Counter();result=[]
    for pid,p in ([(0,forced)] if forced is not None else [(int(i),plans[i]) for i in order[:3] if i]):
        slots=sorted({int(t[1:]) for _,a,b in p for t in (a,b) if t.startswith("v")})
        if not slots:continue
        base={}
        for k in slots:
            f=[l.features(q,c,p,k) for c in cs]
            base[k]=[float(delta[a].sum()/math.sqrt(len(a))) for a in f]
            counters["slot_scores"]+=len(cs)
        # Each state: total score, slot->source, register values, register->ancestor sources, dynamic retrieval count.
        states=[(0.,{},[],[],0)]
        cache={}
        def pairscore(op,i,h):
            key=(op,i,h)
            if key not in cache:
                f=j.feats(qt,qy,s.OPS.index(op),ds[i],ds[h])
                cache[key]=float(pair[f].sum()/math.sqrt(len(f)))
                counters["pair_scores"]+=1
            return cache[key]
        def bind(states,k,op,role,other):
            expanded=[]
            for score,chosen,regs,anc,changes in states:
                if k in chosen:
                    expanded.append((score,chosen,regs,anc,changes));continue
                history=anc[int(other[1:])] if other.startswith("r") else ()
                # Rank all indexed occurrences for this step; keep five distinct values.
                # Static and dynamic share the same retrieval cap and beam cap; dynamic adds pair scores.
                def rank(i):
                    z=base[k][i]
                    if other.startswith("v") and int(other[1:]) in chosen:
                        h=chosen[int(other[1:])]
                        z+=pairscore(op,i,h) if role==0 else pairscore(op,h,i)
                    if mode=="dynamic" and history:
                        # Learned direct pair evidence reused as a hypothesis on a register's sources.
                        # Not a learned register-semantic model; cap to two ancestors, deterministic order.
                        z+=.5*sum(pairscore(op,i,h) if role==0 else pairscore(op,h,i) for h in history[:2])/min(2,len(history))
                    return z
                ranked=sorted(((rank(i),i) for i in range(len(cs))),key=lambda t:(-t[0],t[1]))
                counters["retrieval_requests"]+=1;counters["retrieval_occurrences"]+=len(cs)
                if history:counters["register_requests"]+=1
                seen={cs[i][0] for i in chosen.values()};n=0
                for v,i in ranked:
                    if cs[i][0] in seen:continue
                    seen.add(cs[i][0]);n+=1
                    # If new source is divisor, check already computed register/operand semantics before execution.
                    if role==1 and op=="divide" and cs[i][0]==0:
                        counters["zero_divisor_pruned"]+=1
                        if n>=5:break
                        continue
                    d={**chosen,k:i}
                    expanded.append((score+v,d,regs,anc,changes+int(bool(history))))
                    if n>=5:break
            return sorted(expanded,key=lambda x:-x[0])[:8]
        for op,a,b in p:
            for role,(t,other) in enumerate(((a,b),(b,a))):
                if t.startswith("v"):states=bind(states,int(t[1:]),op,role,other)
            next_states=[]
            for score,chosen,regs,anc,changes in states:
                def get(t):
                    if t.startswith("v"):i=chosen[int(t[1:])];return cs[i][0],(i,)
                    if t.startswith("c"):return l.CONST[t[1:]],()
                    k=int(t[1:]);return regs[k],anc[k]
                x,xa=get(a);y,ya=get(b);v=execute(op,x,y);counters["intermediate_attempts"]+=1
                if v is None:continue
                next_states.append((score,chosen,regs+[v],anc+[tuple(dict.fromkeys(xa+ya))],changes))
                counters["intermediate_valid"]+=1
            states=next_states
            if not states:break
        for score,chosen,regs,anc,changes in states:
            if len(regs)!=len(p):continue
            sources=[cs[chosen[k]] for k in slots]
            cmd=l.compile_plan(p,[c[0] for c in sources])
            if cmd:result.append(((0. if forced is not None else float(z[pid]))+score/max(1,len(slots)),p,sources,cmd,changes))
    return sorted(result,key=lambda t:-t[0])[:8],counters
def run(rows,model,pair,binary,mode,external,oracle_shape=False):
    started=time.perf_counter();groups=[];ct=collections.Counter()
    for r,g in rows:
        clean={**r,"qa":{"question":r["qa"]["question"]}}
        if mode=="frozen":ps=[(*p,0) for p in l.predict(clean,model,pair,"beam")]
        else:ps,c=select(clean,model,pair,mode,l.parse(g["program"])[0] if oracle_shape else None);ct.update(c)
        groups.append(ps)
    cmds=[x[3] for ps in groups for x in ps]
    inp="\n".join(cmds)+"\nexit\n"
    trace=__import__("subprocess").check_output([str(binary)],input=inp,text=True)
    lines=iter(trace.splitlines());records=[];ct["candidate_executions"]=len(cmds)
    for (r,g),ps in zip(rows,groups):
        gold=g.get("answer") if external else g["exe_ans"]
        numeric=isinstance(gold,(int,float)) and not isinstance(gold,bool)
        if external and numeric and g.get("scale")=="percent":gold/=100
        answers=[]
        for score,p,cs,cmd,changes in ps:
            line=next(lines)
            if not line.startswith("bound_result\t"):continue
            vals=[c[0] for c in cs];regs=[]
            def get(t):return vals[int(t[1:])] if t.startswith("v") else l.CONST[t[1:]] if t.startswith("c") else regs[int(t[1:])]
            for op,a,b in p:
                v=execute(op,get(a),get(b));assert v is not None;regs.append(v)
            nodes=cmd.split()[2:];vs=line.split("\t")[1:];assert len(nodes)==3*len(vs)
            observed=[v for i,v in enumerate(vs) if nodes[3*i]!="literal"]
            assert len(observed)==len(regs)
            for v,ob in zip(regs,observed):
                assert (str(v).lower()==ob if isinstance(v,bool) else v==Fraction(ob));ct["register_checks"]+=1
            for value,loc,start,end,raw,*_ in cs:
                source=r["table"][loc[1]][loc[2]] if loc[0]=="table" else (r["pre_text"]+r["post_text"])[loc[1]]
                assert source[start:end]==raw and s.num(raw)==value;ct["source_checks"]+=1
            correct=s.match(regs[-1],gold) if not external or numeric else False
            answers.append(dict(correct=correct,value=str(regs[-1]),plan=p,source=[(c[1],c[2],c[3],str(c[0])) for c in cs],register_requests=changes))
        records.append(dict(numeric=numeric,first=answers[0] if answers else None,oracle=any(a["correct"] for a in answers),candidates=len(answers)))
    assert next(lines,None) is None
    score=dict(n=len(rows),numeric=sum(r["numeric"] for r in records),accepted=sum(r["first"] is not None for r in records),
       correct=sum(bool(r["first"] and r["first"]["correct"]) for r in records),
       oracle=sum(r["oracle"] for r in records),numeric_accepted=sum(r["numeric"] and r["first"] is not None for r in records),
       register_conditioned_selected=sum(bool(r["first"] and r["first"]["register_requests"]) for r in records))
    return dict(score=score,checks=dict(ct),trace=hashlib.sha256(trace.encode()).hexdigest(),record_digest=digest(json.dumps(records,sort_keys=True)),wall_s=time.perf_counter()-started),records
def main():
    root,old,work,step,out=map(Path,sys.argv[1:6]);out.mkdir(exist_ok=True)
    model=l.load(work);a=np.fromfile(old/"pair.weights",dtype="<f4").reshape(s.H,2);pair=a[:,1]-a[:,0]
    train=s.read(root,"train");cal=sorted((r for r in train if s.cal(r)),key=lambda r:digest("dynamic-cal"+r["filename"]+r["qa"]["question"]))[:150]
    cal=[(r,r["qa"]) for r in cal]
    b=(step/"tatqa-train.json").read_bytes()
    assert hashlib.sha256(b).hexdigest()=="2df6e722cdbaaa37efcbfb280f5c9a15be29a6ec18f618ef936fe63cc6d07c69"
    seen={norm(r["qa"]["question"]) for r in train+s.read(root,"dev")+j.read(root,"test")}
    seen.update(norm(r["qa"]["question"]) for r,g in l.external(work/"tatqa-dev.json"))
    fresh=[]
    for r in json.loads(b):
        for g in r["questions"]:
            q=g["question"]
            if norm(q) not in seen:fresh.append(({"id":g["uid"],"table":r["table"]["table"],"pre_text":[p["text"] for p in r["paragraphs"]],"post_text":[],"qa":{"question":q}},g))
    fresh=sorted(fresh,key=lambda z:digest(SEED+z[0]["id"]))[800:1000]
    assert len(fresh)==200 and len({r["id"] for r,g in fresh})==200
    assert execute("divide",Fraction(1),Fraction(0)) is None
    assert execute("add",True,Fraction(1)) is None
    assert execute("subtract",Fraction(5),Fraction(2))==3
    assert execute("divide",Fraction(3),Fraction(2))==Fraction(3,2)
    result={"controls":4,"external_uid_digest":digest("\n".join(r["id"] for r,g in fresh)),"cal":{},"external":{}}
    for split,rows in [("cal",cal),("external",fresh)]:
        records={}
        for mode in ("frozen","static","dynamic"):
            r,records[mode]=run(rows,model,pair,work/"rational",mode,split=="external")
            result[split][mode]=r
            print(split,mode,json.dumps(r),flush=True)
        a,b=records["static"],records["dynamic"]
        result[split]["paired"]={"gain":sum(bool(y["first"] and y["first"]["correct"]) and not bool(x["first"] and x["first"]["correct"]) for x,y in zip(a,b)),
            "loss":sum(bool(x["first"] and x["first"]["correct"]) and not bool(y["first"] and y["first"]["correct"]) for x,y in zip(a,b)),
            "changed":sum(x["first"]!=y["first"] for x,y in zip(a,b))}
        (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    # Gold shape diagnostic on exposed FinQA calibration ONLY; no gold values or evidence in retrieval.
    def late(row):
        t=l.parse(row["qa"]["program"])
        if not t:return False
        seen=set()
        for op,a,b in t[0]:
            if (a.startswith("r") and b.startswith("v") and b not in seen) or (b.startswith("r") and a.startswith("v") and a not in seen):return True
            seen.update(t for t in (a,b) if t.startswith("v"))
        return False
    focus=[(r,r["qa"]) for r in train if s.cal(r) and late(r)]
    assert focus
    result["oracle_shape_diagnostic"]={}
    for mode in ("static","dynamic"):
        r,_=run(focus,model,pair,work/"rational",mode,False,True)
        result["oracle_shape_diagnostic"][mode]=r
        print("oracle_shape",mode,json.dumps(r),flush=True)
    # Repeat external dynamic with the sanitizer binary, compare all except timing.
    r,_=run(fresh,model,pair,work/"rational-ubsan","dynamic",True)
    assert all(r[k]==result["external"]["dynamic"][k] for k in r if k!="wall_s")
    result["external_dynamic_ubsan_parity"]=True
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()

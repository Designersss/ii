"""Constrained compositional register-plan generation, no full-plan catalog at inference."""
import collections,hashlib,json,math,sys,subprocess,time
from pathlib import Path
from fractions import Fraction
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"multistep"))
import learn as l
s=l.s
OPS=s.OPS[1:]+["stop","other"]
TOK=[f"v{i}" for i in range(6)]+[f"r{i}" for i in range(6)]+["c"+k for k in l.CONST]
SEED="20261216-composition-v1"
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def norm(q):return " ".join(s.words(q))
def shape_key(p):return json.dumps(p,separators=(",",":"))
def split(root):
    rows=s.read(root,"train");pool=[r for r in rows if not s.cal(r)]
    counts=collections.Counter(t[0] for r in pool if (t:=l.parse(r["qa"]["program"])))
    withheld={p for p,n in counts.items() if len(p)>1 and 2<=n<=40 and int(digest(SEED+shape_key(p))[:8],16)%3==1}
    ood=[r for r in pool if (t:=l.parse(r["qa"]["program"])) and t[0] in withheld]
    blocked={norm(r["qa"]["question"]) for r in ood}
    fit=[r for r in pool if norm(r["qa"]["question"]) not in blocked and not ((t:=l.parse(r["qa"]["program"])) and t[0] in withheld)]
    # Calibration was exposed to prior research; only structural holdout for this new model.
    cal=[r for r in rows if s.cal(r)]
    return fit,cal,ood,withheld
def context(q,p,stage,op="",left="",length=0):
    words=s.words(q);words=["<n>" if x.isdigit() else x for x in words]
    tags=[stage,"depth:"+str(len(p)),"length:"+str(length)]
    if p:tags+=["lastop:"+p[-1][0],"lasttypes:"+p[-1][1][0]+p[-1][2][0]]
    if op:tags+=["op:"+op]
    if left:tags+=["left:"+left]
    # Question and partial-program interactions, no full completed shape lookup.
    feats=["bias"]+["q:"+w for w in words]+["big:"+a+" "+b for a,b in zip(words,words[1:])]
    feats+=tags+[t+"|"+w for t in tags for w in words[:24]]
    return s.hashf(feats)
def write_fit(fit,out):
    counts=collections.Counter(t[0] for r in fit if (t:=l.parse(r["qa"]["program"])))
    bank=[p for p,n in counts.most_common(47) if n>=8]
    lookup={p:i+1 for i,p in enumerate(bank)}
    (out/"bank.json").write_text(json.dumps([None]+bank,separators=(",",":"))+"\n")
    n=collections.Counter()
    with (out/"op.bin").open("wb") as of,(out/"arg.bin").open("wb") as af,(out/"bank.bin").open("wb") as bf,(out/"length.bin").open("wb") as lf:
        for r in fit:
            q=r["qa"]["question"];t=l.parse(r["qa"]["program"]);p=t[0] if t else ()
            s.write(bf,lookup.get(p,0),s.qfeatures(q));n["bank_rows"]+=1
            s.write(lf,len(p),s.qfeatures(q));n["length_rows"]+=1
            if not t:
                s.write(of,OPS.index("other"),context(q,(),"op"));n["op_rows"]+=1;continue
            for i,(op,a,b) in enumerate(p):
                s.write(of,OPS.index(op),context(q,p[:i],"op",length=len(p)));n["op_rows"]+=1
                s.write(af,TOK.index(a),context(q,p[:i],"left",op,length=len(p)));s.write(af,TOK.index(b),context(q,p[:i],"right",op,a,length=len(p)));n["arg_rows"]+=2
            s.write(of,OPS.index("stop"),context(q,p,"op",length=len(p)));n["op_rows"]+=1
    return dict(n)
def logits(w,f):
    z=w[f].sum(0)/math.sqrt(len(f));z=z.astype(float);m=z.max();return z-m-math.log(np.exp(z-m).sum())
def legal_args(p,left=None):
    seen={t for _,a,b in p for t in (a,b) if t.startswith("v")}
    if left and left.startswith("v"):seen.add(left)
    assert seen=={f"v{i}" for i in range(len(seen))}
    return set(seen)|({f"v{len(seen)}"} if len(seen)<6 else set())|{f"r{i}" for i,(op,a,b) in enumerate(p) if op!="greater"}|{"c"+k for k in l.CONST}
def legal(p):
    if not 1<=len(p)<=6:return False
    seen=set()
    for i,(op,a,b) in enumerate(p):
        if op not in s.OPS[1:] or (op=="greater" and i!=len(p)-1):return False
        for t in (a,b):
            if t.startswith("v"):
                if t not in seen and t!=f"v{len(seen)}":return False
                seen.add(t)
            elif t.startswith("r"):
                if not t[1:].isdigit() or int(t[1:])>=i:return False
            elif t not in TOK:return False
    return bool(seen) and len(seen)<=6
def decode(q,ow,aw,lw,width,forced_length=None):
    lens=logits(lw,s.qfeatures(q));order=np.argsort(-lens,kind="stable")
    if forced_length is None and order[0]==0:return [],0
    lengths=[forced_length] if forced_length else [int(n) for n in order[:3] if n]
    done=[];expanded=0
    for length in lengths:
        active=[(0.,())]
        for depth in range(length):
            nxt=[]
            for score,p in active:
                z=logits(ow,context(q,p,"op",length=length))
                allowed_ops=[o for o in s.OPS[1:] if o!="greater" or depth==length-1]
                for op in sorted(allowed_ops,key=lambda o:-z[OPS.index(o)])[:3]:
                    a_score=logits(aw,context(q,p,"left",op,length=length))
                    aa=sorted(legal_args(p),key=lambda t:(-a_score[TOK.index(t)],TOK.index(t)))[:2]
                    for a in aa:
                        b_score=logits(aw,context(q,p,"right",op,a,length=length))
                        bb=sorted(legal_args(p,a),key=lambda t:(-b_score[TOK.index(t)],TOK.index(t)))[:2]
                        for b in bb:
                            v=score+z[OPS.index(op)]+a_score[TOK.index(a)]+b_score[TOK.index(b)]
                            nxt.append((float(v),p+((op,a,b),)));expanded+=1
            active=sorted(nxt,key=lambda t:(-t[0],t[1]))[:width]
        for score,p in active:
            if legal(p):done.append((float(lens[length])+score/(3*length),p))
    return [p for _,p in sorted(done,key=lambda t:(-t[0],t[1]))[:3]],expanded
def baseline(q,bank,bw):
    z=logits(bw,s.qfeatures(q));order=np.argsort(-z,kind="stable")
    if order[0]==0:return []
    return [bank[i] for i in order[:3] if i]
def load(out):
    bank=[tuple(map(tuple,p)) if p else None for p in json.loads((out/"bank.json").read_text())]
    return bank,*[np.fromfile(out/(k+".weights"),dtype="<f4").reshape(s.H,n) for k,n in (("bank",len(bank)),("op",len(OPS)),("arg",len(TOK)),("length",7))]
def check_exec(plans,binary):
    from subprocess import check_output
    cmds=[];expected=[]
    for p in plans:
        assert legal(p)
        n=1+max(int(t[1:]) for _,a,b in p for t in (a,b) if t.startswith("v"))
        vals=[Fraction(i+2) for i in range(n)]
        cmds.append(l.compile_plan(p,vals));expected.append(l.replay(p,vals))
    result=check_output([str(binary)],input="\n".join(cmds)+"\nexit\n",text=True)
    lines=result.splitlines();assert len(lines)==len(expected)
    for line,v in zip(lines,expected):
        if v is None:assert line=="unresolved"
        else:
            assert line.startswith("bound_result\t")
            last=line.split("\t")[-1];assert (last==str(v).lower() if isinstance(v,bool) else Fraction(last)==v)
    return digest(result)
def eval_rows(rows,fit_shapes,model):
    bank,bw,ow,aw,lw=model;ct={k:collections.Counter() for k in ("bank","compositional")};allp=[];records=[]
    for r in rows:
        t=l.parse(r["qa"]["program"]);gold=t[0] if t else None;q=r["qa"]["question"]
        bp=baseline(q,bank,bw);cp,expanded=decode(q,ow,aw,lw,4)
        ct["compositional"]["expanded"]+=expanded
        row={}
        for name,ps in (("bank",bp),("compositional",cp)):
            c=ct[name];c["n"]+=1;c["parsed_gold"]+=gold is not None
            c["unseen_gold"]+=gold is not None and gold not in fit_shapes
            c["accepted"]+=bool(ps);c["exact"]+=bool(ps and ps[0]==gold);c["top3"]+=gold in ps
            c["unseen_exact"]+=bool(ps and ps[0]==gold and gold not in fit_shapes)
            c["unseen_top3"]+=gold is not None and gold not in fit_shapes and gold in ps
            c["new_predicted"]+=bool(ps and ps[0] not in fit_shapes)
            c["multistep_exact"]+=bool(ps and ps[0]==gold and len(gold)>1)
            c["late_gold"]+=bool(gold and late(gold))
            c["late_exact"]+=bool(ps and ps[0]==gold and late(gold))
            allp.extend(ps);row[name]=[shape_key(p) for p in ps]
        records.append(row)
    return {k:dict(v) for k,v in ct.items()},allp,digest(json.dumps(records,sort_keys=True))
def late(p):
    seen=set()
    for _,a,b in p:
        if (a.startswith("r") and b.startswith("v") and b not in seen) or (b.startswith("r") and a.startswith("v") and a not in seen):return True
        seen.update(t for t in (a,b) if t.startswith("v"))
    return False
def main():
    root,work,out,trainer=map(Path,sys.argv[1:5]);out.mkdir(exist_ok=True)
    fit,cal,ood,held=split(root);fit_shapes={t[0] for r in fit if (t:=l.parse(r["qa"]["program"]))}
    assert not fit_shapes&held
    assert not {norm(r["qa"]["question"]) for r in fit}&{norm(r["qa"]["question"]) for r in ood}
    print("split",len(fit),len(cal),len(ood),len(held),flush=True)
    counts=write_fit(fit,out)
    n=len(json.loads((out/"bank.json").read_text()))
    for k,c in (("bank",n),("op",len(OPS)),("arg",len(TOK)),("length",7)):
        subprocess.run([str(trainer),str(out/(k+".bin")),str(c),str(out/(k+".weights")),"6"],check=True)
    model=load(out);result=dict(fit=len(fit),fit_shapes=len(fit_shapes),held_shapes=len(held),training=counts,weights={k:hashlib.sha256((out/(k+".weights")).read_bytes()).hexdigest() for k in ("bank","op","arg","length")},controls=0)
    assert legal((("subtract","v0","v1"),("divide","r0","v2")))
    assert not legal((("add","v1","v0"),))
    assert not legal((("add","r0","v0"),))
    assert not legal((("greater","v0","v1"),("add","r0","v0")))
    assert not legal((("add","c1","c2"),))
    result["controls"]=5
    for key,rows in (("cal",cal),("shape_holdout",ood)):
        start=time.perf_counter();metrics,plans,record=eval_rows(rows,fit_shapes,model)
        normal=check_exec(plans,work/"rational");san=check_exec(plans,work/"rational-ubsan");assert normal==san
        result[key]=dict(metrics=metrics,records=record,plans_checked=len(plans),trace=normal,wall_s=time.perf_counter()-start)
        print(key,json.dumps(result[key]),flush=True)
        (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":main()

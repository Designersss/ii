"""Read-only lab cognitive cycle; no public runtime promotion."""
import collections,hashlib,json,math,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
import numpy as np
P=Path(__file__).resolve().parents[1]
for d in ("multistep","agents","stepcheck","dynamic-evidence","compositional"):
    sys.path.insert(0,str(P/d))
import learn as l
import branches
from dispatch import Dispatcher
import check as verifier
import retrieve as dynamic
import planner as composition
s=l.s
def digest(b):return hashlib.sha256(b).hexdigest()
def jsondigest(x):return digest(json.dumps(x,sort_keys=True,separators=(",",":")).encode())
def batch(args,lines):
    if not lines:return []
    assert all("\n" not in x and "\r" not in x and x!="exit" for x in lines)
    r=subprocess.run(list(map(str,args)),input="\n".join(lines)+"\nexit\n",text=True,capture_output=True,check=True,timeout=30)
    ans=r.stdout.splitlines();assert len(ans)==len(lines)
    return ans
def report_row(q,doc):
    return {"qa":{"question":q},"table":doc["table"],"pre_text":doc["pre_text"],"post_text":doc["post_text"]}
def safe_text(q):
    return isinstance(q,str) and 0<len(q)<=4096 and q.strip() not in ("","exit") and not any(x in q for x in ("\n","\r","\0","\t"))
def safe_doc(d):
    if not isinstance(d,dict) or set(d)!={"table","pre_text","post_text"}:return False
    if not all(isinstance(d[k],list) for k in d):return False
    if len(d["table"])>128 or len(d["pre_text"])+len(d["post_text"])>128:return False
    if not all(isinstance(r,list) and len(r)<=64 for r in d["table"]):return False
    cells=[c for r in d["table"] for c in r]+d["pre_text"]+d["post_text"]
    return all(isinstance(x,str) and len(x)<=8192 for x in cells) and sum(map(len,cells))<=65536
def result(status,method,value=None,**kw):
    return dict(status=status,method=method,value=value,**kw)
class Cycle:
    def __init__(self,root,workers=2,explore=False,sanitized=False):
        self.root=Path(root);self.workers=workers;self.explore=explore
        native=self.root/"ii-v2-integrated-build-20261215";prog=self.root/"ii-v2-programs-build-20261215"
        work=self.root/"ii-v2-multistep-20261216";joint=self.root/"ii-v2-joint-finqa-20261216"
        self.chat=[native/"ii","chat",native/"snapshot",native/"models"]
        self.word=[prog/"ii","research-word-problem",prog/"retrieval.bin",P/"programs/gate.tsv"]
        self.rational=work/("rational-ubsan" if sanitized else "rational")
        def pinned(path,h):
            if digest(path.read_bytes())!=h:raise ValueError("model digest mismatch: "+path.name)
        for k in ("shape.weights","bind.weights","plans.json"):
            h=next(z.split()[0] for z in (P/"multistep/artifacts.sha256").read_text().splitlines() if z.split()[1]==k)
            pinned(work/k,h)
        pinned(joint/"pair.weights",(P/"multistep/pair-input.sha256").read_text().split()[0])
        pinned(prog/"retrieval.bin",next(z.split()[0] for z in (P/"programs/models.sha256").read_text().splitlines() if z.split()[1]=="retrieval.bin"))
        self.model=l.load(work)
        a=np.fromfile(joint/"pair.weights",dtype="<f4").reshape(s.H,2);self.pair=a[:,1]-a[:,0]
        compdir=self.root/"ii-v2-compositional-20261216/length"
        if explore:
            for k,h in json.loads((P/"compositional/results.json").read_text())["weights"].items():pinned(compdir/(k+".weights"),h)
        self.comp=composition.load(compdir) if explore else None
        self.counters=collections.Counter()
    def __enter__(self):
        self.dispatch=Dispatcher(self.model,self.pair,self.workers,120).__enter__();return self
    def __exit__(self,*exc):self.dispatch.__exit__(*exc)
    def run(self,requests,research=False):
        if len(requests)>256:raise ValueError("batch bound")
        outputs=[None]*len(requests);text=[];docs=[]
        for i,r in enumerate(requests):
            if not isinstance(r,dict) or set(r)-{"question","document"} or not safe_text(r.get("question")):
                outputs[i]=result("invalid","input");continue
            if "document" in r:
                if not safe_doc(r["document"]):outputs[i]=result("invalid","document");continue
                if not research:
                    outputs[i]=result("unsupported","report-gate",semantic_verified=False);continue
                docs.append((i,report_row(r["question"],r["document"])))
            else:text.append((i,r["question"]))
        self.counters["text_requests"]+=len(text);self.counters["report_requests"]+=len(docs)
        fallback=[]
        for (i,q),line in zip(text,batch(self.chat,[q for i,q in text])):
            status,goal,value,score,margin,evidence=line.split("\t")
            outputs[i]=result(status,"native",None if value=="-" else value,goal=goal,evidence=evidence)
            if status=="unsupported" and research:fallback.append((i,q))
        for (i,q),line in zip(fallback,batch(self.word,[q for i,q in fallback])):
            status,value,score,margin,plan=line.split("\t")
            if status=="candidate":outputs[i]=result("candidate","word-research",value,plan=plan,semantic_verified=False)
        self.counters["word_attempts"]+=len(fallback)
        groups=[]
        for i,row in docs:
            main=self.dispatch.predict(row)
            # Alternative methods are diagnostic only. Their scores are NOT cross-model comparable.
            methods={"frozen":main[:8]}
            if self.explore:
                ps,c=dynamic.select(row,self.model,self.pair,"dynamic")
                methods["dynamic"]=[p[:4] for p in ps[:8]]
                self.counters["dynamic_retrieval_requests"]+=c["retrieval_requests"]
                self.counters["dynamic_register_requests"]+=c["register_requests"]
                _,_,ow,aw,lw=self.comp
                shapes,n=composition.decode(row["qa"]["question"],ow,aw,lw,4)
                self.counters["composition_expansions"]+=n
                alt=[]
                for p in shapes[:3]:
                    ps,c=dynamic.select(row,self.model,self.pair,"dynamic",forced=p)
                    self.counters["dynamic_retrieval_requests"]+=c["retrieval_requests"]
                    self.counters["dynamic_register_requests"]+=c["register_requests"]
                    alt.extend(x[:4] for x in ps[:3])
                methods["composed"]=alt[:8]
            groups.append((i,row,methods))
        commands=[c[3] for _,_,m in groups for ps in m.values() for c in ps]
        self.counters["candidate_executions"]+=len(commands)
        lines=iter(batch([self.rational],commands))
        for i,row,methods in groups:
            verified={}
            for name,ps in methods.items():
                verified[name]=[]
                for _,p,cs,cmd in ps:
                    line=next(lines)
                    if not line.startswith("bound_result\t"):continue
                    evidence=[]
                    for value,loc,start,end,raw,*_ in cs:
                        source=row["table"][loc[1]][loc[2]] if loc[0]=="table" else (row["pre_text"]+row["post_text"])[loc[1]]
                        assert source[start:end]==raw and s.num(raw)==value
                        evidence.append([list(loc),start,end,raw,str(value)])
                        self.counters["source_checks"]+=1
                    f,warnings,vs=verifier.vector(row,p,cs)
                    nodes=cmd.split()[2:];vals=line.split("\t")[1:]
                    assert len(nodes)==3*len(vals)
                    observed=[v for j,v in enumerate(vals) if nodes[3*j]!="literal"]
                    assert len(vs)==len(observed)
                    for v,o in zip(vs,observed):
                        assert str(v).lower()==o if isinstance(v,bool) else Fraction(o)==v
                        self.counters["register_checks"]+=1
                    verified[name].append(dict(value=str(vs[-1]),plan=p,evidence=evidence,unit_warning=any(warnings),formal_verified=True,semantic_verified=False))
            primary=verified["frozen"][0] if verified["frozen"] else None
            if primary and research:
                outputs[i]=result("candidate","report-research",**primary)
            else:outputs[i]=result("unsupported","report-gate",semantic_verified=False)
            if research:
                # Evidence is local to this request. No global memory update or cross-document cache.
                outputs[i]["document_digest"]=jsondigest({k:row[k] for k in ("table","pre_text","post_text")})
                outputs[i]["alternatives"]=verified if self.explore else {"frozen":verified["frozen"]}
        assert next(lines,None) is None and all(x is not None for x in outputs)
        return outputs
def main():
    root=Path(sys.argv[1]);explore="--explore" in sys.argv;research="--research" in sys.argv
    with Cycle(root,explore=explore) as c:
        for line in sys.stdin:
            try:r=json.loads(line);out=c.run([r],research)[0]
            except (ValueError,TypeError,json.JSONDecodeError):out=result("invalid","input")
            except (AssertionError,subprocess.SubprocessError):out=result("unavailable","execution")
            print(json.dumps(out,ensure_ascii=False),flush=True)
if __name__=="__main__":main()

"""Frozen #93 evaluation; inference consumes input-only files, scoring is separate."""
import collections,json,math,os,re,subprocess,sys,time
from pathlib import Path
from fractions import Fraction
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"cycle"))
from cycle import Cycle,jsondigest,s
GROUPS=("ASDiv","BoolQ","DROP")
MODES=("normal","research","explore")
def fraction(x):
    if not isinstance(x,str):return None
    x=x.strip().replace(",","")
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:/\d+)?",x):return None
    try:return Fraction(x)
    except (ValueError,ZeroDivisionError):return None
def asdiv_gold(x):
    return fraction(re.sub(r"\s*\([^()]*\)\s*$","",x))
def normalize(x):
    return " ".join(x.lower().strip().split())
def drop_refs(g):
    refs=[]
    for a in g:
        if a["number"]:refs.append([a["number"]])
        elif a["spans"]:refs.append(a["spans"])
        elif any(a["date"].values()):refs.append([" ".join(a["date"][k] for k in ("day","month","year") if a["date"][k])])
    return refs
def match(name,v,g):
    if v is None:return False
    if name=="ASDiv":
        y=asdiv_gold(g);return y is not None and fraction(v)==y
    if name=="BoolQ":return v.lower() in (("true","yes") if g else ("false","no"))
    for ref in drop_refs(g):
        if len(ref)!=1:continue
        x,y=fraction(v),fraction(ref[0])
        if (x is not None and y is not None and x==y) or normalize(v)==normalize(ref[0]):return True
    return False
def scoreable(name,g):
    if name=="ASDiv":return asdiv_gold(g) is not None
    return True
def num_type(name,g):
    return name=="ASDiv" and asdiv_gold(g) is not None or name=="DROP" and any(len(r)==1 and fraction(r[0]) is not None for r in drop_refs(g))
def naive(name,r):
    if name=="BoolQ":return "true"
    source=r["question"] if name=="ASDiv" else " ".join(r["document"]["pre_text"])
    m=s.NUM.search(source)
    return m.group() if m else None
def quantile(xs,p):
    return sorted(xs)[max(0,math.ceil(p*len(xs))-1)] if xs else None
def worker(root,work,mode,run):
    inputs={k:json.loads((work/(k+"-inputs.json")).read_text()) for k in GROUPS}
    start=time.perf_counter();records={};times={}
    with Cycle(root,workers=2,explore=mode=="explore") as c:
        load=time.perf_counter()-start
        for name in GROUPS:
            req=[x["request"] for x in inputs[name]]
            t=time.perf_counter();out=[]
            for i in range(0,len(req),32):out.extend(c.run(req[i:i+32],mode!="normal"))
            times[name]=time.perf_counter()-t
            records[name]=out
        counters=dict(c.counters);delegation={"delegated":c.dispatch.delegated,"inline":c.dispatch.inline}
        # Resident controller, native batch subprocesses still relaunched on every request.
        lat={}
        for name in GROUPS:
            samples=[]
            for r in inputs[name][:10]:
                t=time.perf_counter();c.run([r["request"]],mode!="normal");samples.append((time.perf_counter()-t)*1000)
            lat[name]={"n":len(samples),"p50_ms":quantile(samples,.5),"p95_ms":quantile(samples,.95),"max_ms":max(samples)}
    out={"mode":mode,"record_digest":jsondigest(records),"records":records,"load_s":load,"batch_s":times,"resident_single_request":lat,"counters":counters,"delegation":delegation,"worker_wall_s":time.perf_counter()-start}
    (work/(mode+"-"+run+".json")).write_text(json.dumps(out,ensure_ascii=False)+"\n")
def proc_tree(pid):
    todo=[pid];seen=set()
    while todo:
        p=todo.pop()
        if p in seen:continue
        seen.add(p)
        try:todo.extend(map(int,Path(f"/proc/{p}/task/{p}/children").read_text().split()))
        except (OSError,ValueError):pass
    return seen
def memory(pid):
    rss=pss=0;ok=True;live=0
    for p in proc_tree(pid):
        try:
            t=Path(f"/proc/{p}/smaps_rollup").read_text()
            a=re.search(r"^Rss:\s+(\d+)",t,re.M);b=re.search(r"^Pss:\s+(\d+)",t,re.M)
            if a and b:rss+=int(a[1]);pss+=int(b[1]);live+=1
            else:ok=False
        except (OSError,ValueError):
            if Path(f"/proc/{p}").exists():ok=False
    return rss,pss,ok,live
def launch(root,work,mode,run):
    t=time.perf_counter()
    p=subprocess.Popen([sys.executable,__file__,"worker",str(root),str(work),mode,run])
    rss=pss=samples=failed=maxproc=0
    while p.poll() is None:
        a,b,ok,n=memory(p.pid)
        if ok and n:rss=max(rss,a);pss=max(pss,b);samples+=1;maxproc=max(maxproc,n)
        else:failed+=1
        time.sleep(.025)
    assert p.returncode==0
    r=json.loads((work/(mode+"-"+run+".json")).read_text())
    r["resources"]={"sampled_tree_peak_rss_kib":rss,"sampled_tree_peak_pss_kib":pss,"samples":samples,"incomplete_samples":failed,"max_processes_sampled":maxproc,"wall_s":time.perf_counter()-t,"sleep_interval_ms":25}
    (work/(mode+"-"+run+".json")).write_text(json.dumps(r,ensure_ascii=False)+"\n")
    print(mode,run,"digest",r["record_digest"],"resource",r["resources"],"batch",r["batch_s"],flush=True)
def score(work):
    results={"modes":{},"baseline":{},"paired":{}}
    inputs={k:json.loads((work/(k+"-inputs.json")).read_text()) for k in GROUPS}
    golds={k:json.loads((work/(k+"-gold.json")).read_text()) for k in GROUPS}
    for k in GROUPS:
        assert [x["id"] for x in inputs[k]]==[x["id"] for x in golds[k]]
        results["baseline"][k]={"n":len(inputs[k]),"correct":sum(match(k,naive(k,r["request"]),g["gold"]) for r,g in zip(inputs[k],golds[k]))}
    rows={}
    for mode in MODES:
        r=json.loads((work/(mode+"-1.json")).read_text());rows[mode]=r["records"]
        out={k:v for k,v in r.items() if k!="records"};out["quality"]={}
        for k in GROUPS:
            ct=collections.Counter();methods=collections.Counter()
            for a,g in zip(r["records"][k],golds[k]):
                y=g["gold"];ct["n"]+=1;ct["scoreable"]+=scoreable(k,y);ct["numeric_gold"]+=num_type(k,y)
                ct["accepted"]+=a["value"] is not None;ct["refused"]+=a["status"]=="unsupported";ct["invalid_or_failure"]+=a["status"] in ("invalid","unavailable","budget")
                good=match(k,a["value"],y);ct["correct"]+=good;ct["wrong"]+=a["value"] is not None and not good and scoreable(k,y);ct["unscored_accepted"]+=a["value"] is not None and not scoreable(k,y)
                ct["numeric_correct"]+=good and num_type(k,y)
                if k=="BoolQ":ct["valid_boolean"]+=a["value"] in ("true","false","True","False","yes","no")
                for m,ps in a.get("alternatives",{}).items():methods[m]+=any(match(k,p["value"],y) for p in ps)
                ct["union_oracle"]+=any(match(k,p["value"],y) for ps in a.get("alternatives",{}).values() for p in ps)
            assert ct["accepted"]==ct["correct"]+ct["wrong"]+ct["unscored_accepted"]
            assert ct["accepted"]+ct["refused"]+ct["invalid_or_failure"]==ct["n"]
            out["quality"][k]={**dict(ct),"method_oracles":dict(methods)}
        results["modes"][mode]=out
    for k in GROUPS:
        results["paired"][k]={"same_selected":sum((a["status"],a["value"])==(b["status"],b["value"]) for a,b in zip(rows["research"][k],rows["explore"][k]))}
    repeat=json.loads((work/"explore-2.json").read_text())
    assert repeat["records"]==rows["explore"]
    results["explore_repeat"]={"parity":sum(len(x) for x in rows["explore"].values()),"resources":repeat["resources"],"record_digest":repeat["record_digest"]}
    (work/"results.json").write_text(json.dumps(results,indent=2)+"\n");print(json.dumps(results,indent=2))
if __name__=="__main__":
    action=sys.argv[1]
    if action=="score":score(Path(sys.argv[2]))
    else:
        root,work=map(Path,sys.argv[2:4]);mode,run=sys.argv[4:6]
        (worker if action=="worker" else launch)(root,work,mode,run)

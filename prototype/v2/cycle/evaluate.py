"""Mixed request integration checks; gold only in scorer."""
import collections,json,sys,time,hashlib,random
from pathlib import Path
from fractions import Fraction
from cycle import Cycle,s,l,digest,jsondigest,batch,report_row
def chunked(c,req,research):
    return [r for i in range(0,len(req),128) for r in c.run(req[i:i+128],research)]
def num_match(v,g):
    if v is None:return False
    try:return s.match(Fraction(v),g)
    except (ValueError,ZeroDivisionError):return s.match(v,g)
def score_reports(outputs,golds):
    ct=collections.Counter(n=len(outputs))
    for o,g in zip(outputs,golds):
        numeric=isinstance(g["answer"],(int,float)) and not isinstance(g["answer"],bool)
        ct["numeric"]+=numeric
        if not numeric:continue
        gold=g["answer"]/(100 if g.get("scale")=="percent" else 1)
        ct["candidate"]+=o["status"]=="candidate"
        ct["correct"]+=num_match(o["value"],gold)
        for k,ps in o.get("alternatives",{}).items():
            ct[k+"_oracle"]+=any(num_match(p["value"],gold) for p in ps)
        ct["union_oracle"]+=any(num_match(p["value"],gold) for ps in o.get("alternatives",{}).values() for p in ps)
    return dict(ct)
def main():
    root,out=map(Path,sys.argv[1:3]);out.mkdir(exist_ok=True)
    native=root/"ii-v2-integrated-build-20261215";fin=root/"ii-v2-finqa-20261216";multi=root/"ii-v2-multistep-20261216"
    work=root/"ii-v2-stepcheck-20261216"
    fresh=[json.loads(line) for line in (native/"models/fresh.jsonl").read_text().splitlines()]
    req=[{"question":r["text"]} for r in fresh]
    data=(work/"tatqa-train.json").read_bytes()
    assert digest(data)=="2df6e722cdbaaa37efcbfb280f5c9a15be29a6ec18f618ef936fe63cc6d07c69"
    norm=lambda q:" ".join(s.words(q))
    seen={norm(r["qa"]["question"]) for r in s.read(fin,"train")+s.read(fin,"dev")+l.j.read(fin,"test")}
    seen.update(norm(r["qa"]["question"]) for r,g in l.external(multi/"tatqa-dev.json"))
    reports=[]
    for r in json.loads(data):
        for g in r["questions"]:
            if norm(g["question"]) not in seen:
                reports.append(({"question":g["question"],"document":{"table":r["table"]["table"],"pre_text":[p["text"] for p in r["paragraphs"]],"post_text":[]}},g))
    reports=sorted(reports,key=lambda z:digest(("20261216-stepcheck-v1"+z[1]["uid"]).encode()))[1000:1100]
    assert len(reports)==100
    rr=[r for r,g in reports];gg=[g for r,g in reports]
    result={"native_regression":{},"reports":{},"controls":{},"raw_regression":{},"fresh_uid_digest":jsondigest([g["uid"] for g in gg])}
    start=time.perf_counter()
    with Cycle(root,workers=2,explore=True) as c:
        actual=chunked(c,req,False)
        expected=batch(c.chat,[r["question"] for r in req])
        for a,b in zip(actual,expected):
            fields=b.split("\t");assert (a["status"],a["goal"],a["value"],a["evidence"])==(fields[0],fields[1],None if fields[2]=="-" else fields[2],fields[5])
        result["native_regression"]={"n":len(req),"parity":len(req),"correct":sum(a["status"]=="unsupported" if r["goal"]=="unsupported" else a["goal"]==r["goal"] and a["value"]==r["expected"] and a["status"]==("predicted" if r["kind"]=="world" else "supported") for a,r in zip(actual,fresh))}
        # One mixed batch; native and document routing independent of order.
        mixed=[x for pair in zip(req[:100],rr) for x in pair]
        mixedout=chunked(c,mixed,True);rp=mixedout[1::2]
        result["reports"]=score_reports(rp,gg)
        result["report_counters"]=dict(c.counters)
        result["delegation"]={"delegated":c.dispatch.delegated,"inline":c.dispatch.inline}
        result["report_digest"]=jsondigest(rp)
        # Production-like gate must not leak a research candidate or alternative.
        before=dict(c.counters)
        gated=c.run(rr[:5],False)
        assert c.counters["candidate_executions"]==before["candidate_executions"]
        assert all(x["status"]=="unsupported" and x["value"] is None and "alternatives" not in x for x in gated)
        # Same text but distinct report context, no result reuse.
        a={"question":"What is the difference between revenue in 2020 and 2021?","document":{"table":[["","2020","2021"],["revenue","1","4"]],"pre_text":[],"post_text":[]}}
        b=json.loads(json.dumps(a));b["document"]["table"][1][1:]=["999","444"]
        aa,bb=c.run([a,b],True)
        assert aa["document_digest"]!=bb["document_digest"]
        for o,allowed in ((aa,{"1","4"}),(bb,{"999","444"})):
            assert any(o["alternatives"].values())
            for ps in o["alternatives"].values():
                for p in ps:
                    assert all(e[3] in allowed for e in p["evidence"])
        assert aa["value"]!=bb["value"] and c.run([a],True)[0]==aa
        assert all(o["status"]=="invalid" for o in c.run([{"question":"exit"},{"question":"a\nexit"},{"question":"x","document":{"table":[]}},{"question":"x","gold":1},{"question":"x"*4097},{"question":"x","document":{"table":[["x"*8193]],"pre_text":[],"post_text":[]}}],True))
        result["controls"]={"gate_requests":5,"scope_digest_and_repeat":2,"invalid_inputs":6}
        for name,path,h in (("GSM8K-test",native/"gsm-test.jsonl","3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14"),("SVAMP",native/"svamp.json","5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e")):
            raw=path.read_bytes();assert digest(raw)==h
            ds=[json.loads(x) for x in raw.splitlines()] if name=="GSM8K-test" else json.loads(raw)
            qs=[{"question":" ".join((r["question"] if name=="GSM8K-test" else r["Body"]+" "+r["Question"]).split())} for r in ds]
            gold=[r["answer"].rsplit("####",1)[-1].strip().replace(",","") if name=="GSM8K-test" else str(r["Answer"]) for r in ds]
            got=chunked(c,qs,True);base=batch(c.word,[r["question"] for r in qs]);ct=collections.Counter(n=len(qs))
            for a,b,g in zip(got,base,gold):
                v=b.split("\t");assert (a["status"],a["value"])==(v[0],None if v[1]=="-" else v[1])
                ct["parity"]+=1;ct["candidate"]+=a["status"]=="candidate"
                ct["correct"]+=num_match(a["value"],g)
            result["raw_regression"][name]=dict(ct)
    # Serial + UBSan report replay, including all evidence and alternative ranking.
    with Cycle(root,workers=1,explore=True,sanitized=True) as c:
        again=chunked(c,rr,True);assert again==rp
        # Independently call the original frozen predictor, not its agent adapter.
        for r,o in zip(rr,again):
            from cycle import safe_doc,safe_text
            if not safe_doc(r["document"]) or not safe_text(r["question"]):continue
            row=report_row(r["question"],r["document"])
            ps=l.predict(row,c.model,c.pair,"beam")
            assert ps==c.dispatch.predict(row)
            result["frozen_predictor_parity"]=result.get("frozen_predictor_parity",0)+1
    result["serial_ubsan_report_parity"]=len(rr)
    result["wall_s"]=time.perf_counter()-start
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":main()

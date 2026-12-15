"""Small CPU A/B diagnostic on a frozen HotpotQA validation slice."""
import argparse,collections,hashlib,json,math,os,re,string,subprocess,threading,time,urllib.request
from pathlib import Path
DATA="3bf7ed9ae815a1929e46bb4d9d58e09412f39b308ecd645c5cb11e7ce3c739ee"
MODEL="d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5"
def verify(path,h):
    with open(path,"rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==h
def terms(s):return re.findall(r"\w+",s.casefold())
def retrieve(q,ctx):
    docs=list(zip(ctx["title"],ctx["sentences"]))
    toks=[terms(t+" "+" ".join(s)) for t,s in docs]
    avg=sum(map(len,toks))/len(toks)
    df=collections.Counter(w for d in toks for w in set(d))
    def score(i):
        d=toks[i];tf=collections.Counter(d);k=1.2*(.25+.75*len(d)/avg)
        return sum(math.log(1+(len(docs)-df[w]+.5)/(df[w]+.5))*tf[w]*2.2/(tf[w]+k) for w in set(terms(q)))
    ix=sorted(range(len(docs)),key=lambda i:(-score(i),i))[:3]
    return [docs[i] for i in ix]
def normalize(s):
    s="".join(c for c in s.lower() if c not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b"," ",s).split())
def metrics(pred,gold):
    p,g=normalize(pred),normalize(gold);em=int(p==g)
    if {p,g}&{"yes","no","noanswer"} and p!=g:return em,0.
    a,b=p.split(),g.split();n=sum((collections.Counter(a)&collections.Counter(b)).values())
    return em,2*n/(len(a)+len(b)) if a and b else float(a==b)
def rss(pid):
    try:
        for l in Path(f"/proc/{pid}/status").read_text().splitlines():
            if l.startswith("VmRSS:"):return int(l.split()[1])
    except OSError:pass
    return 0
def request(path,obj=None,timeout=25):
    r=urllib.request.Request("http://127.0.0.1:19873"+path,data=json.dumps(obj).encode() if obj is not None else None,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=timeout) as f:return json.load(f)
def main():
    a=argparse.ArgumentParser()
    a.add_argument("server");a.add_argument("model");a.add_argument("data");a.add_argument("start",type=int);a.add_argument("count",type=int)
    q=a.parse_args();verify(q.data,DATA);verify(q.model,MODEL)
    rows=json.loads(Path(q.data).read_text())["rows"];assert [x["row_idx"] for x in rows]==list(range(8))
    cmd=[str(Path(q.server).resolve()),"-m",str(Path(q.model).resolve()),"--host","127.0.0.1","--port","19873","-t","2","-c","2048","-np","1","-ngl","0","--reasoning","off","--chat-template-kwargs",'{"enable_thinking":false}']
    log=Path(f"server-{q.start}.log")
    peak=[0,0];stop=threading.Event()
    start=time.perf_counter()
    with log.open("w") as out:
        p=subprocess.Popen(cmd,stdout=out,stderr=out)
        def monitor():
            while not stop.wait(.025):
                s=rss(p.pid);r=rss(os.getpid());peak[0]=max(peak[0],s);peak[1]=max(peak[1],s+r)
        th=threading.Thread(target=monitor);th.start()
        try:
            for _ in range(150):
                if p.poll() is not None:raise RuntimeError("server exited")
                try:
                    if request("/health",timeout=1).get("status")=="ok":break
                except (OSError,ValueError):time.sleep(.1)
            else:raise RuntimeError("server not ready")
            print(json.dumps({"startup_s":time.perf_counter()-start,"start":q.start}),flush=True)
            for x in rows[q.start:q.start+q.count]:
                d=x["row"];question=d["question"];docs=retrieve(question,d["context"])
                selected=[t for t,_ in docs];gold_titles=set(d["supporting_facts"]["title"])
                for mode in ("A","B"):
                    context="\n".join(t+": "+" ".join(s) for t,s in docs)
                    user=question if mode=="A" else "Use the supplied passages to answer.\n"+context+"\nQuestion: "+question
                    payload={"messages":[{"role":"system","content":"Answer with only a short answer, without explanation. If unknown, say noanswer."},{"role":"user","content":user}],"temperature":0,"seed":42,"max_tokens":24,"cache_prompt":False}
                    t=time.perf_counter();z=request("/v1/chat/completions",payload);elapsed=time.perf_counter()-t
                    c=z["choices"][0];answer=c["message"].get("content") or ""
                    em,f1=metrics(answer,d["answer"])
                    print(json.dumps({"index":x["row_idx"],"id":d["id"],"mode":mode,"prediction":answer,"em":em,"f1":f1,"elapsed_s":elapsed,"usage":z.get("usage"),"finish":c.get("finish_reason"),"retrieved_support_count":len(gold_titles&set(selected)) if mode=="B" else None,"support_count":len(gold_titles),"timings":z.get("timings")},ensure_ascii=False),flush=True)
        finally:
            stop.set();th.join();p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            print(json.dumps({"server_peak_sampled_rss_kib":peak[0],"combined_peak_sampled_rss_kib":peak[1]}),flush=True)
if __name__=="__main__":main()

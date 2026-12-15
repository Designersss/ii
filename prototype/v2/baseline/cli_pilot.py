"""Fresh model process per request; compare no-memory and BM25 retrieved context."""
import argparse,json,re,subprocess,time
from pathlib import Path
from pilot import verify,DATA,MODEL,retrieve,metrics
def main():
    a=argparse.ArgumentParser()
    a.add_argument("binary");a.add_argument("model");a.add_argument("data");a.add_argument("index",type=int)
    q=a.parse_args();verify(q.data,DATA);verify(q.model,MODEL)
    rows=json.loads(Path(q.data).read_text())["rows"]
    assert [x["row_idx"] for x in rows]==list(range(8))
    x=rows[q.index];d=x["row"];question=d["question"]
    start=time.perf_counter();docs=retrieve(question,d["context"]);retrieval=time.perf_counter()-start
    selected={t for t,_ in docs};gold_titles=set(d["supporting_facts"]["title"])
    for mode in ("A","B"):
        ctx="\n".join(t+": "+" ".join(s) for t,s in docs)
        user=question if mode=="A" else "Use the supplied passages to answer.\n"+ctx+"\nQuestion: "+question
        prompt="<|im_start|>system\nAnswer with only a short answer, without explanation. If unknown, say noanswer.<|im_end|>\n<|im_start|>user\n"+user+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        cmd=["/usr/bin/time","-f","rss_kib=%M wall_s=%e exit=%x",q.binary,"-m",q.model,"-t","2","-tb","2","-c","2048","-ngl","0","--temp","0","-s","42","-n","24","--no-display-prompt","--no-conversation","--color","off","-p",prompt]
        t=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True,timeout=40);elapsed=time.perf_counter()-t
        Path(f"cli-{q.index}-{mode}.log").write_text(p.stderr)
        if p.returncode:raise RuntimeError("native error "+str(p.returncode))
        answer=p.stdout.removesuffix("\n\n").replace("[end of text]","").strip()
        em,f1=metrics(answer,d["answer"])
        perf=re.search(r"rss_kib=(\d+) wall_s=([\d.]+) exit=0",p.stderr)
        pp=re.search(r"prompt eval time =\s*([\d.]+) ms /\s*(\d+) tokens",p.stderr)
        print(json.dumps({"index":q.index,"id":d["id"],"mode":mode,"prediction":answer,"em":em,"f1":f1,"wall_s":elapsed+(retrieval if mode=="B" else 0),"retrieval_s":retrieval if mode=="B" else 0,"rss_kib":int(perf[1]) if perf else None,"prompt_tokens":int(pp[2]) if pp else None,"prompt_ms":float(pp[1]) if pp else None,"retrieved_support_count":len(gold_titles&selected) if mode=="B" else None,"support_count":len(gold_titles)},ensure_ascii=False),flush=True)
if __name__=="__main__":main()

"""Acquire English labels for pinned projection IDs, in bounded API batches."""
import argparse,json,time,urllib.request,urllib.parse
from pathlib import Path
def main():
    a=argparse.ArgumentParser();a.add_argument("projection");a.add_argument("output");q=a.parse_args()
    ids=sorted({int(x) for l in Path(q.projection).read_text().splitlines() for x in l.split()[1:3]})
    out={}
    for i in range(0,len(ids),50):
        batch=ids[i:i+50]
        query=urllib.parse.urlencode({"action":"wbgetentities","ids":"|".join("Q"+str(x) for x in batch),"props":"labels","languages":"en","format":"json"})
        req=urllib.request.Request("https://www.wikidata.org/w/api.php?"+query,headers={"User-Agent":"II-research-prototype/0.1 (https://github.com/Designersss/ii)"})
        with urllib.request.urlopen(req,timeout=12) as r:data=json.load(r)["entities"]
        for x in batch:
            label=data.get("Q"+str(x),{}).get("labels",{}).get("en",{}).get("value")
            if label:out[str(x)]=label
        time.sleep(.15)
    Path(q.output).write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print("requested",len(ids),"labels",len(out))
if __name__=="__main__":main()

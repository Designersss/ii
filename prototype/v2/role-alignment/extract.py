"""Frozen predicate/argument hypothesis extraction, original text only."""
import hashlib,json,sys,time
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/"semantics"))
import semantic,corpus
import spacy
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Extractor:
    def __init__(self,root):
        for line in (P/"semantics/models.sha256").read_text().splitlines()[:3]:
            h,n=line.split();assert digest(root/n)==h
        self.model=semantic.Model(root);self.nlp=spacy.load("en_core_web_sm",exclude=["ner"])
        assert spacy.__version__=="3.8.21" and self.nlp.meta["version"]=="3.8.0"
    def doc(self,doc):
        raw=corpus.syntax(doc);keep=[i for i,t in enumerate(doc) if not t.is_space];remap={i:j for j,i in enumerate(keep)}
        ts=[dict(raw[i],head=remap.get(raw[i]["head"],-1),start=doc[i].idx,end=doc[i].idx+len(doc[i].text)) for i in keep]
        assert all(doc.text[t["start"]:t["end"]]==t["w"] for t in ts)
        if len(ts)>100:return {"tokens":[],"events":[],"syntax":[]}
        f,r=self.model.scored(ts);events=[]
        for p,s,m in f:
            if ts[p]["pos"] not in ("VERB","AUX","NOUN","ADJ"):continue
            roles=[[i,label,margin] for q,i,label,margin in r if q==p and margin>=.5 and label in ("ARG0","ARG1","ARG2")]
            neg=any(t["head"]==p and t["dep"]=="neg" for t in ts)
            events.append({"p":p,"sense":s,"roles":roles,"neg":neg})
        syntax=[]
        for p,t in enumerate(ts):
            if t["pos"] not in ("VERB","AUX"):continue
            roles=[]
            for i,a in enumerate(ts):
                if a["head"]!=p:continue
                if a["dep"] in ("nsubj","csubj"):roles.append([i,"ARG0",1.])
                elif a["dep"] in ("dobj","obj","nsubjpass"):roles.append([i,"ARG1",1.])
                elif a["dep"] in ("iobj","dative"):roles.append([i,"ARG2",1.])
                elif a["dep"]=="agent":
                    roles.extend([j,"ARG0",1.] for j,b in enumerate(ts) if b["head"]==i and b["dep"]=="pobj")
            syntax.append({"p":p,"sense":"?","roles":roles,"neg":any(a["head"]==p and a["dep"]=="neg" for a in ts)})
        return {"tokens":ts,"events":events,"syntax":syntax}
    def texts(self,texts):
        return [self.doc(d) for d in self.nlp.pipe(texts,batch_size=64)]
def main():
    root,w=map(Path,sys.argv[1:3]);group=sys.argv[3];start=int(sys.argv[4]);size=int(sys.argv[5])
    rows=json.loads((w/(group+".json")).read_text())[start:start+size]
    e=Extractor(root);t=time.perf_counter()
    # Deduplicate within chunk only using exact text as key.
    texts=list(dict.fromkeys(t for _,p,q,y in rows for t in (p,q)))
    graphs=dict(zip(texts,e.texts(texts)))
    result=[[i,graphs[p],graphs[q]] for i,p,q,y in rows]
    (w/(group+"-"+str(start)+".json")).write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n")
    print(group,start,len(rows),"unique",len(texts),"seconds",time.perf_counter()-t,flush=True)
if __name__=="__main__":main()

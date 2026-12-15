"""Use an off-the-shelf dependency parser to ground bounded classification questions."""
import argparse,collections,json,re,subprocess,sys,time
from pathlib import Path
import spacy
class Adapter:
    def __init__(self,labels):
        self.labels=json.loads(Path(labels).read_text())
        self.index=collections.defaultdict(set)
        for k,v in self.labels.items():self.index[v.casefold()].add(int(k))
        self.nlp=spacy.load("en_core_web_sm",exclude=["ner"])
    def resolve(self,words):
        phrase=" ".join(t.text for t in words)
        keys=self.index.get(phrase.casefold(),set())
        if not keys and words and words[0].lower_ in ("a","an","the"):
            keys=self.index.get(" ".join(t.text for t in words[1:]).casefold(),set())
        return next(iter(keys)) if len(keys)==1 else None
    def ground(self,s):
        if len(s)>500:return None
        doc=self.nlp(s.strip())
        if len(doc)<4 or len(doc)>80 or doc[0].lower_ not in ("is","are") or doc[-1].text!="?":return None
        if len(list(doc.sents))!=1 or any(t.dep_ in ("neg","conj","cc","relcl","advcl") for t in doc):return None
        root=doc[0]
        if root.dep_!="ROOT" or root.lemma_!="be":return None
        subjects=[t for t in root.children if t.dep_=="nsubj"]
        attrs=[t for t in root.children if t.dep_ in ("attr","acomp")]
        if len(subjects)!=1 or len(attrs)!=1:return None
        sub=list(subjects[0].subtree);attr=list(attrs[0].subtree)
        if {t.i for t in sub+attr}|{0,len(doc)-1}!=set(range(len(doc))):return None
        if any(t.pos_ in ("VERB","AUX") for t in sub+attr):return None
        p=31
        if attrs[0].lemma_ in ("subclass","instance"):
            prep=[t for t in attrs[0].children if t.dep_=="prep" and t.lower_=="of"]
            if len(prep)!=1:return None
            obj=[t for t in prep[0].children if t.dep_=="pobj"]
            if len(obj)!=1:return None
            target=list(obj[0].subtree)
            if set(t.i for t in attr)-set(t.i for t in target)-{attrs[0].i,prep[0].i} != {t.i for t in attrs[0].children if t.dep_=="det"}:return None
            p=279 if attrs[0].lemma_=="subclass" else 31
        else:target=attr
        x=self.resolve(sub);y=self.resolve(target)
        return (p,x,y) if x and y else None
class Core:
    def __init__(self,binary,snapshot):
        self.proc=subprocess.Popen([binary,"query",snapshot],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def ask(self,t):
        self.proc.stdin.write("ask %d %d %d 1 0 1 10000\n"%t);self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError("native process exited")
        return line.rstrip("\n")
    def close(self):
        self.proc.stdin.write("exit\n");self.proc.stdin.flush();self.proc.stdin.close()
        if self.proc.wait()!=0:raise RuntimeError("native failure")
def respond(adapter,core,s):
    t=adapter.ground(s)
    if t is None:return "unsupported",None,""
    z=core.ask(t)
    return z.split("\t")[0],t,z
def main():
    a=argparse.ArgumentParser();a.add_argument("binary");a.add_argument("snapshot");a.add_argument("labels");q=a.parse_args()
    adapter=Adapter(q.labels);core=Core(q.binary,q.snapshot)
    try:
        for s in sys.stdin:
            if s.strip()=="exit":break
            status,t,proof=respond(adapter,core,s)
            if t is None:print("I cannot ground this question unambiguously in the supported knowledge schema.")
            else:
                p,x,y=t
                print(f"{adapter.labels[str(x)]} / {'instance of' if p==31 else 'subclass of'} / {adapter.labels[str(y)]}: {status}")
                if proof:print(proof)
    finally:core.close()
if __name__=="__main__":main()

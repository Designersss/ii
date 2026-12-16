"""Authored controls for raw multi-step order and proof direction."""
import spacy
from graph import graph,paths,verify,anchor

def check(nlp,text,question,expected):
    d=nlp(text);q=nlp(question);a=anchor(d,q);assert a is not None
    reverse=any(x.lower_=="before" for x in q)
    edges=graph(d);found=paths(edges,a,reverse)
    values={d[t].lemma_:len(p) for t,p in found.items()}
    assert values==expected,(text,question,values)
    for t,p in found.items():
        assert verify(d,edges,a,t,reverse,p)
        if len(p)>1:
            assert not verify(d,edges,a,t,reverse,p[::-1])
            assert not verify(d,edges,a,t,reverse,p[:1])
    return values

if __name__=="__main__":
    n=spacy.load("en_core_web_sm",exclude=["ner"])
    assert spacy.__version__=="3.8.21" and n.meta["version"]=="3.8.0"
    text="Alice left before Bob arrived before Carol called."
    assert check(n,text,"What happened after Alice left?",{"arrive":1,"call":2})
    assert check(n,text,"What happened before Carol called?",{"arrive":1,"leave":2})
    assert check(n,"Alice left after Bob arrived after Carol called.","What happened after Carol called?",{"arrive":1,"leave":2})
    assert check(n,"Alice left before Bob arrived after Carol called.","What happened after Alice left?",{"arrive":1})
    check(n,"Alice left. Bob arrived.","What happened after Alice left?",{})
    d=n("Alice left. Bob left.");assert anchor(d,n("What happened after Bob left?")) is None
    print("six raw chain controls PASS; forged truncated/reversed proof checks PASS")

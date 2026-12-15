"""Generated label-to-query integration regression; not natural-language benchmark."""
import collections,json,sys,time
from pathlib import Path
from chat import Adapter,Core,respond
binary,snapshot,labels,projection=sys.argv[1:]
t=time.perf_counter_ns();a=Adapter(labels);print("model_load_ns",time.perf_counter_ns()-t)
c=Core(binary,snapshot);edges=collections.defaultdict(set)
triples={tuple(map(int,l.split()[:3])) for l in Path(projection).read_text().splitlines()}
for p,x,y in triples:edges[p,x].add(y)
def closure(p,x):
    seen=set();todo=list(edges[p,x])
    while todo:
        y=todo.pop()
        if y in seen:continue
        seen.add(y);todo.extend(edges[279,y]-seen)
    return seen
def unique(x):
    v=a.labels.get(str(x))
    return v and a.index[v.casefold()]=={x}
derived={(p,x,y) for p,x in list(edges) for y in closure(p,x)}-triples
cases=[]
for category,rows in [("direct",triples),("derived",derived)]:
    for p,x,y in sorted(rows):
        if unique(x) and unique(y):
            cases.append((category,f"Is {a.labels[str(x)]} {'an instance' if p==31 else 'a subclass'} of {a.labels[str(y)]}?",(p,x,y),"supported"))
for s in ["What is the capital of Sweden?","Is Potsdam not a city?","Is Potsdam a city or a country?","Is Potsdam a city? And France?","Translate this sentence.","Is AnUnknownEntity a city?"]:
    cases.append(("unsupported",s,None,"unsupported"))
counts=collections.Counter();ns=[]
try:
    for category,s,t,expected in cases:
        begin=time.perf_counter_ns();status,pred,proof=respond(a,c,s);ns.append(time.perf_counter_ns()-begin)
        outcome="exact" if pred==t and status==expected else "refused" if pred is None else "wrong"
        counts[category,outcome]+=1
finally:c.close()
ns.sort();print("cases",len(cases),"counts",sorted(counts.items()))
print("warm_pipeline_p50_p95_p99_ns",*[ns[len(ns)*p//100] for p in (50,95,99)])

"""Check learned policy on previously pinned real positive projection, no training on it."""
import collections,subprocess,sys
from pathlib import Path
binary,snapshot,policy,projection=sys.argv[1:]
triples={tuple(map(int,l.split()[:3])) for l in Path(projection).read_text().splitlines()}
adj=collections.defaultdict(set)
for p,x,y in triples:adj[p,x].add(y)
def reachable(p,x):
    seen=set();todo=list(adj[p,x])
    while todo:
        n=todo.pop()
        if n not in seen:
            seen.add(n);todo.extend(adj[279,n]-seen)
    return seen
derived={(p,x,y) for p,x in list(adj) for y in reachable(p,x)}-triples
assert all(4000000000 not in t for t in triples)
cases=[((p,x,y),"supported") for p,x,y in sorted(triples|derived)]
cases += [((p,x,4000000000),"unknown") for p,x in sorted(adj)[:100]]
cmd="".join(f"ask {p} {x} {y} 1 0 1 1000000\n" for (p,x,y),_ in cases)+"calc 128 * 256 2\nexit\n"
for mode in ("fixed","adaptive","learned"):
    args=[binary,mode,snapshot]+([policy] if mode=="learned" else [])
    r=subprocess.run(args,input=cmd,text=True,capture_output=True,check=True)
    lines=r.stdout.splitlines();assert len(lines)==len(cases)+1
    counts=collections.Counter();cost=0
    for ((p,x,y),expected),line in zip(cases,lines):
        status,method,used,*proof=line.split("\t");assert status==expected,(mode,line)
        cost+=int(used);counts[status,method]+=1
        if status=="supported":
            cur=x
            for i,z in enumerate(proof):
                edge,source,locator=z.split("@",2);pr,a,b=map(int,edge[1:].split(":"))
                assert (pr,a,b) in triples and a==cur and pr==(279 if i else p) and locator
                cur=b
            assert cur==y
    assert lines[-1]=="supported\tarithmetic\t2\t32768"
    print("real",mode,"cases",len(cases)+1,"units",cost,"counts",sorted(counts.items()))

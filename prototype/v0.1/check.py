"""Regression on the existing pinned real projection, not a held-out benchmark."""
import collections,subprocess,sys
from pathlib import Path
binary,projection,snapshot=sys.argv[1:]
triples=[tuple(map(int,l.split()[:3])) for l in Path(projection).read_text().splitlines()]
edges=collections.defaultdict(set)
for p,x,y in triples:edges[p,x].add(y)
def reachable(p,x):
    seen=set();todo=list(edges[p,x])
    while todo:
        y=todo.pop()
        if y in seen:continue
        seen.add(y);todo.extend(edges[279,y]-seen)
    return seen
direct=set(triples)
derived=sorted({(p,x,y) for p,x in edges.copy() for y in reachable(p,x)}-direct)
queries=sorted(direct)+derived
# Unknown synthetic ID cannot occur in this pinned projection.
assert all(4000000000 not in t for t in triples)
queries += [(p,x,4000000000) for p,x in sorted(edges)][:100]
cmd="stats\n"+"".join(f"ask {p} {x} {y} 1 0 1 100000\n" for p,x,y in queries)
r=subprocess.run([binary,"query",snapshot],input=cmd,text=True,capture_output=True,check=True)
lines=r.stdout.splitlines();assert len(lines)==len(queries)+1
counts=collections.Counter()
for t,line in zip(queries,lines[1:]):
    p,x,y=t;status,method,*proof=line.split("\t")
    expected="supported" if y in reachable(p,x) else "unknown"
    assert status==expected,(t,line)
    if status=="supported":
        cur=x
        for i,z in enumerate(proof):
            edge,source,locator=z.split("@",2);pr,a,b=map(int,edge[1:].split(":"))
            assert (pr,a,b) in direct and a==cur and pr==(279 if i else p) and locator
            cur=b
        assert cur==y
    counts[status,method]+=1
print(lines[0]);print("queries",len(queries),"derived",len(derived),"counts",sorted(counts.items()))

"""Integration regression, not a held-out language benchmark."""
import collections,json,random,statistics,subprocess,sys,time
from pathlib import Path
binary,snapshot,projection=sys.argv[1:]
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
cases=[(f"ask {p} {x} {y} 1 0 1 1000000","supported",None,(p,x,y)) for p,x,y in sorted(triples|derived)]
cases += [(f"ask {p} {x} 4000000000 1 0 1 1000000","unknown",None,None) for p,x in sorted(adj)[:100]]
rng=random.Random(20261215)
for _ in range(300):
    a,b=rng.randint(-10**6,10**6),rng.randint(-10**6,10**6);op=rng.choice("+-*")
    v={"+":a+b,"-":a-b,"*":a*b}[op]
    cases.append((f"calc {a} {op} {b} 2","supported",v,None))
cases += [("calc 1 + 2 1","budget",None,None),("calc 9223372036854775807 + 1 2","unsupported",None,None),("ask 31 1 2 1 0 1 0","budget",None,None)]
def run(mode):
    cmd="\n".join(c[0] for c in cases)+"\nexit\n"
    start=time.perf_counter_ns()
    proc=subprocess.run([binary,mode,snapshot],input=cmd,text=True,capture_output=True,check=True)
    wall=time.perf_counter_ns()-start
    rows=proc.stdout.splitlines();assert len(rows)==len(cases)
    counts=collections.Counter();cost=collections.Counter()
    for (q,expect,v,t),r in zip(cases,rows):
        parts=r.split("\t");status,method,used=parts[:3];used=int(used)
        assert status==expect,(mode,q,r)
        assert used<=int(q.split()[-1])
        if v is not None:assert int(parts[3])==v
        if t:
            p,x,y=t;cur=x
            for i,z in enumerate(parts[3:]):
                edge,source,locator=z.split("@",2);pr,a,b=map(int,edge[1:].split(":"))
                assert (pr,a,b) in triples and a==cur and pr==(279 if i else p) and locator
                cur=b
            assert cur==y
        counts[status,method]+=1;cost[method]+=used
    return {"mode":mode,"cases":len(cases),"counts":sorted((a,b,n) for (a,b),n in counts.items()),"units_by_method":dict(cost),"total_units":sum(cost.values()),"wall_ns":wall}
print("direct",len(triples),"derived",len(derived),"cases",len(cases))
for mode in ("fixed","adaptive"):
    runs=[run(mode) for _ in range(5)]
    for r in runs[1:]:assert r["counts"]==runs[0]["counts"] and r["total_units"]==runs[0]["total_units"]
    r=runs[0];r["wall_ns_median"]=int(statistics.median(x["wall_ns"] for x in runs));r["wall_ns_all"]=[x["wall_ns"] for x in runs];del r["wall_ns"]
    print(json.dumps(r))

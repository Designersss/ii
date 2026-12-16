"""Independent typed-plan replay on prior real evidence projection and synthetic controls.
No raw language execution, no claim of new factual benchmark.
"""
import collections,hashlib,json,random,subprocess,sys
from pathlib import Path
proj,binary,out=sys.argv[1:4];rows=[tuple(map(int,l.split())) for l in Path(proj).read_text().splitlines()]
direct={r[:3] for r in rows};records=[r[:3] for r in rows for b in range(5) if r[3]&(1<<b)]
edges=collections.defaultdict(set)
for p,x,y in direct:edges[p,x].add(y)
def reachable(p,x):
 seen=set(edges[p,x]);q=list(seen)
 for n in q:
  for a in sorted(edges.get((279,n),set())):
   if a not in seen:seen.add(a);q.append(a)
 return seen
derived=sorted((p,x,y) for p,x in edges for y in reachable(p,x) if (p,x,y) not in direct)
# All available derived positive triples from frozen real projection.
cmd=[];expect=[]
for i,t in enumerate(sorted(direct)):
 other=sorted(direct)[(i+1)%len(direct)]
 cmd.append("3 1 0 1 1000000 fact "+" ".join(map(str,t))+" fact "+" ".join(map(str,other))+" and 1 2")
 expect.append(("real",[t,other],1))
for t in derived:
 cmd.append("3 1 0 1 1000000 fact "+" ".join(map(str,t))+" fact "+" ".join(map(str,sorted(direct)[0]))+" and 1 2")
 expect.append(("derived",[t,sorted(direct)[0]],1))
rng=random.Random(2026121605)
for _ in range(1000):
 a,b,c=[rng.randrange(-100000,100001) for i in range(3)]
 cmd.append(f"6 1 0 1 100 literal {a} literal {b} add 1 2 literal {c} mul 3 4 gt 5 1")
 expect.append(("synthetic",[],int((a+b)*c>a)))
for i in range(100):
 cmd.append(f"1 1 0 1 1000 fact 31 {4000000000+i} 20")
 expect.append(("unknown",[],None))
proc=subprocess.run([binary,proj],input="\n".join(cmd)+"\nexit\n",text=True,capture_output=True,check=True)
lines=proc.stdout.splitlines();assert len(lines)==len(expect)
stats=collections.Counter()
for line,(kind,goals,value) in zip(lines,expect):
 stats[kind]+=1
 if value is None:assert line=="unresolved";continue
 tag,typ,v,*trace=line.split("\t");assert tag=="bound_result" and typ=="boolean" and int(v)==value
 if goals:
  assert len(trace)==3 and trace[-1]=="and:1:2:1"
  for goal,tr in zip(goals,trace[:2]):
   parts=tr.split(":");assert parts[:2]==["fact","1"] and len(parts)>2
   p,x,y=goal;cur=x
   for i,rec in enumerate(parts[2:]):
    assert rec.startswith("+");rid=int(rec[1:]);assert 0<=rid<len(records)
    op,a,b=records[rid];assert op==(p if i==0 else 279) and a==cur;cur=b;stats["witnesses"]+=1
   assert cur==y
 else:
  assert len(trace)==6
  a,b,c=[int(trace[i].split(":")[1]) for i in (0,1,3)]
  assert trace[2]==f"add:1:2:{a+b}" and trace[4]==f"mul:3:4:{(a+b)*c}" and trace[5]==f"gt:5:1:{value}"
result={"counts":dict(stats),"output_sha256":hashlib.sha256(proc.stdout.encode()).hexdigest(),"projection_sha256":hashlib.sha256(Path(proj).read_bytes()).hexdigest()}
Path(out).write_text(json.dumps(result,sort_keys=True)+"\n")
print(result)

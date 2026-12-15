"""Plan on held-out maps with independently implemented environment dynamics."""
import collections,random,subprocess,sys,tempfile
from pathlib import Path
binary,models=sys.argv[1:]
rng=random.Random(2026121506)
delta={"east":(1,0),"west":(-1,0),"north":(0,1),"south":(0,-1)}
def oracle(w,h,start,goal,blocked):
 q=collections.deque([(start,0)]);seen={start}
 while q:
  p,n=q.popleft()
  if p==goal:return n
  for dx,dy in delta.values():
   v=(p[0]+dx,p[1]+dy)
   if 0<=v[0]<w and 0<=v[1]<h and v not in blocked and v not in seen:
    seen.add(v);q.append((v,n+1))
 return None
def encode(w,h,start,goal,budget,blocked):
 return " ".join(map(str,[w,h,*start,*goal,budget,len(blocked),*(a for p in sorted(blocked) for a in p)]))
cases=[]
for i in range(120):
 w,h=rng.randint(4,12),rng.randint(4,12)
 start=(0,0);goal=(w-1,h-1)
 blocked={(x,y) for x in range(w) for y in range(h) if rng.random()<.30}-{start,goal}
 cases.append((w,h,start,goal,blocked,oracle(w,h,start,goal,blocked)))
def run(budget):
 cmd="\n".join(encode(w,h,s,g,budget,b) for w,h,s,g,b,_ in cases)+"\nexit\n"
 r=subprocess.run([binary,"world-plan",models],input=cmd,text=True,capture_output=True,check=True)
 lines=r.stdout.splitlines();assert len(lines)==len(cases)
 counts=collections.Counter()
 for (w,h,s,g,blocked,d),line in zip(cases,lines):
  status,used,*actions=line.split("\t");assert int(used)<=budget
  counts[status]+=1
  if status=="budget":assert budget<10000 and not actions;continue
  if d is None:assert status=="no_path" and not actions;continue
  assert status=="planned" and len(actions)==d
  p=s
  for a in actions:
   dx,dy=delta[a];p=(p[0]+dx,p[1]+dy)
   assert 0<=p[0]<w and 0<=p[1]<h and p not in blocked
  assert p==g
 print("world plans",budget,dict(counts))
run(10000);run(32)
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/"world.tsv";s=(Path(models)/"world.tsv").read_text()
 # One contradictory observation in a previously unanimous action.
 rows=s.splitlines()
 for i,l in enumerate(rows):
  if l.startswith("east\t0\t"):
   x=l.split("\t");x[-1]="17";rows[i]="\t".join(x)
 p.write_text("\n".join(rows)+"\n")
 r=subprocess.run([binary,"world-plan",d],input="4 4 0 0 3 3 1000 0\nexit\n",text=True,capture_output=True,check=True)
 assert r.stdout.startswith("unknown\t")
 print("conflicting learned transition abstention PASS")

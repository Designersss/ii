"""Laboratory only: learn text prototypes, bounded skills and observed dynamics.
No external pretrained model. All examples generated or authored; facts are
from the already pinned CC0 projection. Runtime never calls this script.
"""
import collections,itertools,json,math,random,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
LIMIT=10**9
# Templates are labeled demonstrations, not dispatch rules. Slots are typed.
# Test paraphrases below are not used in fitting the classifier.
TRAIN={
 "ask31":["is E an instance of E ?","is E a E ?","does E belong to the class E ?","is E classified as E ?"],
 "ask279":["is E a subclass of E ?","is the class E a kind of E ?","does the type E inherit from E ?","is E a subtype of E ?"],
 "add":["what is N plus N ?","add N and N","sum N with N","what is N + N ?"],
 "sub":["what is N minus N ?","subtract N by N","compute N - N","difference of N and N"],
 "rsub":["subtract N from N","take N away from N","deduct N from N"],
 "mul":["what is N times N ?","multiply N by N","calculate N * N","product of N and N"],
 "reject_num":["divide N by N","convert N and N into Spanish","compare N with N","which is larger N or N ?"],
 "reject_entity":["describe E and E","what connects E with E ?","translate E into E"],
 "skill_quote":["shipping quote for N and N","compute shipping quote with N and N","what is the shipping quote for N , N ?"],
 "skill_square":["square difference of N and N","compute squared difference for N and N","what is the square difference between N and N ?"],
 "skill_double":["double combined value of N and N","compute double sum of N and N","what is twice the sum of N and N ?"],
}
# Directions and obstacle flag are task inputs, not learned transition deltas.
for action in ("east","west","north","south"):
 for obstacle in ("free","blocked"):
  TRAIN["world_"+action+"_"+obstacle]=[
   f"from N , N move {action} on {obstacle} ground",
   f"predict position after moving {action} from N , N with {obstacle} path",
   f"at N , N what happens if the {action} path is {obstacle} ?"]
# Expanded development demonstrations after inspecting the initial pilot.
# The initial test becomes a regression suite, not a held-out evaluation.
TRAIN["add"] += ["please compute the sum of N and N", "add N to N please"]
TRAIN["sub"] += ["find the difference of N and N", "calculate N minus N"]
TRAIN["rsub"] += ["please subtract N from N"]
TRAIN["mul"] += ["find the product of N and N"]
TRAIN["ask31"] += ["can E be a member of E ?"]
TRAIN["ask279"] += ["can E be a subclass of E ?"]
TRAIN["skill_quote"] += ["calculate the shipping quote for N and N"]
TRAIN["skill_square"] += ["find the square difference of N and N"]
TRAIN["skill_double"] += ["find the double combined value of N and N"]
# Typed tokenization is identical to the native implementation for ASCII text;
# non-ASCII entity-label bytes are preserved, not Unicode case-folded.
LOW=str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz")
def ascii_lower(s):return s.translate(LOW)
def tokens(s):
 return re.findall(r"-?\d+(?![\w])|[a-z0-9_\u0080-\U0010ffff]+|[+*?.,!\-]",ascii_lower(s))
def features(t):
 t=["^"]+t+["$"]
 return collections.Counter(["u:"+x for x in t]+["b:"+a+"|"+b for a,b in zip(t,t[1:])])
def mask_template(s):
 return ["@e" if x=="e" else "@n" if x=="n" else x for x in tokens(s)]
docs={k:[features(mask_template(s)) for s in v] for k,v in TRAIN.items()}
df=collections.Counter()
for rows in docs.values():
 for f in rows:df.update(f.keys())
count=sum(map(len,docs.values()))
idf={f:math.log((count+1)/(n+1))+1 for f,n in df.items()}
def normalize(d):
 norm=math.sqrt(sum(v*v for v in d.values()))
 return {k:v/norm for k,v in d.items()} if norm else {}
with (OUT/"semantic.tsv").open("w") as f:
 f.write("II-SEM-1\n")
 for x,v in sorted(idf.items()):f.write(f"I\t{x}\t{v:.12g}\n")
 for cls,rows in sorted(docs.items()):
  total=collections.Counter()
  for row in rows:total.update(normalize({k:v*idf[k] for k,v in row.items()}))
  for k,v in sorted(normalize(total).items()):f.write(f"W\t{cls}\t{k}\t{v:.12g}\n")
# Pinned labels are dictionaries, not inferred semantic facts.
labels=json.loads((ROOT/"prototype/v0.1/language/labels.json").read_text())
group=collections.defaultdict(list)
for i,s in labels.items():
 t=tuple(tokens(s))
 if t and len(t)<=12 and not any(re.fullmatch(r"-?\d+",x) for x in t):group[t].append((int(i),s))
usable={i:s for t,items in group.items() if len(items)==1 for i,s in items}
with (OUT/"labels.tsv").open("w") as f:
 f.write("II-LABEL-1\n")
 for t,items in sorted(group.items()):
  # Ambiguous labels retained with ID zero, forcing abstention.
  f.write(f"{items[0][0] if len(items)==1 else 0}\t{' '.join(t)}\n")
# Restricted program synthesis: training examples only; deterministic search
# by number of operators; dedup by observed behavior. Independent validation
# rejects a candidate, never selects from validation labels.
OPS=("+","-","*")
ATOMS=("a","b","-2","-1","0","1","2","3")
def synth(examples):
 ins=[(a,b) for a,b,_ in examples];target=tuple(v for _,_,v in examples)
 levels=[];seen=set()
 def push(level,program,values):
  if any(abs(v)>LIMIT for v in values) or values in seen:return
  seen.add(values);level[values]=program
 base={}
 for atom in ATOMS:
  v=tuple(a if atom=="a" else b if atom=="b" else int(atom) for a,b in ins)
  push(base,(atom,),v)
 levels.append(base)
 if target in base:return base[target],len(seen)
 for n in range(1,4):
  level={}
  for k in range(n):
   for av,ap in levels[k].items():
    for bv,bp in levels[n-1-k].items():
     for op in OPS:
      if op=="+":v=tuple(a+b for a,b in zip(av,bv))
      elif op=="-":v=tuple(a-b for a,b in zip(av,bv))
      else:v=tuple(a*b for a,b in zip(av,bv))
      push(level,ap+bp+(op,),v)
  levels.append(level)
  if target in level:return level[target],len(seen)
 return None,len(seen)
def execute(program,a,b):
 stack=[]
 for x in program:
  if x in OPS:
   r=stack.pop();l=stack.pop();v=l+r if x=="+" else l-r if x=="-" else l*r
  else:v=a if x=="a" else b if x=="b" else int(x)
  if abs(v)>LIMIT:raise ValueError("range")
  stack.append(v)
 assert len(stack)==1
 return stack[0]
# Oracle functions are only used by laboratory dataset generator, never runtime.
ORACLES={"skill_quote":lambda a,b:a*b+2,"skill_square":lambda a,b:(a-b)**2,"skill_double":lambda a,b:2*(a+b)}
TRAIN_POINTS=[(-3,4),(1,5),(2,-2),(0,7),(4,2),(6,-1),(3,3),(7,0)]
VALID_POINTS=[(-8,3),(5,9),(0,0),(-2,-5),(11,4)]
with (OUT/"skills.tsv").open("w") as f:
 f.write("II-SKILL-1\n")
 for name,fn in ORACLES.items():
  train=[(a,b,fn(a,b)) for a,b in TRAIN_POINTS]
  program,n=synth(train);assert program is not None
  assert all(execute(program,a,b)==fn(a,b) for a,b in VALID_POINTS)
  f.write(f"{name}\t1\t{len(train)}\t{len(VALID_POINTS)}\t{' '.join(program)}\n")
  print("skill",name,"candidates",n,"program"," ".join(program),"validation",len(VALID_POINTS))
 # Deliberately underdetermined demonstration: training fits, held-out fails.
 amb,_=synth([(0,0,0),(1,0,1)])
 assert amb and execute(amb,2,3)!=5
 print("underdetermined skill rejected on validation")
# Candidate revision is trained and validated separately; version one remains immutable.
revised=lambda a,b:a*b+3
program,n=synth([(a,b,revised(a,b)) for a,b in TRAIN_POINTS])
assert program and all(execute(program,a,b)==revised(a,b) for a,b in VALID_POINTS)
old=(OUT/"skills.tsv").read_text()
rows=old.splitlines()
rows=[f"skill_quote\t2\t{len(TRAIN_POINTS)}\t{len(VALID_POINTS)}\t{' '.join(program)}" if row.startswith("skill_quote\t") else row for row in rows]
(OUT/"skills-revised.tsv").write_text("\n".join(rows)+"\n")
print("skill revision validated", " ".join(program))
# World hypothesis: learn local relative transitions from observations.
# State features (action and obstacle) chosen by developer, dynamics learned.
DIRECTIONS={"east":(1,0),"west":(-1,0),"north":(0,1),"south":(0,-1)}
rng=random.Random(2026121504)
obs=collections.defaultdict(collections.Counter)
for action,(dx,dy) in DIRECTIONS.items():
 for blocked in (False,True):
  for _ in range(16):
   x,y=rng.randint(-8,8),rng.randint(-8,8)
   nx,ny=(x,y) if blocked else (x+dx,y+dy)
   obs[action,blocked][nx-x,ny-y]+=1
with (OUT/"world.tsv").open("w") as f:
 f.write("II-WORLD-1\n")
 for (action,blocked),counts in sorted(obs.items()):
  (dx,dy),n=counts.most_common(1)[0];total=sum(counts.values())
  assert n==total
  f.write(f"{action}\t{int(blocked)}\t{dx}\t{dy}\t{n}\t{total}\n")
# Distinct held-out utterance patterns and numeric inputs.
TEST={
 "add":["what is {a} plus {b} ?","please add {a} to {b}"],
 "sub":["calculate {a} minus {b}","what is {a} - {b} ?"],
 "rsub":["please deduct {a} from {b}","take {a} away from {b}"],
 "mul":["find the product of {a} and {b}","multiply {a} by {b} please"],
 "skill_quote":["what is the shipping quote with {a} and {b} ?","calculate shipping quote for {a} , {b}"],
 "skill_square":["find the squared difference between {a} and {b}","square difference for {a} , {b}"],
 "skill_double":["find twice the sum of {a} and {b}","double combined value for {a} , {b}"],
}
rng=random.Random(2026121505)
cases=[]
def case(text,goal,expected,kind):cases.append(dict(text=text,goal=goal,expected=expected,kind=kind))
for cls,patterns in TEST.items():
 fn=ORACLES.get(cls,{"add":lambda a,b:a+b,"sub":lambda a,b:a-b,"rsub":lambda a,b:b-a,"mul":lambda a,b:a*b}.get(cls))
 for i in range(24):
  a,b=rng.randint(-25,25),rng.randint(-25,25)
  if (a,b) in TRAIN_POINTS+VALID_POINTS:continue
  case(patterns[i%2].format(a=a,b=b),cls,str(fn(a,b)),"skill" if cls.startswith("skill") else "numeric")
for action,(dx,dy) in DIRECTIONS.items():
 for blocked in (False,True):
  for i in range(12):
   a,b=rng.randint(10,30),rng.randint(10,30);tag="blocked" if blocked else "free"
   text=[f"at {a} , {b} predict moving {action} on {tag} ground",f"from {a} , {b} what is the position after moving {action} with {tag} path ?"][i%2]
   case(text,"world_"+action+"_"+tag,f"{a if blocked else a+dx},{b if blocked else b+dy}","world")
triples={tuple(map(int,l.split()[:3])) for l in (ROOT/"experiments/R06-6d/projection.tsv").read_text().splitlines()}
adj=collections.defaultdict(set)
for p,x,y in triples:adj[p,x].add(y)
def reach(p,x):
 seen=set();todo=list(adj[p,x])
 while todo:
  n=todo.pop()
  if n not in seen:seen.add(n);todo.extend(adj[279,n]-seen)
 return seen
derived={(p,x,y) for p,x in list(adj) for y in reach(p,x)}-triples
# IDs and exact expected semantics are independent of text classifier. No
# facts used to fit semantic model; known-source factual evaluation only.
for kind,ts,k in [("fact_direct",triples,64),("fact_derived",derived,32)]:
 eligible=[t for t in sorted(ts) if t[1] in usable and t[2] in usable and t[1]!=t[2]]
 rng.shuffle(eligible)
 for p,x,y in eligible[:k]:
  a,b=usable[x],usable[y]
  text=f"can {a} be classified as {b} ?" if p==31 else f"is {a} a subtype of {b} ?"
  case(text,f"ask{p}:{x}:{y}","supported",kind)
# Explicit unsupported/ambiguous controls (not a general OOD benchmark).
for q in ["what is the capital of Sweden ?","tell me a joke","is Palace Bridge not a metal bridge ?","add 1 and 2 or 3","calculate 2 + 3 ? what is 4 * 5 ?","translate 7 and 9 into French","what is 7 divided by 3 ?","never add 2 and 3","what happens if I change history ?","is nonexistent entity an instance of cow ?"]:
 case(q,"unsupported","unsupported","ood")
(OUT/"test.jsonl").write_text("".join(json.dumps(c,ensure_ascii=False)+"\n" for c in cases))
fresh=[]
rng=random.Random(2026121507)
new_patterns={
 "add":"compute the sum of {a} and {b} please",
 "sub":"find {a} minus {b}",
 "rsub":"deduct {a} from {b} please",
 "mul":"calculate the product of {a} and {b}",
 "skill_quote":"find the shipping quote for {a} and {b}",
 "skill_square":"calculate the squared difference of {a} and {b}",
 "skill_double":"what is the double sum of {a} and {b} ?",
}
for cls,pat in new_patterns.items():
 fn=ORACLES.get(cls,{"add":lambda a,b:a+b,"sub":lambda a,b:a-b,"rsub":lambda a,b:b-a,"mul":lambda a,b:a*b}.get(cls))
 for _ in range(16):
  a,b=rng.randint(35,90),rng.randint(-90,-35)
  fresh.append(dict(text=pat.format(a=a,b=b),goal=cls,expected=str(fn(a,b)),kind="skill" if cls.startswith("skill") else "numeric"))
for action,(dx,dy) in DIRECTIONS.items():
 for blocked in (False,True):
  for _ in range(8):
   a,b=rng.randint(35,90),rng.randint(-90,-35);tag="blocked" if blocked else "free"
   fresh.append(dict(text=f"predict position from {a} , {b} after moving {action} with {tag} path",goal="world_"+action+"_"+tag,expected=f"{a if blocked else a+dx},{b if blocked else b+dy}",kind="world"))
seen_goals={c["goal"] for c in cases}
eligible=[t for t in sorted(triples|derived) if t[1] in usable and t[2] in usable and t[1]!=t[2] and f"ask{t[0]}:{t[1]}:{t[2]}" not in seen_goals]
rng.shuffle(eligible)
for p,x,y in eligible[:100]:
 text=f"can {usable[x]} be classified as {usable[y]} ?" if p==31 else f"does the class {usable[x]} inherit from {usable[y]} ?"
 fresh.append(dict(text=text,goal=f"ask{p}:{x}:{y}",expected="supported",kind="fact_derived" if (p,x,y) in derived else "fact_direct"))
for text in ["what is 12 modulo 5 ?","calculate 7 / 4","what is the quotient of 6 and 2 ?","convert 21 and 7 into euros","find 9 and 4 squared together","could 9 and 3 be exponentiated ?","add 1.5 and 2","what is 3 + 4 ? multiply 8 by 2","is Palace Bridge not a metal bridge ?","how old is Palace Bridge ?"]:
 fresh.append(dict(text=text,goal="unsupported",expected="unsupported",kind="ood"))
(OUT/"fresh.jsonl").write_text("".join(json.dumps(c,ensure_ascii=False)+"\n" for c in fresh))
print("fresh synthetic",collections.Counter(c["kind"] for c in fresh))
print("semantic demonstrations",count,"feature_count",len(idf),"labels",len(usable),"world observations",sum(sum(c.values()) for c in obs.values()),"test",collections.Counter(c["kind"] for c in cases))

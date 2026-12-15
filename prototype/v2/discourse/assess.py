"""Resolve only immediate prior explicit groups, then run isolated native memory.
Gold is used solely to score answers and support. No cross-story state."""
import collections,json,subprocess,sys,hashlib,time
from pathlib import Path
def run(rows,mode,binary):
 commands=[];expected=[];state={};antecedent=None;gold=[];counts=collections.Counter()
 for row in rows:
  i=row["id"]
  if i==1:
   commands.append("reset");state.clear();antecedent=None
  if "ask" in row:
   who=row["ask"] or "_";commands.append("ask "+who)
   expected.append(state.get(who));gold.append((row["gold"],row["support"]));continue
  ev=row["event"];resolved=None
  if ev and (mode!="learned" or ev["learned"]):
   actors=ev["actors"];ref=0
   if len(actors)==1 and actors[0].lower() in ("he","she","they"):
    plural=actors[0].lower()=="they"
    if mode!="no-link" and antecedent and (len(antecedent[0])>1)==plural:
     actors,ref=antecedent;resolved=(actors,ref,ev["place"])
   else:
    antecedent=(actors,i);resolved=(actors,0,ev["place"])
  if not resolved:
   commands.append(f"clear {i}");state.clear();antecedent=None;counts["unresolved"]+=1;continue
  actors,ref,place=resolved
  commands.append(f"move {i} {ref} {place} {len(actors)} "+" ".join(actors))
  for a in actors:state[a]=(place,([ref] if ref else [])+[i])
  counts["events"]+=1;counts["linked"]+=bool(ref)
 start=time.perf_counter()
 p=subprocess.run([binary],input="\n".join(commands)+"\nexit\n",text=True,capture_output=True,check=True)
 wall=time.perf_counter()-start;lines=p.stdout.splitlines();assert len(lines)==len(expected)
 raw=[]
 for exp,(answer,support),line in zip(expected,gold,lines):
  if exp is None:
   assert line=="unknown";counts["refused"]+=1;raw.append("R");continue
  status,value,ids=line.split("\t");ids=list(map(int,ids.split(",")))
  assert status=="hypothesis" and (value,ids)==exp
  correct=value==answer;proof=sorted(ids)==sorted(support)
  counts["correct" if correct else "wrong"]+=1;counts["correct_with_support"]+=correct and proof
  raw.append("C" if correct and proof else "c" if correct else "W")
 counts["questions"]=len(gold)
 print(mode,dict(counts),"native_batch_s",round(wall,6),flush=True)
 return dict(counts), "".join(raw),hashlib.sha256(p.stdout.encode()).hexdigest()
def main(root,binary,out):
 result={}
 for task in (11,13):
  rows=[json.loads(l) for l in (Path(root)/f"qa{task}.jsonl").read_text().splitlines()]
  print("task",task)
  result[str(task)]={mode:run(rows,mode,binary) for mode in ("no-link","syntax","learned")}
 Path(out).write_text(json.dumps(result,sort_keys=True)+"\n")
if __name__=="__main__":main(*sys.argv[1:])

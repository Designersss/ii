"""Full text-to-native-task regression. No tuning on evaluation labels."""
import collections,json,subprocess,sys,time,statistics
from pathlib import Path
binary,snapshot,models,dataset,raw=sys.argv[1:]
data=[json.loads(l) for l in (Path(models)/dataset).read_text().splitlines()]
cmd="".join(c["text"]+"\n" for c in data)+"exit\n"
start=time.perf_counter_ns()
p=subprocess.run([binary,"chat",snapshot,models],input=cmd,text=True,capture_output=True,check=True)
elapsed=time.perf_counter_ns()-start
lines=p.stdout.splitlines();assert len(lines)==len(data)
counts=collections.defaultdict(collections.Counter)
errors=[];record=[]
for i,(c,line) in enumerate(zip(data,lines)):
 status,goal,value,score,margin,evidence=line.split("\t")
 kind=c["kind"];r=counts[kind];r["all"]+=1
 if c["goal"]=="unsupported":
  correct=status=="unsupported"
 else:
  correct=goal==c["goal"] and value==c["expected"] and status==("predicted" if kind=="world" else "supported")
 record.append({"i":i,"kind":kind,"status":status,"goal":goal,"value":value,"correct":correct,"score":score,"margin":margin})
 if correct:r["correct"]+=1
 elif status=="unsupported" and kind!="ood":r["refused"]+=1
 else:r["wrong"]+=1
 if not correct:
  errors.append({"case":c,"status":status,"goal":goal,"value":value,"score":score,"margin":margin})
 if correct and kind.startswith("fact"):assert "wikidatatools@" in evidence
for k,r in sorted(counts.items()):print(k,dict(r))
print("total",dict(sum(counts.values(),collections.Counter())),"batch_wall_ms",elapsed/1e6)
for e in errors[:16]:print("error",json.dumps(e,ensure_ascii=False))
print("error_count",len(errors))
Path(raw).write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in record))
# Revision and rollback across separate immutable model loads.
if dataset!="test.jsonl":sys.exit(0)
q="shipping quote for 2 and 3\ndouble combined value of 2 and 3\nexit\n"
def outputs(revised):
 a=[binary,"chat",snapshot,models]
 if revised:a.append(str(Path(models)/"skills-revised.tsv"))
 r=subprocess.run(a,input=q,text=True,capture_output=True,check=True)
 return [l.split("\t") for l in r.stdout.splitlines()]
old=outputs(False);new=outputs(True);back=outputs(False)
assert old[0][2]=="8" and new[0][2]=="9" and old[1][2]==new[1][2]=="10" and old==back
assert "skill-version=1" in old[0][5] and "skill-version=2" in new[0][5]
print("skill revision, unrelated retention, rollback PASS")

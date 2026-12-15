"""Parity of predicted frame/role graphs and native memory; gold only scores joins."""
import collections, itertools,json,subprocess,sys,hashlib,time
from pathlib import Path
from semantic import Model
def joins(edges):
 by_head=collections.defaultdict(list)
 for p,i,l in sorted(edges):by_head[i].append((p,l))
 return {(p,q,i,l,r) for i,a in by_head.items() for (p,l),(q,r) in itertools.combinations(a,2) if p<q}
def main(root,binary,out):
 root=Path(root);model=Model(root)
 rows=list(map(json.loads,(root/"test.jsonl").read_text().splitlines()))
 expected=[];lines=[];counts=collections.Counter();t=time.perf_counter()
 for row in rows:
  ts=row["tokens"];f,r=model.scored(ts);n=len(ts) if len(ts)<=100 else 0
  fm={(p,s) for p,s,m in f};rl={(p,i,l) for p,i,l,m in r if m>=.5}
  j=joins(rl)
  lines.append(" ".join([str(n),str(len(fm)),str(len(rl)),*(str(x) for a in sorted(fm) for x in a),*(str(x) for a in sorted(rl) for x in a)]))
  expected.append((fm,rl,j))
  counts["frames"]+=len(fm);counts["edges"]+=len(rl);counts["joins"]+=len(j)
  # Gold join metrics restricted to completely aligned sentences; compare
  # predicate sense AND both head-role edges, no coreference/causal inference.
  if row["aligned"]:
   gf=dict(row["frames"]);gold=joins({tuple(x) for x in row["roles"]})
   pred=dict(fm);counts["aligned_sent"]+=1;counts["gold_join"]+=len(gold);counts["pred_join"]+=len(j)
   counts["join_tp"]+=len(j&gold)
   counts["joint_sense_tp"]+=sum(pred.get(p)==gf.get(p) and pred.get(q)==gf.get(q) for p,q,i,l,r in j&gold)
 elapsed=time.perf_counter()-t
 start=time.perf_counter()
 p=subprocess.run([binary],input="\n".join(lines)+"\nexit\n",text=True,capture_output=True,check=True)
 wall=time.perf_counter()-start
 actual=p.stdout.splitlines();assert len(actual)==len(rows)
 for row,exp,line in zip(rows,expected,actual):
  status,*fields=line.split("\t");assert status=="hypotheses_only"
  f=set();r=set();j=set();v=None
  for x in fields:
   a=x.split(",")
   if a[0]=="F":f.add((int(a[1]),a[2]))
   elif a[0]=="R":r.add((int(a[1]),int(a[2]),a[3]))
   elif a[0]=="J":j.add((int(a[1]),int(a[2]),int(a[3]),a[4],a[5]))
   elif a[0]=="V":v=int(a[1])
   else:raise ValueError(a)
  assert (f,r,j)==exp,(row["id"],line)
  assert v is not None and v==2*len(r)+2*len(j)
  counts["witness_checks"]+=v
 counts["sentences"]=len(rows)
 # Invalid protocol must exit nonzero, and separate empty sentence has no carry-over.
 for bad in ["2 1 1 0 test.01 1 0 ARG0","2 1 2 0 test.01 0 1 ARG0 0 1 ARG0","2 1 0 2 test.01","2 0 0 extra","101 0 0"]:
  q=subprocess.run([binary],input=bad+"\n",text=True,capture_output=True)
  assert q.returncode!=0 and not q.stdout
 print("bridge parity",dict(counts))
 print("bridge output sha256",hashlib.sha256(p.stdout.encode()).hexdigest())
 print("inference_s",round(elapsed,3),"native_batch_s",round(wall,6),"protocol controls=5 PASS")
 Path(out).write_text(json.dumps({"counts":dict(counts),"native_sha256":hashlib.sha256(p.stdout.encode()).hexdigest()},sort_keys=True)+"\n")
if __name__=="__main__":main(*sys.argv[1:])

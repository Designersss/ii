"""Gold-assisted structural diagnosis ONLY; not a deployable solver or accuracy claim."""
import collections,json,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from graph import Graph,schema,prefix,signature,evaluate
w,d=map(Path,sys.argv[1:]);model=Graph(w/"graph.npz")
refs={r["id"]:r for r in map(json.loads,(d/"dev.jsonl").read_text().splitlines())}
counts=collections.Counter();conf=collections.Counter();sizes=[]
for row in map(json.loads,(d/"examples.jsonl").read_text().splitlines()):
 if row["split"]!="dev":continue
 counts["extracted"]+=1
 ref=refs[row["row"]];g=schema(ref["question"]);code=prefix(" ".join(row["program"]))
 if not g or code is None:continue
 nums,rf,pf=g;n=len(nums)
 if any(t<8 and t>=n for t in code):continue
 gold=Fraction(ref["gold"])
 if evaluate(code,nums)!=gold:continue
 counts["usable"]+=1
 r,p=signature(code,n);a=model.a
 rel=model.rel.predict(rf).argmax(1);pair=model.pair.predict(pf).argmax(1)
 counts["rel_correct"]+=int((r==rel).sum());counts["rel_total"]+=len(r)
 counts["pair_correct"]+=int((p==pair).sum());counts["pair_total"]+=len(p)
 counts["pair_nonzero_correct"]+=int(((p==pair)&(p!=0)).sum());counts["pair_nonzero_total"]+=int((p!=0).sum())
 for x,y in zip(p,pair):conf[int(x),int(y)]+=1
 codes=a["codes"+str(n)];rs=a["r"+str(n)];ps=a["p"+str(n)];prior=a["prior"+str(n)]
 match=np.nonzero(np.all(rs==r,axis=1)&np.all(ps==p,axis=1))[0]
 if len(match)==0:continue
 counts["signature_covered"]+=1;sizes.append(len(match))
 answers=[]
 for i in sorted(match,key=lambda i:(-prior[i],int(i))):
  c=tuple(int(x) for x in codes[i] if x>=0);v=evaluate(c,nums)
  if c==tuple(code):counts["exact_program_covered"]+=1
  if v is not None:answers.append(v)
 if not answers:continue
 counts["gold_signature_executable"]+=1
 counts["gold_signature_has_answer"]+=gold in answers
 counts["gold_signature_unique_value"]+=len(set(answers))==1
 counts["gold_signature_prior_top_correct"]+=answers[0]==gold
 counts["gold_signature_multiple_values"]+=len(set(answers))>1
print("gold-assisted diagnosis (not deployable)",dict(counts))
print("candidate counts per covered signature p50/p95/max",np.percentile(sizes,[50,95]).tolist(),max(sizes))
print("pair confusion",sorted((a,b,n) for (a,b),n in conf.items()))

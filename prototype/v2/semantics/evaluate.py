"""Raw-text pipeline with alignment used exclusively for scoring.
Gold totals include unaligned heads; all predictions, including unaligned, count.
"""
import collections,json,sys,time,hashlib
from pathlib import Path
from semantic import Model,Graph
THRESHOLDS=(0.,.5,1.,1.5,2.,3.,4.,5.)
def metric(tp,p,g):
 return {"tp":tp,"pred":p,"gold":g,"precision":round(tp/p,6) if p else 0.,"recall":round(tp/g,6) if g else 0.,"f1":round(2*tp/(p+g),6) if p+g else 0.}
def run(root,split):
 root=Path(root);model=Model(root);rows=list(map(json.loads,(root/(split+".jsonl")).read_text().splitlines()))
 if split=="dev":thresholds=THRESHOLDS
 else:
  selection=json.loads((root/"selection.json").read_text())
  thresholds=tuple(sorted({t for t in (selection["threshold"],selection["high_precision_threshold"]) if t is not None}))
 config=["baseline"]+list(map(str,thresholds));totals={k:collections.Counter() for k in config}
 domains=collections.defaultdict(collections.Counter);records=[];start=time.perf_counter()
 for row in rows:
  ts=row["tokens"];gold_f=dict(row["frames"]);gold_r={tuple(x) for x in row["roles"]}
  gold_heads=collections.defaultdict(set)
  for p,i,r in gold_r:gold_heads[p,r].add(i)
  f,r=model.scored(ts);bf,br=model.scored(ts,True)
  z={"id":row["id"],"results":{}}
  for k in config:
   frames,roles=(bf,br) if k=="baseline" else (f,[x for x in r if x[3]>=float(k)])
   fm={p:s for p,s,m in frames};rl={(p,i,l) for p,i,l,m in roles}
   tp_pred=len(set(fm)&set(gold_f));tp_frame=sum(gold_f.get(p)==s for p,s in fm.items())
   role_tp=len(rl&gold_r)
   end_tp=sum(fm.get(p)==gold_f.get(p) for p,i,l in rl&gold_r)
   # Complete frame with exact all mapped roles, counted only if row fully aligned.
   complete=sum(row["aligned"] and gold_f.get(p)==s and {x for x in rl if x[0]==p}=={x for x in gold_r if x[0]==p} for p,s in fm.items())
   graph=Graph(ts,frames,roles);query=sum(set(graph.lookup(p,l)["heads"])==heads for (p,l),heads in gold_heads.items())
   c=collections.Counter(pred_tp=tp_pred,frame_tp=tp_frame,frame_pred=len(fm),frame_gold=row["gold_frames"],role_tp=role_tp,end_tp=end_tp,role_pred=len(rl),role_gold=row["gold_roles"],complete=complete,query_exact=query,query_total=len(gold_heads))
   totals[k]+=c;z["results"][k]=dict(c)
   if split=="test":
    domain=row["id"].split("-")[0].split("_")[0];domains[domain,k]+=c
  records.append(z)
 def report(c):
  return dict(predicate=metric(c["pred_tp"],c["frame_pred"],c["frame_gold"]),frame=metric(c["frame_tp"],c["frame_pred"],c["frame_gold"]),role=metric(c["role_tp"],c["role_pred"],c["role_gold"]),event_role=metric(c["end_tp"],c["role_pred"],c["role_gold"]),complete=c["complete"],complete_denominator=c["frame_gold"],query_exact=c["query_exact"],query_total=c["query_total"])
 results={k:report(c) for k,c in totals.items()}
 for k,res in results.items():print(split,k,json.dumps(res,separators=(",",":")),flush=True)
 if split=="dev":
  best=max(thresholds,key=lambda t:(results[str(t)]["event_role"]["f1"],-t))
  gate=[t for t in thresholds if results[str(t)]["event_role"]["precision"]>=.90 and results[str(t)]["event_role"]["tp"]>=100]
  decision={"threshold":best,"high_precision_threshold":min(gate) if gate else None,"promoted":False}
  (root/"selection.json").write_text(json.dumps(decision,sort_keys=True)+"\n")
  print("selection",decision)
 else:
  for (domain,k),c in sorted(domains.items()):
   print("domain",domain,k,json.dumps(report(c),separators=(",",":")))
 (root/(split+"-results.json")).write_text(json.dumps(results,sort_keys=True)+"\n")
 (root/(split+"-metrics.jsonl")).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in records))
 print("wall_s",round(time.perf_counter()-start,3),"sentences",len(rows),flush=True)
if __name__=="__main__":run(*sys.argv[1:])

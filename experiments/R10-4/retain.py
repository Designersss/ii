"""R10.4: bounded alias extension without replay; external raw coverage."""
import copy, importlib.util, json, sys
from pathlib import Path
from time import perf_counter_ns
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("learner",root.parent/"R10-2/learner.py")
L=importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
def check(b,msg):
    if not b: raise ValueError(msg)
def extend(model, examples):
    m=copy.deepcopy(model)
    for r in examples:
        t,k=L.split(r["text"])
        check(t is not None and str(k) in m["layouts"],"layout")
        novel=0
        for role,pos,value in zip(L.ROLES,m["layouts"][str(k)],r["frame"]):
            token=t[pos]; binding=[role,value]
            if token in m["lexicon"]: check(m["lexicon"][token]==binding,"conflict")
            else:
                check(role=="entity","entity only");m["lexicon"][token]=binding;novel+=1
        check(novel==1,"one new entity alias")
        check(L.predict(m,r["text"])==r["frame"],"example")
    return m
def main():
    mode,base,data,extra,output=sys.argv[1:]
    m=json.loads(Path(base).read_text()); d=Path(data)
    if mode=="write":
        train=L.rows(d/"train.jsonl"); aliases={}
        for tok,(role,v) in sorted(m["lexicon"].items()):
            if role=="entity": aliases[tok]="alias_"+str(v)
        lessons=[]
        for tok,alias in aliases.items():
            r=next(r for r in train if tok in r["text"].split())
            lessons.append({"text":" ".join(alias if w==tok else w for w in r["text"].split()),"frame":r["frame"]})
        start=perf_counter_ns();n=extend(m,lessons);dt=perf_counter_ns()-start
        check(all(n["lexicon"][k]==v for k,v in m["lexicon"].items()),"old map")
        bad=dict(lessons[0],frame=[*lessons[0]["frame"][:3],not lessons[0]["frame"][3]])
        try:extend(m,[bad])
        except ValueError:pass
        else:raise ValueError("conflict accepted")
        L.dump(output,n); print(f"alias_lessons={len(lessons)} old_bindings={len(m['lexicon'])} new_bindings={len(n['lexicon'])} extend_ns={dt} state_bytes={Path(output).stat().st_size} conflict_rejected=PASS")
    elif mode=="read":
        n=json.loads(Path(extra).read_text())
        aliases={tok:"alias_"+str(v) for tok,(role,v) in m["lexicon"].items() if role=="entity"}
        # Predictions generated before reading gold, scorer separate in run.sh.
        inputs=L.rows(d/"test-inputs.jsonl")
        old=[];new=[];cold=[]
        for r in inputs:
            s=r["text"];t=" ".join(aliases.get(w,w) for w in s.split())
            old.append({"id":r["id"],"frame":L.predict(n,s)})
            new.append({"id":r["id"],"frame":L.predict(n,t)})
            cold.append({"id":r["id"],"frame":L.predict(m,t)})
        for label,items in [("old",old),("alias",new),("cold",cold)]:
            Path(output+"-"+label+".jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
        print("reloaded_state_bytes="+str(Path(extra).stat().st_size))
    elif mode=="external":
        # Only first field (raw sentence) is input. No gold conversion or score.
        lines=Path(extra).read_text().splitlines(); answers=0
        for row in lines:
            fields=row.split("\t");check(len(fields)==3,"COGS format")
            answers+=L.predict(m,fields[0]) is not None
        print(f"COGS_dev_raw_rows={len(lines)} accepted={answers} official_score=NOT_RUN")
    else: raise ValueError(mode)
if __name__=="__main__":main()

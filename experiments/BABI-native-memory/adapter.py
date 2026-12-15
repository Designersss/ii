"""Existing BABI language adapter -> native event frames, with paired reference."""
import importlib.util,json,sys
from pathlib import Path
p=Path(__file__).resolve().parent.parent/"BABI-event-memory/bridge.py"
spec=importlib.util.spec_from_file_location("bridge",p)
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
def export(model,src,frames,reference):
    saved=json.loads(Path(model).read_text());bridge=B.Bridge(saved["state"],saved["lexical"])
    current=None;rows=[]
    with open(frames,"w") as out:
        for story,i,s,query in json.loads(Path(src).read_text()):
            if story!=current:mem=B.Memory();current=story
            f=bridge.adapted(s,query)
            if query:
                z=mem.answer(f)
                rows.append((story,i,z))
                # Unsupported queries receive explicit invalid frame, preserving denominator.
                f=f if f is not None else ("*","*","*")
            elif f is not None:mem.add(i,f)
            else:continue
            print("Q" if query else "F",story,i,*("*" if x is None else x for x in f),sep="\t",file=out)
    B.P.dump(reference,rows)
def score(src,native,reference):
    gold=[(story,i,a,sup) for story,i,s,a,sup in B.records(src) if a is not None]
    ref=json.loads(Path(reference).read_text());pred=[]
    for line in Path(native).read_text().splitlines():
        story,i,a,n=line.split("\t");pred.append((int(story),int(i),None if a=="-" else {"answer":a,"source":int(n)}))
    assert len(gold)==len(ref)==len(pred)
    counts={"exact":0,"wrong":0,"refused":0,"support_match":0,"paired_identical":0}
    for (story,i,a,sup),(s,j,z),(rs,rj,rz) in zip(gold,pred,ref):
        assert (story,i)==(s,j)==(rs,rj)
        assert z==rz,("native mismatch",story,i,z,rz)
        counts["paired_identical"]+=1
        counts["refused" if z is None else "exact" if z["answer"].lower()==a.lower() else "wrong"]+=1
        if z is not None and z["source"] in sup:counts["support_match"]+=1
    print(counts)
if __name__=="__main__":
    if sys.argv[1]=="export":export(*sys.argv[2:])
    else:score(*sys.argv[2:])

"""R10.2: supervised factorized lexicon; no generator, seed or gold dependency."""
import argparse
import itertools
import json
from pathlib import Path
from time import perf_counter_ns

MARKERS = {"affirm", "deny"}  # known segmentation cue, not known polarity
ROLES = ("relation", "entity", "entity", "polarity")

def rows(path):
    return [json.loads(s) for s in Path(path).read_text().splitlines()]

def dump(path, obj):
    Path(path).write_text(json.dumps(obj, sort_keys=True, separators=(",", ":"))+"\n")

def split(text):
    t = text.split()
    positions = [i for i, w in enumerate(t) if w in MARKERS]
    return (t, positions[0]) if len(t)==4 and len(positions)==1 else (None,None)

def fit(examples, mode):
    if mode == "empty":
        return {"mode": mode}
    if mode == "memorize":
        d = {}
        for r in examples:
            w = r["text"]
            f = r["frame"]
            if w in d and d[w] != f:
                raise ValueError("conflicting duplicate")
            d[w] = f
        return {"mode": mode, "table":d}
    groups = {}
    for r in examples:
        t, k = split(r["text"])
        f = r["frame"]
        if t is None or len(f)!=4 or type(f[3]) is not bool:
            raise ValueError("unsupported training example")
        groups.setdefault(k, []).append((t,f))
    # A hypothesis assigns a token position to each semantic slot.
    # Entities share one lexicon regardless of subject/object role.
    choices = []
    for k, group in sorted(groups.items()):
        valid = []
        for perm in itertools.permutations(range(4)):
            if perm[3] != k:
                continue
            lex = {}
            consistent = True
            for t,f in group:
                for i,pos in enumerate(perm):
                    w=t[pos]
                    binding=[ROLES[i],f[i]]
                    if w in lex and lex[w]!=binding:
                        consistent=False
                        break
                    lex[w]=binding
                if not consistent:
                    break
            if consistent:
                valid.append((list(perm),lex))
        choices.append((k,valid))
    solutions=[]
    for combo in itertools.product(*(v for _,v in choices)):
        lex={}
        layouts={}
        ok=True
        for (k,_),(perm,local) in zip(choices,combo):
            if any(w in lex and lex[w]!=v for w,v in local.items()):
                ok=False
                break
            lex.update(local)
            layouts[str(k)]=perm
        if ok:
            solutions.append({"mode":mode,"lexicon":lex,"layouts":layouts})
    if len(solutions)!=1:
        raise ValueError("no unique consistent hypothesis")
    return solutions[0]

def predict(model,text):
    mode=model["mode"]
    if mode=="empty":
        return None
    if mode=="memorize":
        return model["table"].get(text)
    t,k=split(text)
    if t is None or str(k) not in model["layouts"]:
        return None
    result=[]
    for role,pos in zip(ROLES,model["layouts"][str(k)]):
        value=model["lexicon"].get(t[pos])
        if value is None or value[0]!=role:
            return None
        result.append(value[1])
    return result if result[1]!=result[2] else None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["fit","predict","check"])
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("third",nargs="?")
    a=p.parse_args()
    start=perf_counter_ns()
    if a.mode=="fit":
        model=fit(rows(a.first),a.third)
        dump(a.second,model)
        print(f"fit_ns={perf_counter_ns()-start} state_bytes={Path(a.second).stat().st_size}")
    elif a.mode=="predict":
        model=json.loads(Path(a.first).read_text())
        inputs=rows(a.second)
        start=perf_counter_ns()
        predictions=[{"id":r["id"],"frame":predict(model,r["text"])} for r in inputs]
        elapsed=perf_counter_ns()-start
        Path(a.third).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in predictions))
        print(f"predict_ns={elapsed} queries={len(inputs)}")
    else:
        model=json.loads(Path(a.first).read_text())
        examples=rows(a.second)
        assert all(predict(model,r["text"])==r["frame"] for r in examples)
        t=examples[0]["text"].split()
        for i in range(4):
            q=t.copy(); q[i]="never_seen"
            assert predict(model," ".join(q)) is None
        assert predict(model," ".join(t[:3])) is None
        assert predict(model," ".join(t+["extra"])) is None
        assert predict(model,"affirm affirm affirm affirm") is None
        bad=[dict(examples[0],frame=[*examples[0]["frame"][:3],not examples[0]["frame"][3]])]
        try:
            fit(examples+bad,"factorized")
        except ValueError:
            pass
        else:
            raise AssertionError("contradiction accepted")
        assert fit(list(reversed(examples)),"factorized")==model
        print("train_exact=%d controls=9 PASS"%len(examples))

if __name__=="__main__":
    main()

"""Deterministic R06 evaluation tasks; labels belong to the evaluator only."""
import argparse
import hashlib
import json
import random
from pathlib import Path

FAMILIES = ("affine", "quadratic", "cubic", "remainder", "sign_shift",
            "wide_affine", "floor", "alternating", "absolute", "clamp",
            "quartic", "mixed")
INITIAL = list(range(-30, -22))
POOL = list(range(-64, -30)) + list(range(-22, -8)) + list(range(9, 64))
VALIDATION = [-8, -7, -6, -5, 5, 6, 7, 8]
NEAR = list(range(-4, 5))


def value(family, p, x):
    a, b, c = p
    if family == "affine":
        return a*x+b
    if family == "quadratic":
        return a*(x-b)**2+c
    if family == "cubic":
        return a*x**3+b
    if family == "remainder":
        return a*((-1 if x < 0 else 1)*(abs(x) % (abs(b)+2)))+c
    if family == "sign_shift":
        return a*x+b+(c if x >= 0 else 0)
    if family == "wide_affine":
        return (10000*a+17)*x+100000*b+c
    if family == "floor":
        return a*(x//(abs(b)+2))+c
    if family == "alternating":
        return a*x+(b if x % 2 == 0 else c)
    if family == "absolute":
        return a*abs(x-b)+c
    if family == "clamp":
        return a*min(max(x,-abs(b)),abs(c))
    if family == "quartic":
        return a*x**4+b*x+c
    if family == "mixed":
        return a*x+b*(x % (abs(c)+2))
    raise ValueError(family)


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode()


def generate(seed):
    rng = random.Random(seed)
    examples = []
    for family in FAMILIES:
        for _ in range(4):
            p = [rng.choice([-7,-5,-3,-2,2,3,5,7]),
                 rng.choice([i for i in range(-19,20) if i]),
                 rng.choice([i for i in range(-23,24) if i])]
            far_negative = rng.sample(range(-128,-64),27)
            far_positive = rng.sample(range(64,128),28)
            test = sorted(far_negative + NEAR + far_positive)
            passive = sorted(rng.sample(POOL,14))
            examples.append((family,p,test,passive))
    rng.shuffle(examples)
    tasks, labels = [], []
    for i,(family,p,test,passive) in enumerate(examples,1):
        key = f"T{i:03d}"
        pairs = lambda xs: [[x,value(family,p,x)] for x in xs]
        tasks.append(dict(id=key, initial=pairs(INITIAL), pool=POOL,
                          passive=passive, validation=VALIDATION, test=test))
        labels.append(dict(id=key,family=family,parameters=p,
                           pool=pairs(POOL),validation=pairs(VALIDATION),test=pairs(test)))
    return tasks, labels


def check(tasks, labels):
    assert len(tasks) == len(labels) == 48
    assert len({t["id"] for t in tasks}) == 48
    fingerprints = set()
    for t,l in zip(tasks,labels,strict=True):
        assert t["id"] == l["id"]
        assert set(t) == {"id","initial","pool","passive","validation","test"}
        partitions = [[x for x,y in t["initial"]],t["pool"],t["validation"],t["test"]]
        assert [len(x) for x in partitions] == [8,103,8,64]
        assert len(set().union(*map(set,partitions))) == sum(map(len,partitions))
        assert len(set(t["passive"])) == 14 and set(t["passive"]) <= set(t["pool"])
        assert set(NEAR) <= set(t["test"])
        for name in ("pool","validation","test"):
            assert [x for x,y in l[name]] == t[name]
        for x,y in t["initial"]+l["pool"]+l["validation"]+l["test"]:
            assert type(y) is int and -(2**63) <= y < 2**63
            assert y == value(l["family"],l["parameters"],x)
        fingerprint = tuple(value(l["family"],l["parameters"],x) for x in range(-128,128))
        assert fingerprint not in fingerprints, "duplicate function in suite"
        fingerprints.add(fingerprint)
    return fingerprints


def self_test():
    assert value("remainder",[2,1,0],-5) == -4
    assert value("floor",[2,1,0],-5) == -4
    assert value("sign_shift",[2,1,3],0) == 4
    assert value("sign_shift",[2,1,3],-1) == -1
    assert value("clamp",[2,3,5],-10) == -6
    assert value("clamp",[2,3,5],10) == 10
    previous = set()
    for seed in (70601,70602):
        t,l = generate(seed)
        fingerprints = check(t,l)
        assert not previous & fingerprints, "duplicate function between suites"
        previous |= fingerprints
        assert (t,l) == generate(seed)
        print(f"seed={seed} tasks={len(t)} families={len(FAMILIES)} test_points={sum(len(x['test']) for x in t)}")
        print("tasks_sha256="+hashlib.sha256(encode(t)).hexdigest())
        print("labels_sha256="+hashlib.sha256(encode(l)).hexdigest())
    print("disjoint_splits=PASS distinct_functions=96 deterministic=PASS edge_controls=6 PASS")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--seed",type=int)
    p.add_argument("--out",type=Path)
    args = p.parse_args()
    if args.self_test:
        self_test()
    else:
        if args.seed is None or args.out is None:
            p.error("supply --seed and --out")
        tasks,labels = generate(args.seed)
        check(tasks,labels)
        args.out.mkdir(parents=True,exist_ok=False)
        (args.out/"tasks.json").write_bytes(encode(tasks))
        (args.out/"evaluator-labels.json").write_bytes(encode(labels))


if __name__ == "__main__":
    main()

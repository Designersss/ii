"""R10.1: deterministic curriculum fixtures; no learner is implemented here."""
import argparse
import hashlib
import itertools
import json
import random
from pathlib import Path

def require(condition, message):
    if not condition:
        raise ValueError(message)

def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n"
                            for r in rows), encoding="utf-8")

def read_jsonl(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]

def generate(seed, out):
    rng = random.Random(seed)
    entities = list(range(1, 13))
    relations = list(range(1, 4))
    names = [f"n{i:02}" for i in entities]
    verbs = [f"v{i:02}" for i in relations]
    rng.shuffle(names)
    rng.shuffle(verbs)
    names = dict(zip(entities, names))
    verbs = dict(zip(relations, verbs))
    groups = list(itertools.combinations(entities, 2))
    rng.shuffle(groups)
    partitions = {"train": groups[:40], "dev": groups[40:53], "test": groups[53:]}
    out.mkdir(parents=True, exist_ok=False)
    for split, pairs in partitions.items():
        rows = []
        for x, y in pairs:
            for a, b in [(x, y), (y, x)]:
                for r, sign, form in itertools.product(relations, (False, True), (0, 1)):
                    marker = "affirm" if sign else "deny"
                    tokens = ([names[a], marker, verbs[r], names[b]] if form == 0
                              else [names[b], verbs[r], marker, names[a]])
                    rows.append({"text": " ".join(tokens),
                                 "frame": [r, a, b, sign], "form": form})
        rng.shuffle(rows)
        if split != "train":
            for j in range(24):
                a, b = rng.sample(entities, 2)
                rows.append({"text": f"unknown{j:02} affirm {verbs[1]} {names[b]}",
                             "frame": None, "form": -1})
            rng.shuffle(rows)
        inputs = [{"id": f"{split}-{i:04}", "text": r["text"]} for i, r in enumerate(rows)]
        gold = [{"id": x["id"], "frame": r["frame"]} for x, r in zip(inputs, rows)]
        if split == "train":
            write_jsonl(out / "train.jsonl", [dict(x, frame=g["frame"]) for x, g in zip(inputs, gold)])
        else:
            write_jsonl(out / f"{split}-inputs.jsonl", inputs)
            write_jsonl(out / f"{split}-gold.jsonl", gold)
    verify(out)
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(out.glob("*.jsonl"))}
    (out / "manifest.json").write_text(json.dumps({"seed": seed, "sha256": manifest},
                                                      sort_keys=True, indent=2) + "\n")

def valid_frame(f):
    return f is None or (type(f) is list and len(f) == 4
        and all(type(x) is int for x in f[:3])
        and 1 <= f[0] <= 3 and 1 <= f[1] <= 12 and 1 <= f[2] <= 12
        and f[1] != f[2] and type(f[3]) is bool)

def verify(out):
    seen_pairs, seen_texts, seen_ids = set(), set(), set()
    for split, expected, pair_count in [("train", 960, 40), ("dev", 336, 13), ("test", 336, 13)]:
        if split == "train":
            rows = read_jsonl(out / "train.jsonl")
            require(all(set(r) == {"id", "text", "frame"} for r in rows), "train fields")
        else:
            inputs = read_jsonl(out / f"{split}-inputs.jsonl")
            gold = read_jsonl(out / f"{split}-gold.jsonl")
            require(len(inputs) == len(gold), "length")
            require(all(set(x) == {"id", "text"} and set(g) == {"id", "frame"}
                        and x["id"] == g["id"] for x, g in zip(inputs, gold)), "split alignment")
            rows = [dict(x, frame=g["frame"]) for x, g in zip(inputs, gold)]
        require(len(rows) == expected, "size")
        pairs, subjects, objects, rels, known = set(), set(), set(), set(), 0
        for row in rows:
            require(row["id"] not in seen_ids, "duplicate ID")
            seen_ids.add(row["id"])
            f = row["frame"]
            require(valid_frame(f), "invalid gold")
            if f is None:
                require(split != "train", "unknown train")
                continue
            require(row["text"] not in seen_texts, "known text overlap")
            seen_texts.add(row["text"])
            r, a, b, sign = f
            pairs.add(tuple(sorted((a, b))))
            subjects.add(a); objects.add(b); rels.add(r); known += 1
        require(len(pairs) == pair_count and not pairs & seen_pairs, "pair leakage")
        seen_pairs |= pairs
        require(rels == {1, 2, 3}, "relation coverage")
        if split == "train":
            require(subjects == objects == set(range(1, 13)), "train vocabulary coverage")
        require(known == pair_count * 24, "known count")
        print(f"{split} rows={len(rows)} known={known} unknown={len(rows)-known} pairs={len(pairs)}")
    require(len(seen_pairs) == 66, "pair partition")

def score(gold, predictions):
    expected = {}
    actual = {}
    for rows, dest in [(gold, expected), (predictions, actual)]:
        for row in rows:
            require(set(row) == {"id", "frame"} and isinstance(row["id"], str), "prediction fields")
            require(row["id"] not in dest and valid_frame(row["frame"]), "duplicate or invalid frame")
            dest[row["id"]] = row["frame"]
    require(expected.keys() == actual.keys(), "missing or extra ID")
    stats = dict(known=0, exact=0, wrong=0, refused=0,
                 unknown=0, unknown_refused=0, unknown_wrong=0)
    for i, target in expected.items():
        pred = actual[i]
        if target is None:
            stats["unknown"] += 1
            stats["unknown_refused" if pred is None else "unknown_wrong"] += 1
        else:
            stats["known"] += 1
            stats["refused" if pred is None else "exact" if pred == target else "wrong"] += 1
    return stats

def selftest(seed, root):
    a, b = root / "a", root / "b"
    generate(seed, a); generate(seed, b)
    require((a / "manifest.json").read_bytes() == (b / "manifest.json").read_bytes(), "reproducibility")
    gold = read_jsonl(a / "test-gold.jsonl")
    perfect = score(gold, gold)
    require(perfect["exact"] == 312 and perfect["unknown_refused"] == 24, "perfect control")
    abstain = [{"id": r["id"], "frame": None} for r in gold]
    s = score(gold, abstain)
    require(s["exact"] == 0 and s["refused"] == 312 and s["unknown_refused"] == 24, "abstain control")
    wrong = [dict(r, frame=[1, 1, 2, True] if r["frame"] is None
                 else [*r["frame"][:3], not r["frame"][3]]) for r in gold]
    s = score(gold, wrong)
    require(s["wrong"] == 312 and s["unknown_wrong"] == 24 and not s["exact"], "wrong control")
    for bad in (gold[:-1], gold + [gold[0]], gold + [{"id": "extra", "frame": None}],
                [dict(gold[0], frame=[1, 1, 1, True]), *gold[1:]]):
        try:
            score(gold, bad)
        except ValueError:
            continue
        raise RuntimeError("invalid predictions accepted")
    print("deterministic=PASS split_isolation=PASS scorer_controls=7 PASS")
    print("learner=NOT_RUN")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["generate", "selftest", "score"])
    p.add_argument("first")
    p.add_argument("second")
    args = p.parse_args()
    if args.mode == "score":
        print(json.dumps(score(read_jsonl(Path(args.first)), read_jsonl(Path(args.second))), sort_keys=True))
    else:
        (generate if args.mode == "generate" else selftest)(int(args.first), Path(args.second))

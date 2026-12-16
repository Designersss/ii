"""Post-hoc sell.01 role diagnostic. No NLI decisions."""
import sys
from pathlib import Path
from extract import Extractor


def frame(graph):
    tokens = graph["tokens"]
    events = [e for e in graph["events"] if e["sense"] == "sell.01"]
    if len(events) != 1 or len(graph["syntax"]) != 1:
        return None
    e = events[0]
    p = e["p"]
    if e["neg"] or tokens[p]["dep"] != "ROOT":
        return None
    if any(t["dep"] in {"conj", "neg", "aux", "compound"} for t in tokens):
        return None
    indices = []
    for role, dep in [("ARG0", "nsubj"), ("ARG1", "dobj"), ("ARG2", "dative")]:
        candidates = []
        for i, t in enumerate(tokens):
            if t["head"] != p:
                continue
            if role == "ARG2" and t["l"] == "to" and t["dep"] in {"prep", "dative"}:
                candidates.extend(j for j, u in enumerate(tokens)
                                  if u["head"] == i and u["dep"] == "pobj")
            elif t["dep"] == dep:
                candidates.append(i)
        learned = [i for i, label, _ in e["roles"] if label == role]
        if len(candidates) != 1 or (learned != candidates and (learned or role != "ARG2")):
            return None
        indices.append(candidates[0])
    seller, item, buyer = [tokens[i] for i in indices]
    if seller["pos"] != "PROPN" or buyer["pos"] != "PROPN" or seller["l"] == buyer["l"]:
        return None
    return seller["l"], item["l"], buyer["l"]


def compare(a, b):
    if a and b:
        if a == b:
            return "aligned"
        if a == b[::-1]:
            return "reversed"
    return "unknown"


if __name__ == "__main__":
    graphs = Extractor(Path(sys.argv[1])).texts([
        "Alice sold Bob a car.", "Bob sold Alice a car.",
        "Alice sold a car to Bob.", "Bob sold a car to Alice.",
        "Alice sold a car.", "Alice sold Bob a truck.",
        "Alice did not sell Bob a car.", "Alice sold Bob and Carol a car.",
    ])
    frames = list(map(frame, graphs))
    assert frames[0] == ("alice", "car", "bob")
    results = [compare(frames[0], f) for f in frames]
    print(results)
    assert results == ["aligned", "reversed", "aligned", "reversed"] + ["unknown"] * 4

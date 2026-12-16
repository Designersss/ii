"""Bounded temporal graph: edges are syntactic hypotheses, not facts of occurrence."""
from collections import deque
EVENT_POS={"VERB","NOUN","PROPN","ADJ"}

def graph(doc):
    edges=[]
    for cue in doc:
        word=cue.lower_
        if word not in {"before","after"}:continue
        if cue.dep_=="mark" and cue.head.dep_=="advcl":
            subordinate=cue.head;main=subordinate.head
        elif cue.dep_=="prep":
            objects=[x for x in cue.children if x.dep_ in {"pobj","pcomp"} and x.pos_ in EVENT_POS]
            if len(objects)!=1:continue
            subordinate=objects[0];main=cue.head
        else:continue
        if main.pos_ not in EVENT_POS or subordinate.pos_ not in EVENT_POS or main.i==subordinate.i:continue
        if any(x.dep_=="neg" for t in (main,subordinate) for x in t.children):continue
        first,second=(main,subordinate) if word=="before" else (subordinate,main)
        edges.append((first.i,second.i,cue.i))
    return sorted(set(edges))

def paths(edges,start,reverse=False):
    """Shortest paths in a finite strict order; reject cycles."""
    adj={}
    for idx,(u,v,c) in enumerate(edges):
        if reverse:u,v=v,u
        adj.setdefault(u,[]).append((v,idx))
    # Reject cycles anywhere in the observed subgraph.
    color={}
    def acyclic(u):
        if color.get(u,0)==1:return False
        if color.get(u,0)==2:return True
        color[u]=1
        if not all(acyclic(v) for v,_ in adj.get(u,[])):return False
        color[u]=2
        return True
    if not all(acyclic(u) for u in adj):return {}
    found={start:()};todo=deque([start])
    while todo:
        u=todo.popleft()
        for v,k in adj.get(u,[]):
            if v not in found:
                found[v]=found[u]+(k,);todo.append(v)
    del found[start]
    return found

def verify(doc,edges,anchor,target,reverse,steps):
    if not steps or anchor==target:return False
    current=anchor;seen={anchor};valid=set(graph(doc))
    for k in steps:
        if k<0 or k>=len(edges):return False
        u,v,c=edges[k]
        if (u,v,c) not in valid:return False
        if doc[c].lower_ not in {"before","after"}:return False
        if reverse:u,v=v,u
        if current!=u or v in seen:return False
        current=v;seen.add(v)
    return current==target

def anchor(doc,question):
    markers=[t for t in question if t.lower_ in {"before","after"}]
    if len(markers)!=1:return None
    m=markers[0]
    if m.dep_=="mark" and m.head.pos_ in EVENT_POS:
        lemma=m.head.lemma_
    elif m.dep_=="prep":
        children=[t for t in m.children if t.dep_ in {"pobj","pcomp"} and t.pos_ in EVENT_POS]
        if len(children)!=1:return None
        lemma=children[0].lemma_
    else:
        suffix=[t for t in question if t.i>m.i and t.pos_ in EVENT_POS and not t.is_stop]
        verbs=[t for t in suffix if t.pos_=="VERB"]
        if len(verbs)==1:lemma=verbs[0].lemma_
        elif len(suffix)==1:lemma=suffix[0].lemma_
        else:return None
    candidates=[t.i for t in doc if t.pos_ in EVENT_POS and t.lemma_==lemma]
    return candidates[0] if len(candidates)==1 else None

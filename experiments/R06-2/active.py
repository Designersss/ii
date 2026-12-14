"""Finite symbolic hypothesis experiment. No evaluator labels passed to learner."""
from collections import Counter
from fractions import Fraction
from time import perf_counter
from itertools import product
import generate

# Generic integer basis functions, not a catalog of target formulas.
def features():
    yield ('zero', 0)
    for power in (2, 3, 4):
        yield ('power', power)
    for k in range(2, 25):
        for kind in ('mod', 'signed_mod', 'floor'):
            yield (kind, k)
    for k in range(-24, 25):
        for kind in ('hinge', 'step'):
            yield (kind, k)


def feature(spec, x):
    kind, k = spec
    if kind == 'zero': return 0
    if kind == 'power': return x**k
    if kind == 'mod': return x % k
    if kind == 'signed_mod': return (-1 if x < 0 else 1)*(abs(x)%k)
    if kind == 'floor': return x//k
    if kind == 'hinge': return max(0, x-k)
    if kind == 'step': return int(x >= k)
    raise ValueError(spec)


def predict(h, x):
    spec, (a,b,c) = h
    return a+b*x+c*feature(spec,x)


def fit(spec, pairs):
    rows = [[Fraction(v) for v in (1,x,feature(spec,x),y)] for x,y in pairs]
    pivot = []
    for col in range(3):
        row = next((i for i in range(len(pivot),len(rows)) if rows[i][col]),None)
        if row is None: continue
        j = len(pivot); rows[j],rows[row] = rows[row],rows[j]
        d = rows[j][col]; rows[j] = [v/d for v in rows[j]]
        for i,r in enumerate(rows):
            if i != j and r[col]:
                d = r[col]; rows[i] = [v-d*w for v,w in zip(r,rows[j])]
        pivot.append(col)
    if any(not any(r[:3]) and r[3] for r in rows): return
    free = [i for i in range(3) if i not in pivot]
    if len(free)>1: return
    # Bounded free coefficient search; not a complete grammar.
    for values in product(range(-24,25),repeat=len(free)):
        coeff = [Fraction(0)]*3
        for i,v in zip(free,values): coeff[i] = Fraction(v)
        for j,i in enumerate(pivot): coeff[i] = rows[j][3]-sum(rows[j][k]*coeff[k] for k in free)
        if all(v.denominator==1 for v in coeff):
            abc = tuple(int(v) for v in coeff)
            if abc[2]==0: yield (('zero',0),abc)
            elif spec[0]!='zero': yield (spec,abc)


def candidates(initial):
    return sorted(set(h for spec in features() for h in fit(spec,initial)))


def select(hs, pool):
    if len(hs)<2: return min(pool,key=lambda x:(abs(x),x))
    def score(x):
        bins = Counter(predict(h,x) for h in hs)
        return (max(bins.values()),-len(bins),abs(x),x)
    return min(pool,key=score)


def filter_by(hs,x,y): return [h for h in hs if predict(h,x)==y]


def learn(initial, pool, observe, passive=None):
    hs = list(initial); remaining=set(pool); work=0
    for k in range(14):
        if passive is None:
            work += len(hs)*len(remaining) if len(hs)>=2 else 0
            x=select(hs,remaining)
        else: x=passive[k]
        assert x in remaining
        remaining.remove(x); hs=filter_by(hs,x,observe(x))
    return hs, work


def answer(hs,x):
    vals={predict(h,x) for h in hs}
    return next(iter(vals)) if len(vals)==1 else None


def controls():
    hs=[(('zero',0),(0,1,0)),(('step',0),(0,1,1))]
    assert select(hs,[-3,-1,0,1])==0
    assert answer(hs,-1)==-1 and answer(hs,0) is None
    assert filter_by(hs,0,99)==[] and answer([],0) is None
    assert all(predict(h,x)==y for h in candidates([(-2,3),(-1,5),(0,7),(1,9)]) for x,y in [(-2,3),(-1,5),(0,7),(1,9)])


def main():
    controls()
    tasks,labels=generate.generate(70601)
    totals={m:Counter() for m in ('passive','active')}; family={}; start=perf_counter(); build=0.
    for t,l in zip(tasks,labels,strict=True):
        pool=dict(l['pool']); val=l['validation']; truth=l['test']
        s=perf_counter(); hs=candidates(t['initial']); build+=perf_counter()-s
        assert all(predict(h,x)==y for h in hs for x,y in t['initial'])
        for mode in totals:
            seen=set()
            def observe(x):
                assert x not in seen; seen.add(x); return pool[x]
            s=perf_counter(); survivors,work=learn(hs,t['pool'],observe,t['passive'] if mode=='passive' else None)
            assert len(seen)==14
            for x,y in val: survivors=filter_by(survivors,x,y)
            seconds=perf_counter()-s
            assert all(predict(h,x)==y for h in survivors for x,y in t['initial']+val+[(x,pool[x]) for x in seen])
            counts=Counter(tasks=1, initial=len(hs), survivors=len(survivors), observations=30, selection_evals=work, learn_seconds=seconds)
            for x,y in truth:
                a=answer(survivors,x)
                counts['refused' if a is None else 'correct' if a==y else 'wrong']+=1
            counts['full']=int(counts['correct']==len(truth))
            totals[mode].update(counts); family.setdefault((l['family'],mode),Counter()).update(counts)
    for mode,c in totals.items():
        assert c['correct']+c['wrong']+c['refused']==3072
        print(mode,' '.join(f'{k}={v:.6f}' if isinstance(v,float) else f'{k}={v}' for k,v in sorted(c.items())))
    for (f,m),c in sorted(family.items()): print(f,m,' '.join(f'{k}={c[k]}' for k in ('correct','wrong','refused','full')))
    print(f'candidate_build_seconds={build:.6f} total_seconds={perf_counter()-start:.6f} controls=PASS seed=70601 PASS')

if __name__=='__main__': main()

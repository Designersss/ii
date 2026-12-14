"""Bounded symbolic acquisition and immutable revision; development suite only."""
from collections import Counter
from dataclasses import dataclass
from time import perf_counter
import json
import active
import generate


def feature(spec,x):
    if spec[0]=='ramp':
        _,lo,hi=spec
        return max(0,x-lo)-max(0,x-hi)
    return active.feature(spec,x)


def predict(h,x):
    spec,(a,b,c)=h
    return a+b*x+c*feature(spec,x)


def fit(spec,pairs):
    # Eliminate a,b with two distinct inputs; solve the residual for c.
    x0,y0=pairs[0]; x1,y1=pairs[1]; dx=x1-x0
    g0,g1=feature(spec,x0),feature(spec,x1)
    dg=g1-g0; dy=y1-y0; c=None
    for x,y in pairs[2:]:
        d=dx*(feature(spec,x)-g0)-(x-x0)*dg
        n=dx*(y-y0)-(x-x0)*dy
        if not d:
            if n: return
        elif n%d: return
        elif c is None: c=n//d
        elif c!=n//d: return
    for z in range(-24,25) if c is None else (c,):
        if (dy-z*dg)%dx: continue
        b=(dy-z*dg)//dx; a=y0-b*x0-z*g0
        if not z: yield (('zero',0),(a,b,0))
        elif spec[0]!='zero': yield (spec,(a,b,z))


def expand():
    for lo in range(-24,25):
        for hi in range(lo+1,25): yield ('ramp',lo,hi)


def canonical(hs):
    return tuple(sorted(set(hs)))


def consistent(h,pairs):
    return all(predict(h,x)==y for x,y in pairs)


def validate_pairs(train,val):
    points=[x for x,y in train+val]
    if len(train)<2 or len(points)!=len(set(points)):
        raise ValueError('distinct observations required')
    if any(type(x) is not int or type(y) is not int for x,y in train+val):
        raise ValueError('integer observations required')


@dataclass(frozen=True)
class Skill:
    train: tuple
    validation: tuple
    hypotheses: tuple
    expanded: bool

    def answer(self,x):
        values={predict(h,x) for h in self.hypotheses}
        if not values: return 'unavailable',None
        if len(values)!=1: return 'ambiguous',None
        return 'hypothesis',next(iter(values))


def acquire(train,val,allow_expand=True):
    train,val=tuple(map(tuple,train)),tuple(map(tuple,val))
    validate_pairs(train,val)
    def build(specs):
        return canonical(h for spec in specs for h in fit(spec,train) if consistent(h,val))
    hs=build(active.features()); expanded=False
    if not hs and allow_expand:
        expanded=True; hs=build(expand())
    assert all(consistent(h,train+val) for h in hs)
    return Skill(train,val,hs,expanded)


class Memory:
    def __init__(self): self.versions={}
    def revise(self,name,train,val):
        skill=acquire(train,val)
        self.versions[name]=self.versions.get(name,())+(skill,)
        return skill
    def get(self,name,version=-1): return self.versions[name][version]
    def encode(self):
        return json.dumps({k:[vars(s) for s in v] for k,v in self.versions.items()},sort_keys=True,separators=(',',':')).encode()
    @classmethod
    def decode(cls,data):
        mem=cls()
        for name,versions in json.loads(data).items():
            mem.versions[name]=tuple(Skill(tuple(map(tuple,s['train'])),tuple(map(tuple,s['validation'])),
                tuple((tuple(g),tuple(c)) for g,c in s['hypotheses']),s['expanded']) for s in versions)
        return mem


def controls():
    # Exact integer fitter agrees with previous Fraction implementation on rank cases.
    for pairs in [[(-3,4),(-2,3),(-1,2)], [(-2,4),(0,0),(2,4)], [(-3,0),(1,3),(4,7)]]:
        for spec in active.features():
            assert canonical(fit(spec,pairs))==canonical(active.fit(spec,pairs))
    mem=Memory(); xs=range(-32,33)
    first=mem.revise('f',[(x,2*x+1) for x in xs],[(-40,-79),(40,81)])
    second=mem.revise('f',[(x,2*x+2) for x in xs],[(-40,-78),(40,82)])
    assert first.answer(100)==('hypothesis',201) and second.answer(100)==('hypothesis',202)
    assert mem.get('f',0)==first and mem.get('f')==second
    try: mem.revise('f',[(0,1),(0,2)],[])
    except ValueError: pass
    else: raise AssertionError('conflict accepted')
    assert len(mem.versions['f'])==2
    assert Skill((),(),(),False).answer(0)==('unavailable',None)
    assert Skill((),(),((('zero',0),(0,1,0)),(('zero',0),(0,2,0))),False).answer(1)==('ambiguous',None)
    restored=Memory.decode(mem.encode()); assert restored.versions==mem.versions
    assert restored.get('f',0).answer(100)==('hypothesis',201)
    missing=mem.revise('f',[(x,x**7) for x in range(-10,11)],[(-11,(-11)**7),(11,11**7)])
    assert missing.answer(100)==('unavailable',None) and mem.get('f',1)==second
    assert mem.get('f')==missing and Memory.decode(mem.encode()).versions==mem.versions
    print('fit_equivalence_checks=513 revision_controls=PASS conflict_control=PASS snapshot_control=PASS statuses=PASS missing_revision=PASS')


def main():
    controls(); tasks,labels=generate.generate(70601)
    for mode in ('base','expand'):
        totals=Counter(); families={}; mem=Memory(); start=perf_counter(); learning=0.; prediction=0.
        for t,l in zip(tasks,labels,strict=True):
            pool=dict(l['pool']); train=t['initial']+[[x,pool[x]] for x in t['passive']]; val=l['validation']
            assert len(train)==22 and len(val)==8
            s=perf_counter(); skill=acquire(train,val,mode=='expand'); learning+=perf_counter()-s
            mem.versions[t['id']]=(skill,)
            c=Counter(tasks=1,expanded=int(skill.expanded),hypotheses=len(skill.hypotheses),observations=30)
            s=perf_counter(); answers=[skill.answer(x) for x in t['test']]; prediction+=perf_counter()-s
            for (status,a),(x,y) in zip(answers,l['test'],strict=True):
                c['correct' if a==y else 'wrong' if a is not None else 'refused']+=1
                c[status]+=1
            c['full']=int(c['correct']==64);totals.update(c);families.setdefault(l['family'],Counter()).update(c)
        data=mem.encode(); restored=Memory.decode(data); assert restored.versions==mem.versions
        assert sum(totals[k] for k in ('correct','wrong','refused'))==3072
        print(mode,' '.join(f'{k}={totals[k]}' for k in sorted(totals)),f'learn_s={learning:.6f} predict_s={prediction:.6f} snapshot_bytes={len(data)} total_s={perf_counter()-start:.6f}')
        for f,c in sorted(families.items()): print(mode,f,' '.join(f'{k}={c[k]}' for k in ('correct','wrong','refused','full','expanded')))
    print('seed=70601 PASS')

if __name__=='__main__': main()

"""Transfer of immutable learned source skills; synthetic development tasks."""
from collections import Counter
from itertools import combinations
from time import perf_counter
import json
import random
import revise
import generate


def source_truth(i,x):
    return (x*x,x*x*x,x%5,x//7,max(0,x-3),(-1 if x<0 else 1)*(abs(x)%4))[i]


def library():
    rng=random.Random(70640); mem=revise.Memory()
    for i in range(6):
        xs=rng.sample(range(-64,64),30)
        pairs=[(x,source_truth(i,x)) for x in xs]
        skill=mem.revise(str(i),pairs[:22],pairs[22:])
        assert skill.hypotheses
    return mem


def fit_pair(rows):
    u0,v0,y0=rows[0]; a=b=None
    diffs=[(u-u0,v-v0,y-y0) for u,v,y in rows[1:]]
    for u,v,y in diffs:
        if u or v:
            for w,z,t in diffs:
                det=u*z-v*w
                if det:
                    na=y*z-v*t; nb=u*t-y*w
                    if na%det or nb%det: return None
                    a,b=na//det,nb//det
                    break
            if a is not None: break
    if a is None or not a or not b: return None
    c=y0-a*u0-b*v0
    return (a,b,c) if all(a*u+b*v+c==y for u,v,y in rows) else None


def query(mem,ref,x):
    name,version=ref
    return mem.get(name,version).answer(x)[1]


def predict(mem,h,x):
    r,s,a,b,c=h; u=query(mem,r,x); v=query(mem,s,x)
    return None if u is None or v is None else a*u+b*v+c


def acquire(mem,train,val,handcrafted=False):
    refs=[(name,len(v)-1) for name,v in sorted(mem.versions.items())]
    xs=[x for x,y in train+val]
    cache={r:[source_truth(int(r[0]),x) if handcrafted else query(mem,r,x) for x in xs] for r in refs}
    out=[]
    for r,s in combinations(refs,2):
        u,v=cache[r],cache[s]
        if None in u or None in v: continue
        coeff=fit_pair([(u[k],v[k],y) for k,(x,y) in enumerate(train)])
        if coeff is None: continue
        a,b,c=coeff
        if all(a*u[k]+b*v[k]+c==y for k,(x,y) in enumerate(val,len(train))):
            out.append((r,s,a,b,c))
    return tuple(out)


def answer(mem,base,hs,x,handcrafted=False):
    # Union of consistent hypotheses, never silently resolve disagreement.
    vals={revise.predict(h,x) for h in base.hypotheses}
    vals.update((a*source_truth(int(r[0]),x)+b*source_truth(int(s[0]),x)+c) if handcrafted else predict(mem,(r,s,a,b,c),x) for r,s,a,b,c in hs)
    if None in vals or len(vals)!=1: return None
    return next(iter(vals))


def tasks():
    rng=random.Random(70641)
    for k in range(48):
        i,j=rng.sample(range(6),2); a,b=rng.choice((-3,-2,2,3)),rng.choice((-3,-2,2,3)); c=rng.randint(-9,9)
        if k<32:
            kind='pair'; f=lambda x:a*source_truth(i,x)+b*source_truth(j,x)+c
        elif k<40:
            kind='single'; f=lambda x:a*source_truth(i,x)+c
        else:
            kind='other'; f=lambda x:a*x**5+b*x+c
        train=[(x,f(x)) for x in generate.INITIAL+rng.sample(generate.POOL,14)]
        val=[(x,f(x)) for x in generate.VALIDATION]
        test=[(x,f(x)) for x in sorted(rng.sample(range(-128,-64),27)+generate.NEAR+rng.sample(range(64,128),28))]
        yield kind,train,val,test


def encode(mem,records,inline=False):
    source=json.loads(mem.encode())
    targets=[]
    for base,hs in records:
        refs=[(source[r[0]][r[1]],source[s[0]][s[1]],a,b,c) if inline else (r,s,a,b,c) for r,s,a,b,c in hs]
        targets.append({'base':vars(base),'compositions':refs})
    return json.dumps({'sources':source,'targets':targets},sort_keys=True,separators=(',',':')).encode()


def main():
    t0=perf_counter(); mem=library(); source_s=perf_counter()-t0
    source_checks=0
    for i in range(6):
        for x in list(range(-128,-64))+list(range(64,128)):
            assert query(mem,(str(i),0),x)==source_truth(i,x); source_checks+=1
    assert fit_pair([(0,0,1),(1,0,3),(0,1,4)])==(2,3,1)
    assert fit_pair([(0,0,1),(1,0,3),(2,0,5)]) is None
    data=list(tasks()); totals={}; times={}; records={}
    for n in (8,22):
        counts={m:Counter() for m in ('cold','transfer','handcrafted')}; elapsed=Counter(); rec=[]
        for kind,train,val,test in data:
            train=train[:n]; t0=perf_counter(); base=revise.acquire(train,val); elapsed['cold']+=perf_counter()-t0
            t0=perf_counter(); hs=acquire(mem,train,val); elapsed['additional']+=perf_counter()-t0
            t0=perf_counter(); fixed=acquire(mem,train,val,True); elapsed['handcrafted_extra']+=perf_counter()-t0
            rec.append((base,hs))
            for mode in counts:
                c=counts[mode]; c['tasks']+=1;c['observations']+=len(train)+len(val)
                t0=perf_counter(); predictions=[answer(mem,base,hs if mode=='transfer' else fixed if mode=='handcrafted' else (),x,mode=='handcrafted') for x,y in test]; elapsed[mode+'_predict']+=perf_counter()-t0
                for yhat,(x,y) in zip(predictions,test,strict=True):
                    status='refused' if yhat is None else 'correct' if yhat==y else 'wrong';c[status]+=1;c[kind+'_'+status]+=1
                c['full']+=int(all(yhat==y for yhat,(x,y) in zip(predictions,test,strict=True)))
        for mode,c in counts.items():
            assert sum(c[k] for k in ('correct','wrong','refused'))==3072
            print(f'budget={n+8} mode={mode}', ' '.join(f'{k}={v}' for k,v in sorted(c.items())))
        print(f'budget={n+8} cold_s={elapsed["cold"]:.6f} transfer_extra_s={elapsed["additional"]:.6f} cold_predict_s={elapsed["cold_predict"]:.6f} transfer_predict_s={elapsed["transfer_predict"]:.6f} handcrafted_extra_s={elapsed["handcrafted_extra"]:.6f} handcrafted_predict_s={elapsed["handcrafted_predict"]:.6f} composed={sum(bool(hs) for _,hs in rec)}')
        totals[n]=counts; times[n]=elapsed; records[n]=rec
    rec=records[22]; shared=encode(mem,rec); inline=encode(mem,rec,True)
    print(f'sources=6 source_observations=180 source_checks={source_checks} source_s={source_s:.6f} source_bytes={len(mem.encode())} shared_bytes={len(shared)} inline_bytes={len(inline)}')
    # Reopen the shared snapshot; preserve reference IDs and versions.
    snap=json.loads(shared); restored=revise.Memory.decode(json.dumps(snap['sources']).encode()); checks=0
    for (base,hs),target,(_,_,_,test) in zip(rec,snap['targets'],data,strict=True):
        assert target['base']==json.loads(json.dumps(vars(base)))
        loaded=tuple((tuple(r),tuple(s),a,b,c) for r,s,a,b,c in target['compositions'])
        for x,y in test:
            assert answer(mem,base,hs,x)==answer(restored,base,loaded,x);checks+=1
    h=next(h for _,hs in rec for h in hs); name,version=h[0]; before=[predict(mem,h,x) for x in (-99,0,99)]
    xs=range(-32,33); mem.revise(name,[(x,7*x+1) for x in xs],[(-40,-279),(40,281)])
    assert len(mem.versions[name])==2 and [predict(mem,h,x) for x in (-99,0,99)]==before
    print(f'snapshot_checks={checks} immutable_reference=PASS rank_controls=PASS seed=70641 PASS')


if __name__=='__main__': main()

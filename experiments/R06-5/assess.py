"""Frozen R06.5 local evaluation. Test labels used only in score()."""
import argparse, hashlib, json, secrets
from collections import Counter
from fractions import Fraction
from pathlib import Path
from time import perf_counter_ns as clock
import generate, active, revise, transfer
MODES=('native','polynomial','passive','active','expand','transfer','handcrafted')
def dump(path,obj): path.write_bytes(generate.encode(obj))
def prepare(out):
    out.mkdir(exist_ok=False);known=set();rejected=[]
    for seed in (70601,70602): known |= generate.check(*generate.generate(seed))
    while True:
        seed=secrets.randbits(64);t,l=generate.generate(seed)
        try: fp=generate.check(t,l)
        except AssertionError: rejected.append(seed);continue
        if fp & known: rejected.append(seed);continue
        break
    dump(out/'tasks.json',t);dump(out/'labels.json',l);passive=[];act=[]
    for a,b in zip(t,l,strict=True):
        pool=dict(b['pool']);passive.append(dict(id=a['id'],train=a['initial']+[[x,pool[x]] for x in a['passive']],val=b['validation'],xs=a['test']))
        act.append(dict(id=a['id'],initial=a['initial'],pool=b['pool'],val=b['validation'],xs=a['test']))
    dump(out/'passive.json',passive);dump(out/'active-input.json',act)
    with (out/'native-input.txt').open('w') as f:
        print(len(passive),file=f)
        for a in passive: print(a['id'],*(v for p in a['train']+a['val'] for v in p),*a['xs'],file=f)
    meta=dict(seed=seed,rejected=rejected,distinct_from_public=True,tasks_sha256=hashlib.sha256((out/'tasks.json').read_bytes()).hexdigest(),labels_sha256=hashlib.sha256((out/'labels.json').read_bytes()).hexdigest());dump(out/'meta.json',meta);print(json.dumps(meta,sort_keys=True))
def poly(train,val):
    xs=[x for x,y in train[:5]];c=[Fraction(y) for x,y in train[:5]]
    for j in range(1,5):
        for i in range(4,j-1,-1):c[i]=(c[i]-c[i-1])/(xs[i]-xs[i-j])
    def pred(x):
        y=c[-1]
        for i in range(3,-1,-1):y=y*(x-xs[i])+c[i]
        return int(y) if y.denominator==1 else None
    if not all(pred(x)==y for x,y in train+val):return lambda x:None,None
    return pred,[xs,[[v.numerator,v.denominator] for v in c]]
def run(mode,folder):
    data=json.loads((folder/('active-input.json' if mode=='active' else 'passive.json')).read_bytes());source_ns=0;mem=None;records=[];saved=[]
    if mode in ('transfer','handcrafted'):
        s=clock();mem=transfer.library() if mode=='transfer' else revise.Memory()
        if mode=='handcrafted':
            for i in range(6):mem.versions[str(i)]=(None,)
        source_ns=clock()-s
    for t in data:
        s=clock();hs=()
        if mode=='active':
            pool=dict(t['pool']);seen=set()
            def observe(x):
                assert x not in seen;seen.add(x);return pool[x]
            hs,_=active.learn(active.candidates(t['initial']),pool,observe);assert len(seen)==14
            for x,y in t['val']:hs=active.filter_by(hs,x,y)
            state=dict(observations=t['initial']+[[x,pool[x]] for x in sorted(seen)]+t['val'],hypotheses=hs);pred=lambda x:active.answer(hs,x)
        elif mode=='passive':
            hs=active.candidates(t['train'][:8])
            for x,y in t['train'][8:]+t['val']:hs=active.filter_by(hs,x,y)
            state=dict(observations=t['train']+t['val'],hypotheses=hs);pred=lambda x:active.answer(hs,x)
        elif mode=='polynomial':
            pred,params=poly(t['train'],t['val']);state=dict(observations=t['train']+t['val'],rule=params)
        else:
            base=revise.acquire(t['train'],t['val']);state=dict(base=vars(base))
            if mode in ('transfer','handcrafted'):
                hs=transfer.acquire(mem,t['train'],t['val'],mode=='handcrafted');state['compositions']=hs;pred=lambda x:transfer.answer(mem,base,hs,x,mode=='handcrafted')
            else:pred=lambda x:base.answer(x)[1]
        learn=clock()-s;answers=[];lat=[]
        for x in t['xs']:
            s=clock();y=pred(x);lat.append(clock()-s);answers.append(y)
        records.append(dict(id=t['id'],learn_ns=learn,answers=answers,lat_ns=lat));saved.append(state)
    snap=dict(targets=saved)
    if mode=='transfer':snap['sources']=json.loads(mem.encode())
    if mode=='handcrafted':snap['sources']='six fixed primitives in transfer.py'
    dump(folder/(mode+'-snapshot.json'),snap);dump(folder/(mode+'-predictions.json'),dict(source_ns=source_ns,source_observations=180 if mode=='transfer' else 0,snapshot_bytes=(folder/(mode+'-snapshot.json')).stat().st_size,records=records))
def score(folder):
    labels=json.loads((folder/'labels.json').read_bytes());allout={}
    for mode in MODES:
        if mode=='native':
            records=[];size=0
            for line in (folder/'native-output.txt').read_text().splitlines():
                name,ns,nbytes,status,*rest=line.split();assert len(rest)==128;size+=int(nbytes);records.append(dict(id=name,learn_ns=int(ns),answers=[None if v=='NA' else int(v) for v in rest[::2]],lat_ns=list(map(int,rest[1::2])),status=status))
            result=dict(source_ns=0,source_observations=0,snapshot_bytes=size,records=records)
        else:result=json.loads((folder/(mode+'-predictions.json')).read_bytes())
        counts=Counter();families={};times=[];answered=[];learn=[]
        for r,l in zip(result['records'],labels,strict=True):
            assert r['id']==l['id'] and len(r['answers'])==len(r['lat_ns'])==64;c=Counter();learn.append(r['learn_ns']);times.extend(r['lat_ns'])
            for a,(_,y),ns in zip(r['answers'],l['test'],r['lat_ns'],strict=True):
                status='refused' if a is None else 'correct' if type(a) is int and a==y else 'wrong';c[status]+=1
                if a is not None:answered.append(ns)
            c['full']=int(c['correct']==64);counts.update(c);families.setdefault(l['family'],Counter()).update(c)
        assert sum(counts[k] for k in ('correct','wrong','refused'))==3072
        def pct(ts):
            ts=sorted(ts);return [ts[len(ts)*p//100] for p in (50,95,99)] if ts else []
        allout[mode]=dict(correct=counts['correct'],wrong=counts['wrong'],refused=counts['refused'],full=counts['full'],learn_ms=sum(learn)/1e6,source_ms=result['source_ns']/1e6,source_observations=result['source_observations'],predict_ms=sum(times)/1e6,p50_p95_p99_ns=pct(times),answered_p50_p95_p99_ns=pct(answered),snapshot_bytes=result['snapshot_bytes'],families={f:{k:c[k] for k in ('correct','wrong','refused','full')} for f,c in sorted(families.items())})
        print(mode,json.dumps({k:v for k,v in allout[mode].items() if k!='families'},sort_keys=True))
    dump(folder/'scores.json',allout);print('3072 points per method; scoring PASS')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','run','score'));p.add_argument('folder',type=Path);p.add_argument('--mode',choices=MODES);a=p.parse_args()
    if a.action=='prepare':prepare(a.folder)
    elif a.action=='run':run(a.mode,a.folder)
    else:score(a.folder)

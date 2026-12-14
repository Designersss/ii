"""R06.6a: exact storage of a pinned Wikidata-derived projection, not full claims."""
import bisect, gzip, hashlib, json, random, struct, time
from collections import defaultdict, Counter
from pathlib import Path

META=dict(source='https://github.com/q-maze/wikidatatools', commit='7d61c432ab14f78faad67be10ec2df175c2476f4', path='examples/example_subsets/domesticatedanimals.tsv', source_blob='322f559a20adc5de01a1457c3944966ecfdeb323', projection=[31,279,361,527], license='Wikidata CC0; source repository MIT', semantics='positive entity triples only; no statement qualifiers, ranks, references or labels')
U=struct.Struct('>I'); PAIR=struct.Struct('>II'); TRIPLE=struct.Struct('>III')

def req(ok,msg):
    if not ok: raise AssertionError(msg)

def envelope(kind,payload,meta):
    m=json.dumps(meta,sort_keys=True,separators=(',',':')).encode()
    return b'II66'+kind+U.pack(len(m))+m+payload

def unpack(data,kind):
    req(data[:5]==b'II66'+kind,'format'); n=U.unpack_from(data,5)[0]
    return json.loads(data[9:9+n]),memoryview(data)[9+n:]

def parse(path):
    rows=[]
    for line in Path(path).read_text().splitlines():
        s,p,o=line.split('\t');req(s[0]==o[0]=='Q' and p[0]=='P','ids')
        p,s,o=int(p[1:]),int(s[1:]),int(o[1:]);req(all(0<x<2**32 for x in (p,s,o)),'range');rows.append((p,s,o))
    return rows

def text_rows(rows): return ''.join(f'Q{s}\tP{p}\tQ{o}\n' for p,s,o in rows).encode()

def varint(n):
    out=bytearray()
    while n>=128: out.append((n&127)|128);n>>=7
    out.append(n);return out

def read_var(data,start,end):
    value=0;shift=0
    while start<end:
        v=data[start];start+=1;value|=(v&127)<<shift
        if v<128:return value,start
        shift+=7
        req(shift<=35,'varint overflow')
    raise ValueError('truncated varint')

def lower(data,layout,lo,hi,key,fields):
    while lo<hi:
        mid=(lo+hi)//2
        if layout.unpack_from(data,mid*layout.size)[:fields]<key:lo=mid+1
        else:hi=mid
    return lo

class Fixed:
    def __init__(self,data):
        self.meta,self.data=unpack(data,b'F');req(len(self.data)%12==0,'size');self.n=len(self.data)//12
    @classmethod
    def build(cls,rows,meta):return envelope(b'F',b''.join(TRIPLE.pack(*r) for r in sorted(set(rows))),meta)
    def query(self,p,s):
        i=lower(self.data,TRIPLE,0,self.n,(p,s),2);out=[]
        while i<self.n:
            a,b,c=TRIPLE.unpack_from(self.data,i*12)
            if (a,b)!=(p,s):break
            out.append(c);i+=1
        return tuple(out)
    def rows(self):return list(TRIPLE.iter_unpack(self.data))

class Compact:
    def __init__(self,data):
        self.meta,d=unpack(data,b'C');np,ng=PAIR.unpack_from(d);i=8+12*np;j=i+8*ng
        req(j<=len(d),'directory bounds');self.props=d[8:i];self.groups=d[i:j];self.values=d[j:];self.np=np;self.ng=ng
    @classmethod
    def build(cls,rows,meta):
        by=defaultdict(lambda:defaultdict(set))
        for p,s,o in rows:by[p][s].add(o)
        props=bytearray();groups=bytearray();values=bytearray();g=0
        for p,ss in sorted(by.items()):
            props+=TRIPLE.pack(p,g,len(ss))
            for s,os in sorted(ss.items()):
                groups+=PAIR.pack(s,len(values));g+=1;old=0
                for o in sorted(os):values+=varint(o-old);old=o
        return envelope(b'C',PAIR.pack(len(by),g)+props+groups+values,meta)
    def group(self,i):
        s,off=PAIR.unpack_from(self.groups,i*8);end=PAIR.unpack_from(self.groups,(i+1)*8)[1] if i+1<self.ng else len(self.values);out=[];o=0
        req(off<=end<=len(self.values),'offset')
        while off<end:
            d,off=read_var(self.values,off,end);o+=d;out.append(o)
        return s,tuple(out)
    def query(self,p,s):
        i=lower(self.props,TRIPLE,0,self.np,(p,),1)
        if i==self.np:return ()
        pp,start,n=TRIPLE.unpack_from(self.props,i*12)
        if p!=pp:return ()
        j=lower(self.groups,PAIR,start,start+n,(s,),1)
        if j==start+n or PAIR.unpack_from(self.groups,j*8)[0]!=s:return ()
        return self.group(j)[1]
    def rows(self):
        out=[]
        for p,start,n in TRIPLE.iter_unpack(self.props):
            for j in range(start,start+n):
                s,os=self.group(j);out.extend((p,s,o) for o in os)
        return out

def ancestors(store,s):
    seen=set();todo=list(store.query(279,s))
    while todo:
        v=todo.pop()
        if v not in seen:seen.add(v);todo.extend(store.query(279,v))
    return seen

def types(store,s):
    direct=set(store.query(31,s));return direct.union(*(ancestors(store,o) for o in direct))

def ns():return time.perf_counter_ns()

def main():
    rows=parse('sample.tsv');truth=sorted(set(rows));req(len(truth)==699,'sample count')
    meta=dict(META,selected_sha256=hashlib.sha256(text_rows(truth)).hexdigest())
    by=defaultdict(set)
    for p,s,o in truth:by[p,s].add(o)
    expected={k:tuple(sorted(v)) for k,v in by.items()}
    # Independent least fixed point for subclass and instance entailments.
    closure={(s,o) for p,s,o in truth if p==279};edges=set(closure)
    while True:
        new=closure|{(s,z) for s,o in closure for a,z in edges if o==a}
        if new==closure:break
        closure=new
    instances={(s,o) for p,s,o in truth if p==31}
    entailed=instances|{(s,z) for s,o in instances for a,z in closure if o==a}
    subjects=sorted({s for p,s,o in truth}|{o for p,s,o in truth})
    rng=random.Random(70660);keys=list(expected);queries=[rng.choice(keys) if i%2==0 else (rng.choice([31,279,361,527,999]),rng.choice(subjects)) for i in range(12000)]
    raw=envelope(b'T',text_rows(truth),meta);gz=gzip.compress(raw,compresslevel=9,mtime=0);req(gzip.decompress(gz)==raw,'gzip')
    print('source_rows',len(rows),'unique',len(truth),'entities',len(subjects),'groups',len(keys),'properties',dict(Counter(p for p,s,o in truth)))
    print('raw_tsv_bytes',len(text_rows(truth)),'raw_with_metadata_bytes',len(raw),'gzip_bytes',len(gz),'derived_subclass',len(closure-edges),'derived_instance',len(entailed-instances))
    for cls in (Fixed,Compact):
        s=ns();data=cls.build(rows,meta);build=ns()-s;path=Path(cls.__name__+'.bin');path.write_bytes(data);s=ns();store=cls(path.read_bytes());load=ns()-s
        req(store.meta==meta and store.rows()==truth,'exact roundtrip')
        for p,subject in keys:req(store.query(p,subject)==expected[p,subject],'group query')
        for subject in subjects:
            req(ancestors(store,subject)=={o for a,o in closure if a==subject},'subclass')
            req(types(store,subject)=={o for a,o in entailed if a==subject},'instance')
        times=[];hit=0
        for p,subject in queries:
            s=ns();answer=store.query(p,subject);times.append(ns()-s);req(answer==expected.get((p,subject),()),'random query');hit+=bool(answer)
        times.sort();percentiles=[times[len(times)*p//100] for p in (50,95,99)]
        # Synthetic local revision: retract one edge and add one marked test edge.
        changed=set(truth);removed=truth[0];added=(31,2**32-1,2**32-2);changed.remove(removed);changed.add(added)
        s=ns();new=cls(cls.build(changed,dict(meta,revision='synthetic edit control')));update=ns()-s
        req(new.rows()==sorted(changed) and store.rows()==truth,'revision snapshot')
        req(new.query(added[0],added[1])==(added[2],),'addition')
        print(cls.__name__,'bytes',len(data),'build_ns',build,'load_ns',load,'p50_p95_p99_ns',percentiles,'hits',hit,'queries',len(queries),'roundtrip',len(truth),'inference_checks',2*len(subjects),'rebuild_ns',update,'PASS')
    print('classification is relative to the projected positive graph; missing edges are unknown, not false. PASS')

if __name__=='__main__':main()

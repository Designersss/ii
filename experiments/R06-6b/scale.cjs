function experiment(inputs) {
  const sources=inputs.map(({name,sha,text})=>({name,sha,bytes:text.length}));
  const parsed=inputs.map(({text})=>{
    const rows=[], rejected=[];
    const lines=text.split(/\r?\n/);if(lines.at(-1)==="")lines.pop();
    for(let i=0;i<lines.length;i++){
      const m=/^Q(\d+)\tP(\d+)\tQ(\d+)$/.exec(lines[i]);
      if(!m){rejected.push({line:i+1,value:lines[i]});continue}
      const [s,p,o]=m.slice(1).map(Number);
      if(![p,s,o].every(v=>Number.isSafeInteger(v)&&v>0&&v<2**32)){rejected.push({line:i+1,value:lines[i]});continue}
      rows.push([p,s,o]);
    }
    return {rows,rejected,total:lines.length};
  });
  const check=(ok,msg)=>{if(!ok)throw Error(msg)};
  const equal=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
  const key=(p,s)=>p+","+s;
  const cmp=(a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2];
  function canonical(k){
    const map=new Map();let total=0;
    for(let i=0;i<k;i++)for(const [p,s,o] of parsed[i].rows){
      total++;const k=p+","+s+","+o;const old=map.get(k);
      if(old)old[3]|=1<<i;else map.set(k,[p,s,o,1<<i]);
    }
    return {rows:[...map.values()].sort(cmp),total};
  }
  function groups(rows){
    const g=[];for(const [p,s,o,m] of rows){
      const last=g.at(-1);if(last&&last.p===p&&last.s===s)last.v.push(o,m);
      else g.push({p,s,v:[o,m]});
    }return g;
  }
  const bytes=(s)=>Uint8Array.from(s,c=>c.charCodeAt(0));
  const dv=(a)=>new DataView(a.buffer,a.byteOffset,a.byteLength);
  function envelope(meta,payload){
    const h=bytes(JSON.stringify(meta));const a=new Uint8Array(4+h.length+payload.length);
    dv(a).setUint32(0,h.length);a.set(h,4);a.set(payload,4+h.length);return a;
  }
  function open(a){
    const n=dv(a).getUint32(0);check(n+4<=a.length,"header");
    const h=JSON.parse(String.fromCharCode(...a.subarray(4,n+4)));
    return [h,a.subarray(4+n)];
  }
  function put(a,n){
    check(Number.isSafeInteger(n)&&n>=0&&n<2**32,"varint range");
    while(n>=128){a.push(n%128+128);n=Math.floor(n/128)}a.push(n);
  }
  function get(a,state,end){
    let n=0,f=1;for(let i=0;i<5;i++){
      check(state.i<end,"truncated");const v=a[state.i++];n+=(v%128)*f;
      if(v<128){check(n<2**32,"varint overflow");return n}f*=128;
    }throw Error("varint overflow");
  }
  function fixed(rows,meta){
    const a=new Uint8Array(rows.length*13),d=dv(a);
    rows.forEach(([p,s,o,m],i)=>{let j=i*13;d.setUint32(j,p);d.setUint32(j+4,s);d.setUint32(j+8,o);a[j+12]=m});
    return envelope({...meta,format:"fixed",n:rows.length},a);
  }
  function compact(rows,meta,block){
    const props=[],idx=[],data=[];let list=groups(rows),i=0;
    while(i<list.length){
      const p=list[i].p,start=idx.length;
      while(i<list.length&&list[i].p===p){
        const first=list[i].s;idx.push([first,data.length]);
        let old=first,j=0;
        while(i<list.length&&list[i].p===p&&j<block){
          const {s,v}=list[i++];put(data,s-old);old=s;put(data,v.length/2);
          let o=0;for(let z=0;z<v.length;z+=2){put(data,v[z]-o);o=v[z];data.push(v[z+1])}j++;
        }
      }props.push([p,start,idx.length-start]);
    }
    const a=new Uint8Array(props.length*12+idx.length*8+data.length),d=dv(a);
    props.forEach((v,i)=>v.forEach((x,j)=>d.setUint32(i*12+j*4,x)));
    idx.forEach((v,i)=>v.forEach((x,j)=>d.setUint32(props.length*12+i*8+j*4,x)));
    a.set(data,props.length*12+idx.length*8);
    return envelope({...meta,format:"compact",block,np:props.length,ni:idx.length,n:rows.length},a);
  }
  function lower(n,fn){
    let lo=0,hi=n;while(lo<hi){const m=Math.floor((lo+hi)/2);if(fn(m))lo=m+1;else hi=m}return lo;
  }
  function reader(a){
    const [h,d]=open(a),v=dv(d);
    if(h.format==="fixed"){
      check(d.length===h.n*13,"fixed length");
      return {meta:h,query(p,s){let i=lower(h.n,j=>v.getUint32(j*13)<p||(v.getUint32(j*13)===p&&v.getUint32(j*13+4)<s));const out=[];
        while(i<h.n&&v.getUint32(i*13)===p&&v.getUint32(i*13+4)===s){out.push(v.getUint32(i*13+8),d[i*13+12]);i++}return out},
        rows(){return Array.from({length:h.n},(_,i)=>[v.getUint32(i*13),v.getUint32(i*13+4),v.getUint32(i*13+8),d[i*13+12]])}};
    }
    const off=h.np*12,base=off+h.ni*8;check(base<=d.length,"directory");
    const subject=i=>v.getUint32(off+i*8),offset=i=>base+v.getUint32(off+i*8+4);
    function scan(i,wanted){
      let s=subject(i),state={i:offset(i)},end=i+1<h.ni?offset(i+1):d.length,out=[];
      while(state.i<end){
        s+=get(d,state,end);const n=get(d,state,end),values=[];let o=0;
        for(let j=0;j<n;j++){o+=get(d,state,end);check(state.i<end,"mask");const m=d[state.i++];if(wanted===undefined||s===wanted)values.push(o,m)}
        if(wanted===s)return values;
        if(wanted!==undefined&&s>wanted)return [];
        if(wanted===undefined)out.push([s,values]);
      }return out;
    }
    return {meta:h,query(p,s){
      const j=lower(h.np,i=>v.getUint32(i*12)<p);if(j===h.np||v.getUint32(j*12)!==p)return [];
      const start=v.getUint32(j*12+4),n=v.getUint32(j*12+8);
      const k=lower(n,i=>subject(start+i)<=s);return k?scan(start+k-1,s):[];
    },rows(){
      const out=[];
      for(let j=0;j<h.np;j++){
        const p=v.getUint32(j*12),start=v.getUint32(j*12+4),n=v.getUint32(j*12+8);
        for(let i=start;i<start+n;i++)for(const [s,vs] of scan(i,undefined))for(let z=0;z<vs.length;z+=2)out.push([p,s,vs[z],vs[z+1]]);
      }return out;
    }};
  }
  let rng=70662;const rnd=n=>{rng^=rng<<13;rng^=rng>>>17;rng^=rng<<5;return (rng>>>0)%n};
  const out={sources:sources.map((x,i)=>({...x,rows:parsed[i].total,valid:parsed[i].rows.length,rejected:parsed[i].rejected})),scales:[]};
  for(const k of [2,3,5]){
    const {rows,total}=canonical(k),g=groups(rows),expected=new Map(g.map(x=>[key(x.p,x.s),x.v]));
    const entities=new Set(rows.flatMap(r=>[r[1],r[2]])),props=[...new Set(rows.map(r=>r[0]))],ids=[...entities];
    const meta={source:"q-maze/wikidatatools",commit:"7d61c432ab14f78faad67be10ec2df175c2476f4",sources:sources.slice(0,k),semantics:"positive Q/P/Q triples; mask is source-file presence, not independent evidence; no qualifiers or statement references",license:"Wikidata CC0; source repository MIT"};
    const qs=Array.from({length:20000},(_,i)=>i%2===0?(()=>{let a=g[rnd(g.length)];return [a.p,a.s]})():[props[rnd(props.length)],ids[rnd(ids.length)]]);
    const hits=qs.filter(([p,s])=>expected.has(key(p,s))).length;
    const scale={files:k,input_valid:total,unique:rows.length,deduplicated:total-rows.length,multi_source:rows.filter(r=>(r[3]&(r[3]-1))!==0).length,entities:entities.size,properties:props.length,groups:g.length,queries:qs.length,hits,formats:{}};
    for(const mode of ["fixed","group","block32"]){
      const build=rs=>mode==="fixed"?fixed(rs,meta):compact(rs,meta,mode==="group"?1:32);
      let t=Date.now();const a=build(rows);let build_ms=Date.now()-t;t=Date.now();const r=reader(a);const open_ms=Date.now()-t;
      const decoded=r.rows();check(decoded.length===rows.length&&decoded.every((x,i)=>equal(x,rows[i])),"roundtrip "+mode);
      for(const x of g)check(equal(r.query(x.p,x.s),x.v),"all groups "+mode);
      for(const [p,s] of qs)check(equal(r.query(p,s),expected.get(key(p,s))||[]),"query "+mode);
      const batch_ms=[];let checksum;
      for(let rep=0;rep<5;rep++){
        let sum=0;t=Date.now();
        for(const [p,s] of qs){const ans=r.query(p,s);sum+=ans.length+(ans[0]||0)+(ans[1]||0)}
        batch_ms.push(Date.now()-t);if(rep===0)checksum=sum;else check(sum===checksum,"checksum");
      }
      // Synthetic edit: retract one existing source observation (or whole fact), append a new marked record.
      const changed=rows.map(x=>x.slice());const original=changed[0].slice();
      changed[0][3]&=changed[0][3]-1;if(!changed[0][3])changed.shift();
      const added=[4294967295,4294967295,4294967294,1<<k];changed.push(added);changed.sort(cmp);
      // Mark synthetic provenance separately from real file bits.
      const revisedMeta={...meta,synthetic_edit_bit:1<<k};
      t=Date.now();const revisedBytes=mode==="fixed"?fixed(changed,revisedMeta):compact(changed,revisedMeta,mode==="group"?1:32);
      const edited=reader(revisedBytes),update_ms=Date.now()-t;const rr=edited.rows();
      check(rr.length===changed.length&&rr.every((x,i)=>equal(x,changed[i])),"revision exact");
      check(equal(r.query(original[0],original[1]),expected.get(key(original[0],original[1]))),"old unchanged");
      check(equal(edited.query(added[0],added[1]),[added[2],added[3]]),"new bit");
      scale.formats[mode]={bytes:a.length,build_ms,open_ms,batch_ms,checksum,update_ms,revised_bytes:revisedBytes.length,roundtrip:decoded.length,group_checks:g.length,query_checks:qs.length,revision_checks:rr.length};
    }
    check(new Set(Object.values(scale.formats).map(x=>x.checksum)).size===1,"cross format checksum");
    out.scales.push(scale);
  }
  out.clock="Date.now milliseconds, five warm batches, not per-query latency; RSS unavailable";
  out.status="PASS";return out;
}

// Run with Node.js: node scale.cjs /path/to/five-source-files-directory
if (typeof require !== "undefined" && require.main===module) {
 const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto");
 const names=["bridges","countries","domesticatedanimals","films","incorporatedplaces"], shas=["45253df35368db6768ff4e874bc7eae52197f1f2","f74db6962abb39cc647983b652342836aa94318a","322f559a20adc5de01a1457c3944966ecfdeb323","daf632cb649b629631acb1057c0e280ce16d4658","1b43d2354a4ee8a6a85a439e47d8d8fdea8f98f1"];
 const inputs=names.map((name,i)=>{const b=fs.readFileSync(path.join(process.argv[2],name+".tsv"));const sha=crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");if(sha!==shas[i])throw Error("source hash "+name);return {name,sha,text:b.toString("utf8")}});
 console.log(JSON.stringify(experiment(inputs),null,2));
}

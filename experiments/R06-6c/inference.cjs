function evaluate(inputs){
 const check=(v,m)=>{if(!v)throw Error(m)};
 const all=new Map();let total=0,skip=0;
 for(let i=0;i<inputs.length;i++)for(const line of inputs[i].text.trim().split(/\r?\n/)){
   const m=/^Q(\d+)\tP(\d+)\tQ(\d+)$/.exec(line);if(!m){skip++;continue}
   const [s,p,o]=m.slice(1).map(Number);total++;const k=p+','+s+','+o;all.set(k,(all.get(k)||0)|(1<<i));
 }
 const rows=[...all].map(([k,mask])=>[...k.split(',').map(Number),mask]);
 const nodes=[...new Set(rows.flatMap(r=>[r[1],r[2]]))];
 const add=(m,k,v)=>{if(!m.has(k))m.set(k,new Set());m.get(k).add(v)};
 const adj=new Map(),types=new Map(),direct=[];
 for(const [p,s,o] of rows){if(p===279){add(adj,s,o);direct.push([s,o])}if(p===31)add(types,s,o)}
 function reach(s){const seen=new Set(),todo=[...(adj.get(s)||[])];while(todo.length){const v=todo.pop();if(!seen.has(v)){seen.add(v);for(const w of adj.get(v)||[])todo.push(w)}}return seen}
 // Independent fixed-point relation expansion, using original edges as join.
 const closure=new Map();for(const [s,o] of direct)add(closure,s,o);
 let rounds=0,changed=true;while(changed){changed=false;rounds++;for(const [s,set] of closure)for(const o of [...set])for(const w of adj.get(o)||[])if(!set.has(w)){set.add(w);changed=true}}
 const eq=(a,b)=>a.size===b.size&&[...a].every(x=>b.has(x));
 let newSubclass=0,newInstance=0,directType=0,directSub=direct.length,checks=0,cyclic=0;
 for(const s of nodes){const a=reach(s),b=closure.get(s)||new Set();check(eq(a,b),'subclass');checks++;if(a.has(s))cyclic++;for(const x of a)if(!(adj.get(s)||new Set()).has(x))newSubclass++;
   const ds=types.get(s)||new Set(),x=new Set(ds),y=new Set(ds);directType+=ds.size;
   for(const z of ds){for(const w of reach(z))x.add(w);for(const w of closure.get(z)||[])y.add(w)}
   check(eq(x,y),'instance');checks++;newInstance+=x.size-ds.size;
 }
 // Explicit synthetic signed evidence, separate from the real positive graph.
 const evidence=new Map();function edit(k,src,positive,addBit){const [p,n]=evidence.get(k)||[0,0],bit=1<<src;const next=[p,n];const idx=positive?0:1;next[idx]=addBit?next[idx]|bit:next[idx]&~bit;if(next[0]||next[1])evidence.set(k,next);else evidence.delete(k)}
 function state(k){const [p,n]=evidence.get(k)||[0,0];return Number(!!p)+2*Number(!!n)}
 let controls=0;const k='synthetic';
 for(let pos=0;pos<8;pos++)for(let neg=0;neg<8;neg++){
  evidence.clear();for(let i=0;i<3;i++){if(pos&(1<<i))edit(k,i,true,true);if(neg&(1<<i))edit(k,i,false,true)}
  check(state(k)===Number(pos!==0)+2*Number(neg!==0),'state');controls++;
  for(let i=0;i<3;i++){const old=new Map([...evidence].map(([k,v])=>[k,v.slice()]));edit(k,i,true,false);check(state(k)===Number(!!(pos&~(1<<i)))+2*Number(neg!==0),'retract positive');evidence.clear();for(const [k,v] of old)evidence.set(k,v);
   edit(k,i,false,false);check(state(k)===Number(pos!==0)+2*Number(!!(neg&~(1<<i))),'retract negative');evidence.clear();for(const [k,v] of old)evidence.set(k,v);controls+=2}
 }
 return {source:inputs.map(x=>({name:x.name,sha:x.sha})),valid:total,excluded_header:skip,unique:rows.length,entities:nodes.length,direct_subclass:directSub,direct_instance:directType,derived_subclass:newSubclass,derived_instance:newInstance,cyclic_entities:cyclic,closure_rounds:rounds,inference_checks:checks,synthetic_signed_controls:controls,status:'PASS'};
}
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");const refs=[{"name":"bridges","sha":"45253df35368db6768ff4e874bc7eae52197f1f2"},{"name":"countries","sha":"f74db6962abb39cc647983b652342836aa94318a"},{"name":"domesticatedanimals","sha":"322f559a20adc5de01a1457c3944966ecfdeb323"},{"name":"films","sha":"daf632cb649b629631acb1057c0e280ce16d4658"},{"name":"incorporatedplaces","sha":"1b43d2354a4ee8a6a85a439e47d8d8fdea8f98f1"}];const data=refs.map(x=>{const b=fs.readFileSync(path.join(process.argv[2],x.name+".tsv"));if(crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==x.sha)throw Error("source hash");return {...x,text:b.toString("utf8")}});console.log(JSON.stringify(evaluate(data),null,2))}

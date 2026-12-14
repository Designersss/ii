function prepare(text){
 const rows=text.trim().split(/\r?\n/).map(JSON.parse);
 const strip=s=>{s=s.trim();while(s.startsWith("(")&&s.endsWith(")")){let d=0,ok=true;for(let i=0;i<s.length-1;i++){if(s[i]==="(")d++;if(s[i]===")")d--;if(d===0){ok=false;break}}if(!ok)break;s=s.slice(1,-1).trim()}return s};
 function split(s,c){s=strip(s);let d=0,out=[],start=0;for(let i=0;i<s.length;i++){if(s[i]==="(")d++;else if(s[i]===")")d--;else if(d===0&&s[i]===c){out.push(s.slice(start,i));start=i+1}}out.push(s.slice(start));return out.map(strip)}
 function lit(s){const m=/^(¬\s*)?([A-Za-z][A-Za-z0-9_]*)\s*\(\s*([A-Za-z][A-Za-z0-9_]*)\s*\)$/.exec(strip(s));if(!m)throw Error("literal");return {p:m[2],arg:m[3],pos:!m[1]}}
 function parse(x){
  const q=lit(x["conclusion-FOL"]),constants=new Set([q.arg]),facts=[],templates=[];
  for(const f of x["premises-FOL"]){
   const u=/^∀\s*([A-Za-z][A-Za-z0-9_]*)\s*(.*)$/.exec(strip(f));
   if(u){const [,v,body]=u,parts=split(body,"→");if(parts.length!==2)throw Error("quantified form");const need=split(parts[0],"∧").map(lit),heads=split(parts[1],"∧").map(lit);if([...need,...heads].some(l=>l.arg!==v))throw Error("variable");for(const head of heads)templates.push({head,need})}
   else for(const z of split(f,"∧")){const l=lit(z);constants.add(l.arg);facts.push(l)}
  }
  const rules=[];for(const c of constants)for(const r of templates){const f=l=>({...l,arg:c});rules.push({head:f(r.head),need:r.need.map(f)})}
  const key=l=>l.p+"("+l.arg+")",atoms=[...new Set([q,...facts,...rules.flatMap(r=>[r.head,...r.need])].map(key))].sort();
  const order=[];while(order.length<atoms.length){const next=atoms.find(a=>!order.includes(a)&&rules.filter(r=>key(r.head)===a).every(r=>r.need.every(l=>order.includes(key(l)))));if(!next)throw Error("cycle");order.push(next)}
  if(order.length>128||rules.length>128||rules.some(r=>r.need.length>8))throw Error("capacity");
  const id=l=>(order.indexOf(key(l))+1)*(l.pos?1:-1);
  return {n:atoms.length,goal:id(q),facts:facts.map(id),rules:rules.map(r=>[id(r.head),...r.need.map(id)])};
 }
 let records=[],reasons={};for(let i=0;i<rows.length;i++){try{records.push({i:i+1,...parse(rows[i])})}catch(e){reasons[e.message]=(reasons[e.message]||0)+1}}
 // labels separated from input, no label filtering
 const inputs=records.map(r=>[r.i,r.n,r.goal,r.facts.length,...r.facts,r.rules.length,...r.rules.flatMap(a=>[a.length,...a])].join(" ")).join("\n")+"\n";
 const labels=records.map(r=>`${r.i} ${rows[r.i-1].label}`).join("\n")+"\n";
 return {total:rows.length,reasons,inputs,labels,records:records.length}
}
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs"),crypto=require("node:crypto");const b=fs.readFileSync(process.argv[2]);if(crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!=="06244bd10b37eac73cba7aca6c336e96011ace58")throw Error("source hash");const r=prepare(b.toString("utf8"));fs.writeFileSync("folio-input.txt",r.inputs);fs.writeFileSync("folio-labels.txt",r.labels);console.log(JSON.stringify({total:r.total,records:r.records,reasons:r.reasons}))}

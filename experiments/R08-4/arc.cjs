function evaluateArc(tasks) {
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const check=(v,m)=>{if(!v)throw Error(m)};
  function grid(g){check(Array.isArray(g)&&g.length>=1&&g.length<=30&&Array.isArray(g[0])&&g[0].length>=1&&g[0].length<=30&&g.every(r=>Array.isArray(r)&&r.length===g[0].length&&r.every(x=>Number.isInteger(x)&&x>=0&&x<=9)),"grid");}
  function transform(g,p){
    if(p.crop){let top=g.length,bottom=-1,left=g[0].length,right=-1;for(let i=0;i<g.length;i++)for(let j=0;j<g[i].length;j++)if(g[i][j]!==0){top=Math.min(top,i);bottom=Math.max(bottom,i);left=Math.min(left,j);right=Math.max(right,j);}if(bottom<0)return null;g=g.slice(top,bottom+1).map(r=>r.slice(left,right+1));}
    if(p.geo&4)g=g[0].map((_,j)=>g.map(r=>r[j]));
    if(p.geo&2)g=g.slice().reverse();
    if(p.geo&1)g=g.map(r=>r.slice().reverse());
    const h=g.length,w=g[0].length;
    if(h*p.sy>30||w*p.sx>30)return null;
    return Array.from({length:h*p.sy},(_,i)=>Array.from({length:w*p.sx},(_,j)=>g[p.tile?i%h:Math.floor(i/p.sy)][p.tile?j%w:Math.floor(j/p.sx)]));
  }
  const basic=[],extra=[];
  for(let geo=0;geo<8;geo++)for(let map of [false,true])basic.push({crop:false,geo,sy:1,sx:1,tile:false,map});
  for(let crop of [false,true])for(let geo=0;geo<8;geo++)for(let sy=1;sy<=3;sy++)for(let sx=1;sx<=3;sx++)for(let tile of [false,true])for(let map of [false,true]){
    if(sy===1&&sx===1&&(tile||!crop))continue;
    extra.push({crop,geo,sy,sx,tile,map});
  }
  const all=[...basic,...extra];
  function solve(train,test,mode){
    let work=0,transforms=0,fit=0,outputs=0;const votes=test.map(()=>new Map());
    function run(programs){
      for(const p of programs){
        work++;const colors=new Map();let ok=true;
        for(const e of train){transforms++;const g=transform(e.input,p);if(!g||g.length!==e.output.length||g[0].length!==e.output[0].length){ok=false;break}
          for(let i=0;i<g.length&&ok;i++)for(let j=0;j<g[i].length;j++){
            const a=g[i][j],b=e.output[i][j];
            if(p.map){if(colors.has(a)&&colors.get(a)!==b){ok=false;break}colors.set(a,b);}
            else if(a!==b){ok=false;break}
          }if(!ok)break;
        }
        if(!ok)continue;
        // Test outputs are absent from this interface. New colors retain their own value.
        const predictions=test.map(input=>{transforms++;const g=transform(input,p);return g&&g.map(r=>r.map(c=>p.map?(colors.get(c)??c):c));});
        if(predictions.some(x=>x===null))continue;
        fit++;for(let i=0;i<predictions.length;i++){const k=JSON.stringify(predictions[i]);if(!votes[i].has(k))votes[i].set(k,predictions[i]);}
      }
    }
    if(mode==="basic")run(basic);
    else if(mode==="all")run(all);
    else if(mode==="staged"){run(basic);if(!fit)run(extra);}
    else if(mode==="identity"){return {predictions:test.map(x=>[x]),work:0,transforms:0,fit:0,outputs:test.length,ambiguous:0};}
    else throw Error("mode");
    const predictions=votes.map(v=>[...v.values()].slice(0,2));outputs=predictions.filter(x=>x.length).length;
    return {predictions,work,transforms,fit,outputs,ambiguous:votes.filter(v=>v.size>1).length};
  }
  // Controlled examples; same grid syntax, no external labels.
  const a=[[1,2],[3,4]],b=[[2,1],[4,3]],c=[[5,6],[7,8]];
  check(solve([{input:a,output:b}],[c],"basic").predictions[0].some(x=>eq(x,[[6,5],[8,7]])),"reflection");
  const e=solve([{input:[[1]],output:[[2,2],[2,2]]}],[[[1]]],"staged");
  check(e.predictions[0].some(x=>eq(x,[[2,2],[2,2]]))&&e.work===all.length,"expanded scaling");
  check(solve([{input:[[1,1]],output:[[2,3]]}],[[[1,1]]],"all").outputs===0,"unsupported");
  const modes=["identity","basic","all","staged"],result={grammar:{basic:basic.length,expanded:extra.length,total:all.length},controls:3,tasks:tasks.length,modes:{},per_task:[]};
  for(const mode of modes)result.modes[mode]={tasks_solved:0,task_fraction_sum:0,outputs:0,correct_outputs:0,pass1_outputs:0,predicted_outputs:0,wrong_outputs:0,abstained_outputs:0,ambiguous_outputs:0,work:0,transforms:0,fit:0,elapsed_ms:0};
  for(const {id,sha,data} of tasks){
    check(data.train.length&&data.test.length,"pairs");for(const e of [...data.train,...data.test]){grid(e.input);grid(e.output);}
    const row={id,sha,test_outputs:data.test.length,modes:{}};
    const training=data.train.map(e=>({input:e.input,output:e.output})),inputs=data.test.map(e=>e.input);
    for(const mode of modes){
      const t=Date.now(),s=solve(training,inputs,mode),elapsed=Date.now()-t;
      let hits=0,first=0;for(let i=0;i<inputs.length;i++){if(s.predictions[i].some(g=>eq(g,data.test[i].output)))hits++;if(s.predictions[i].length&&eq(s.predictions[i][0],data.test[i].output))first++;}
      const r=result.modes[mode];r.tasks_solved+=Number(hits===inputs.length);r.task_fraction_sum+=hits/inputs.length;r.outputs+=inputs.length;r.correct_outputs+=hits;r.pass1_outputs+=first;r.predicted_outputs+=s.outputs;r.wrong_outputs+=s.outputs-hits;r.abstained_outputs+=inputs.length-s.outputs;r.ambiguous_outputs+=s.ambiguous;r.work+=s.work;r.transforms+=s.transforms;r.fit+=s.fit;r.elapsed_ms+=elapsed;
      row.modes[mode]={hits,first,predicted:s.outputs,ambiguous:s.ambiguous,work:s.work,transforms:s.transforms,fit:s.fit};
    }
    result.per_task.push(row);
  }
  result.status="PASS";return result;
}
const roster=[
  {
    "path": "data/evaluation/0934a4d8.json",
    "sha": "9f712b907b3fa5753bfc7f8aaf3c519539844d6d",
    "id": "0934a4d8"
  },
  {
    "path": "data/evaluation/16b78196.json",
    "sha": "4ac96e6607ab7977efbae53037884640e635bf0e",
    "id": "16b78196"
  },
  {
    "path": "data/evaluation/20270e3b.json",
    "sha": "cf801a8e3bdc6c7d9e836ed6385571eb87104d10",
    "id": "20270e3b"
  },
  {
    "path": "data/evaluation/269e22fb.json",
    "sha": "bc0c7d4a454206b295ee820dafc44fd495fe1943",
    "id": "269e22fb"
  },
  {
    "path": "data/evaluation/2ba387bc.json",
    "sha": "19d98df6fe05e479f2737d7eafee488bd808a03a",
    "id": "2ba387bc"
  },
  {
    "path": "data/evaluation/35ab12c3.json",
    "sha": "e52602ec679347d600862956098b15875c63a821",
    "id": "35ab12c3"
  },
  {
    "path": "data/evaluation/3e6067c3.json",
    "sha": "c70ac9b147f71e2177726b98f4eedfcb42474d17",
    "id": "3e6067c3"
  },
  {
    "path": "data/evaluation/4c3d4a41.json",
    "sha": "9748b7c70a5e9cc50ca203ec3679e8906483977d",
    "id": "4c3d4a41"
  },
  {
    "path": "data/evaluation/5545f144.json",
    "sha": "d37c11262e4adf78dc57a3badac9b8654ef13081",
    "id": "5545f144"
  },
  {
    "path": "data/evaluation/5dbc8537.json",
    "sha": "1e85ceb1c535c94ae282d27514c7d0e50f039aba",
    "id": "5dbc8537"
  },
  {
    "path": "data/evaluation/6e453dd6.json",
    "sha": "f1c8fe38bb9089f83d398aadfaf11681e2f85312",
    "id": "6e453dd6"
  },
  {
    "path": "data/evaluation/7666fa5d.json",
    "sha": "09ea729c14356b6ae1c27ee9630166fad233824c",
    "id": "7666fa5d"
  },
  {
    "path": "data/evaluation/7b80bb43.json",
    "sha": "16b6a1f62cb83c1036fca1c88a3c2c9225f36586",
    "id": "7b80bb43"
  },
  {
    "path": "data/evaluation/8698868d.json",
    "sha": "a7b6ec8d17428eb72a983faf803448eef1c1ab46",
    "id": "8698868d"
  },
  {
    "path": "data/evaluation/8b7bacbf.json",
    "sha": "60c16e098bdc6e8f0e587e9da94e719f5fe954b3",
    "id": "8b7bacbf"
  },
  {
    "path": "data/evaluation/9385bd28.json",
    "sha": "748355d4ff7649a9b4dc88f627079875fa601d87",
    "id": "9385bd28"
  },
  {
    "path": "data/evaluation/a251c730.json",
    "sha": "d4f1e7d9b3067c39813f2225ed0dfba579fdd4f5",
    "id": "a251c730"
  },
  {
    "path": "data/evaluation/a6f40cea.json",
    "sha": "875cb43beef726ad524187a2bf7e295054262f6d",
    "id": "a6f40cea"
  },
  {
    "path": "data/evaluation/b5ca7ac4.json",
    "sha": "27ebd1ba0495cc70f0b9abcbd976d11116044848",
    "id": "b5ca7ac4"
  },
  {
    "path": "data/evaluation/c4d067a0.json",
    "sha": "64e06e71399ce323ffeb85b907571c8bd1cb12f7",
    "id": "c4d067a0"
  },
  {
    "path": "data/evaluation/d59b0160.json",
    "sha": "11815a842e0cce180f1572715a3e021a746eb81d",
    "id": "d59b0160"
  },
  {
    "path": "data/evaluation/dbff022c.json",
    "sha": "2069f776b186391f62f6ba00309d4e1d155fcd37",
    "id": "dbff022c"
  },
  {
    "path": "data/evaluation/e3721c99.json",
    "sha": "edda6fd43b46c59747321da32996866c30c8b6dc",
    "id": "e3721c99"
  },
  {
    "path": "data/evaluation/eee78d87.json",
    "sha": "1d7aac16456373596c3ce1a78424b164a76b2a51",
    "id": "eee78d87"
  }
];
if(typeof require!=="undefined"&&require.main===module){const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");const tasks=roster.map(x=>{const b=fs.readFileSync(path.join(process.argv[2],x.path));if(crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==x.sha)throw Error("hash mismatch "+x.id);return {...x,data:JSON.parse(b.toString("utf8"))}});console.log(JSON.stringify(evaluateArc(tasks),null,2))}

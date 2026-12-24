#!/usr/bin/env node
'use strict';
// Forge offline opt-in adapter. Upstream solver files are never bundled or downloaded here.
const fs=require('node:fs'), http=require('node:http'), path=require('node:path'), crypto=require('node:crypto');
const {parseArgs}=require('node:util');
const pins={
 'solver-worker.js':'44a24d43bcc5c5812a7bf180798503c88cf70c77b7484ac9e6dae32584d03e35',
 'mesh_to_groom.js':'039e8d35534a364789cb26b2cecdfff186bef3b1f930043a2a255385fdfecdd5',
 'mesh_to_groom.wasm':'f2088cf031cb4b5fc591e5951538f0e0e28db8048af9900131eb8814924f307f',
 'mesh_to_groom_64.js':'2fb6a1df66fca265c4340bc36f7db987c1bd78cb2a364bcbfbb243578f84c3f7',
 'mesh_to_groom_64.wasm':'439fe9ae6c5dbc0ed79cfdb0120156bb35d74031c79051aaca0fa14a6631345e'
};
const digest=x=>crypto.createHash('sha256').update(x).digest('hex');
const revision='77e1a58f20c695d42f1124364e97740c1180e09f';
function readObj(file){
 const bytes=fs.readFileSync(file);
 if(bytes.length>32*1024*1024)throw Error('OBJ exceeds the bounded 32 MiB probe input.');
 const positions=[],indices=[];
 for(const row of bytes.toString('utf8').split(/\r?\n/)){
  const [kind,...vals]=row.replace(/#.*$/,'').trim().split(/\s+/);
  if(kind==='v'){
   if(vals.length!==3||vals.some(x=>!Number.isFinite(Number(x))))throw Error('Expected finite 3-component OBJ position.');
   positions.push(...vals.map(Number));
  }else if(kind==='f'){
   if(vals.length!==3)throw Error('Triangulate the OBJ before probing.');
   const ids=vals.map(x=>Number(x.split('/')[0])-1);
   if(new Set(ids).size!==3||ids.some(x=>!Number.isSafeInteger(x)||x<0))throw Error('Use positive OBJ face indices and non-degenerate indexed faces.');
   indices.push(...ids);
  }
 }
 const vertexCount=positions.length/3,triangleCount=indices.length/3;
 if(!vertexCount||!triangleCount||indices.some(i=>i>=vertexCount)||triangleCount>200000)throw Error('Invalid face indices or >200k triangles.');
 return {positions,indices,vertexCount,triangleCount,baseColorLinear:[.60,.38,.12],sha256:digest(bytes)};
}
function validated(d){
 if(!d||!Array.isArray(d.offsets)||!Array.isArray(d.positions)||d.offsets.length<1||
    d.positions.length%3||d.offsets[0]!==0||d.offsets.at(-1)!==d.positions.length/3||
    d.positions.some(x=>!Number.isFinite(x))||
    d.offsets.some((v,i)=>!Number.isSafeInteger(v)||v<0||(i>0&&v-d.offsets[i-1]<2)))throw Error('Malformed solver curve arrays.');
 return d.offsets.length-1;
}
async function run({checkout,hair,head,out,chromium}){
 const www=path.join(path.resolve(checkout),'web','public','wasm');
 const assets=new Map();
 for(const [name,sha] of Object.entries(pins)){
  const bytes=fs.readFileSync(path.join(www,name));if(digest(bytes)!==sha)throw Error('Pinned upstream checksum mismatch: '+name);
  assets.set('/wasm/'+name,bytes);
 }
 if(fs.existsSync(out))throw Error('Output path already exists; use a fresh directory.');
 const input=readObj(hair), headMesh=head?readObj(head):null;
 const pw=require(process.env.FORGE_PLAYWRIGHT_PATH||'playwright');
 const server=http.createServer((req,res)=>{
  const u=new URL(req.url,'http://localhost');
  res.setHeader('Cross-Origin-Opener-Policy','same-origin');
  res.setHeader('Cross-Origin-Embedder-Policy','require-corp');
  res.setHeader('Cache-Control','no-store');
  if(u.pathname==='/'){res.setHeader('Content-Type','text/html');res.end('<!doctype html><title>Forge AnyHair offline probe</title>');return;}
  if(!assets.has(u.pathname)){res.writeHead(404).end();return;}
  res.setHeader('Content-Type',u.pathname.endsWith('.wasm')?'application/wasm':'text/javascript');
  res.end(assets.get(u.pathname));
 });
 await new Promise((ok,bad)=>server.listen(0,'127.0.0.1',ok).on('error',bad));
 const origin='http://127.0.0.1:'+server.address().port;
 let browser;
 try {
  browser=await pw.chromium.launch({executablePath:chromium,headless:true,
    args:['--disable-background-networking','--no-default-browser-check']});
  const page=await browser.newPage({serviceWorkers:'block'});
  await page.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
  await page.goto(origin+'/');
  const output=await page.evaluate(({input,headMesh})=>new Promise(resolve=>{
   const w=new Worker('/wasm/solver-worker.js',{type:'module'});
   const finish=r=>{clearTimeout(timer);w.terminate();resolve(r);};
   const timer=setTimeout(()=>finish({ok:false,error:'Local solver timed out.'}),130000);
   const typed=v=>v&&({...v,positions:new Float32Array(v.positions),indices:new Int32Array(v.indices)});
   w.onerror=e=>finish({ok:false,error:e.message||'Local Worker failed.'});
   w.onmessage=e=>{
    const m=e.data;
    if(m.type==='boot'){
     w.postMessage({id:'forge',mesh:typed(input),headMesh:typed(headMesh),params:{frontAxis:3,partingMode:0,seed:12,strandCount:4096,pointsPerCurve:12,flowPrecision:2,threadMode:'single',rootRadiusMm:.32,tipRadiusMm:.08,volumeLoft:1,headClearanceMm:1.5}});
    }else if(m.type==='error')finish({ok:false,error:m.error});
    else if(m.type==='done'){
     const g=m.groom;finish({ok:true,stats:g.stats,
       render:{offsets:[...g.renderOffsets],positions:[...g.renderPositions]},
       guide:{offsets:[...g.guideOffsets],positions:[...g.guidePositions]}});
    }
   };
  }),{input,headMesh});
  if(!output.ok)throw Error(output.error);
  const render=validated(output.render),guide=validated(output.guide);
  fs.mkdirSync(out,{recursive:false});
  fs.writeFileSync(path.join(out,'curves.json'),JSON.stringify(output));
  const manifest={upstream:'AnyHair v1.3.0',revision,assets:pins,inputSha256:input.sha256,headSha256:headMesh?.sha256??null,
   inputTriangles:input.triangleCount,generated:{render,guide},coordinateSystem:'meters, Z up, +Y front',
   note:render<20?'Too few render curves for this fixed probe. Inspect open strands / scalp fit; do not adopt.':'Compare fixed-angle silhouettes and confirm root/pose behavior before adoption.'};
  fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');console.log(JSON.stringify(manifest));
 }finally{try{if(browser)await browser.close();}finally{server.close();}}
}
(async()=>{
 const {values}=parseArgs({options:{checkout:{type:'string'},hair:{type:'string'},head:{type:'string'},out:{type:'string'},chromium:{type:'string'},help:{type:'boolean'}}});
 if(values.help){console.log('node scripts/anyhair_probe.cjs --checkout DIR --hair HAIR.obj [--head PROXY.obj] --out NEW_DIR [--chromium CHROME]');return;}
 if(!values.checkout||!values.hair||!values.out)throw Error('Required flags: --checkout, --hair, --out. See --help.');
 await run(values);
})().catch(e=>{console.error(e.message);process.exitCode=1;});

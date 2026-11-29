/** Drive the pinned upstream runtime in Chromium over CDP, with no Node dependencies. */
import { spawn, execFileSync } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { readFile,writeFile,mkdtemp,mkdir,rename,rm,stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join,resolve } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { createHash } from "node:crypto";
import { demo,neutral,shots } from "./timeline.mjs";

const PIN="028bd9a61c1f65f2b73f2a41460ba01eb9221dee";
const [rootArg,modelArg,outArg,duration="12",voiceFile,kind]=process.argv.slice(2);
if(!outArg) throw new Error("Usage: node render.mjs UPSTREAM MODEL_DIR NEW_OUT [SECONDS] [TIMING_JSON|-] [quick]");
const root=resolve(rootArg), model=resolve(modelArg), out=resolve(outArg);
const seconds=Number(duration),size=600,fps=30,count=Math.round(seconds*fps);
const resume=process.env.KESHIN_RESUME==="1";
const hash=buffer=>createHash("sha256").update(buffer).digest("hex");
if(!Number.isFinite(seconds)||seconds<0||seconds>60) throw new Error("Invalid duration");
if(execFileSync("git",["-C",root,"rev-parse","HEAD"],{encoding:"utf8"}).trim()!==PIN)
  throw new Error("Keshin2D checkout does not match the pinned revision");
const runtime=["index.html","js/avatar.js","js/keyshape.js","js/lipsync.js"];
if(execFileSync("git",["-C",root,"diff","HEAD","--",...runtime]).length)
  throw new Error("Upstream runtime contains local edits");
const voice=voiceFile&&voiceFile!=="-"?JSON.parse(await readFile(voiceFile,"utf8")):null;
const data=JSON.parse(await readFile(join(model,"model.json"),"utf8"));
const routes=new Map(runtime.map(file=>[file==="index.html"?"/":"/"+file,join(root,file)]));
routes.set("/models/review/model.json",join(model,"model.json"));
for(const layer of data.layers){
  if(!/^[a-zA-Z0-9_-]+\.png$/.test(layer.src))throw new Error("Unsupported part filename");
  routes.set("/models/review/parts/"+layer.src,join(model,"parts",layer.src));
}
const hook=await readFile(join(import.meta.dirname,"offline.mjs"),"utf8");
const marker="} else requestAnimationFrame(frame);";
const engine=await readFile(join(root,"js/avatar.js"),"utf8");
if(engine.split(marker).length!==2)throw new Error("Unrecognized offline insertion point");
const adapted=engine.replace(marker,"} else if (!q.has('forgeOffline')) requestAnimationFrame(frame);")+"\n"+hook;
const modelHashes=await Promise.all([...routes.entries()].filter(([url])=>url.startsWith("/models/"))
  .map(async([url,file])=>[url,hash(await readFile(file))]));
const driver=await Promise.all(["render.mjs","offline.mjs","timeline.mjs"].map(async file=>
  hash(await readFile(join(import.meta.dirname,file)))));
const browser=process.env.CHROMIUM||"chromium";
const browserVersion=execFileSync(browser,["--version"],{encoding:"utf8"}).trim();
const settings=JSON.stringify({upstream:PIN,driver,modelHashes,voice,browserVersion,size,fps,count,kind:kind||null})+"\n";
if(resume){
  if(await readFile(join(out,"settings.json"),"utf8")!==settings)
    throw new Error("Render settings or assets changed. Use a new output directory.");
}else{
  await mkdir(out,{recursive:false});
  await writeFile(join(out,"settings.json"),settings);
}
await mkdir(join(out,"frames"),{recursive:true});
const profile=await mkdtemp(join(tmpdir(),"forge-keshin-"));
const server=createServer(async(req,res)=>{
  const path=new URL(req.url,"http://localhost").pathname;
  if(!routes.has(path)){res.writeHead(404).end();return;}
  try{
    const content=path==="/js/avatar.js"?adapted:await readFile(routes.get(path));
    const type=path==="/"?"text/html":path.endsWith(".js")?"text/javascript":
      path.endsWith(".png")?"image/png":"application/json";
    res.writeHead(200,{"Content-Type":type,"Cache-Control":"no-store"}).end(content);
  }catch{res.writeHead(500).end();}
});
server.listen(0,"127.0.0.1");
await once(server,"listening");
const address="http://127.0.0.1:"+server.address().port;
const chrome=spawn(browser,["--headless=new","--no-sandbox",
  "--disable-dev-shm-usage","--disable-background-networking","--no-first-run","--use-gl=angle",
  "--use-angle=swiftshader","--enable-unsafe-swiftshader","--remote-debugging-port=0",
  "--user-data-dir="+profile,"about:blank"],{stdio:["ignore","ignore","pipe"]});
let socket;
try{
  const ws=await new Promise((ok,no)=>{
    const timeout=setTimeout(()=>no(new Error("Chromium startup timeout")),15000);
    let stderr="";
    chrome.stderr.on("data",chunk=>{
      stderr+=chunk;
      const match=stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if(match){clearTimeout(timeout);ok(match[1]);}
    });
    chrome.once("error",no);
  });
  const pages=await(await fetch("http://"+new URL(ws).host+"/json/list")).json();
  socket=new WebSocket(pages.find(p=>p.type==="page").webSocketDebuggerUrl);
  await once(socket,"open");
  let id=0;
  const pending=new Map();
  socket.addEventListener("message",event=>{
    const m=JSON.parse(event.data),entry=pending.get(m.id);
    if(entry){
      pending.delete(m.id);clearTimeout(entry.timer);
      m.error?entry.no(new Error(m.error.message)):entry.ok(m.result);
    }
  });
  const cdp=(method,params={})=>new Promise((ok,no)=>{
    const key=++id;
    const timer=setTimeout(()=>{pending.delete(key);no(new Error("CDP timeout "+method));},25000);
    pending.set(key,{ok,no,timer});socket.send(JSON.stringify({id:key,method,params}));
  });
  const evaluate=async expression=>{
    const result=await cdp("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(result.exceptionDetails)throw new Error(result.exceptionDetails.exception?.description||result.exceptionDetails.text);
    return result.result.value;
  };
  await cdp("Page.enable");
  await cdp("Emulation.setDeviceMetricsOverride",{width:size,height:size,deviceScaleFactor:1,mobile:false});
  await cdp("Page.addScriptToEvaluateOnNewDocument",{source:
    "let forgeSeed=129441; Math.random=()=>((forgeSeed=Math.imul(forgeSeed,1664525)+1013904223>>>0)/4294967296);"});
  const reset=async()=>{
    await cdp("Page.navigate",{url:address+"/?model=review&forgeOffline=1&ui=0&bg=white&mode=manual"});
    for(let i=0;i<160;i++){
      if(await evaluate("typeof window.__forgeFrame === 'function'").catch(()=>false))return;
      await sleep(100);
    }
    throw new Error("Keshin2D model was not ready");
  };
  const capture=async file=>{
    const result=await cdp("Page.captureScreenshot",{format:"png",captureBeyondViewport:false});
    const buffer=Buffer.from(result.data,"base64");
    await writeFile(join(out,file+".tmp"),buffer);
    await rename(join(out,file+".tmp"),join(out,file));
    return hash(buffer);
  };
  await reset();
  const renderer=await evaluate("window.__forgeGl()");
  const fixedShot=async pose=>{
    await reset();
    await evaluate("(()=>{const state="+JSON.stringify(neutral(pose))+
      ";for(let i=0;i<42;i++)window.__forgeFrame(state);})()");
  };
  const photographs=kind==="quick"?{neutral:shots.neutral,left:shots.left}:shots;
  const hashes={};
  for(const [name,pose] of Object.entries(photographs)){
    await fixedShot(pose);hashes[name]=await capture(name+".png");
    if(name==="neutral" && kind!=="quick"){
      const mesh=await evaluate("window.__forgeMesh()");
      await writeFile(join(out,"mesh.json"),JSON.stringify(mesh)+"\n");
    }
  }
  await fixedShot(photographs.neutral);
  if(await capture("repeat-neutral.png")!==hashes.neutral)throw new Error("Fixed-frame reset differed");
  await reset();
  let lastTick=0;
  const snapshots=[];
  const seek=async frame=>{
    const tick=(frame+1)*2;
    if(lastTick>tick){await reset();lastTick=0;}
    const states=[];
    for(let n=lastTick;n<tick;n++)states.push(demo(n/60,voice));
    lastTick=tick;
    return evaluate(JSON.stringify(states)+".reduce((_,s)=>window.__forgeFrame(s),null)");
  };
  for(let i=0;i<count;i++){
    const state=await seek(i);
    const file="frames/"+String(i).padStart(5,"0")+".png";
    if(!resume||!await stat(join(out,file)).then(info=>info.isFile()&&info.size>0,()=>false))await capture(file);
    if(i%6===0)snapshots.push(state);
    if(i%60===0)console.log("Frame",i);
  }
  let rewindEqual=null;
  if(count>=30){
    await seek(18);
    rewindEqual=await capture("seek-check.png")===hash(await readFile(join(out,"frames/00018.png")));
    if(!rewindEqual)throw new Error("Backward seek replay changed the frame");
  }
  await writeFile(join(out,"render.json"),JSON.stringify({renderer,seed:129441,fps,simulationHz:60,frames:count,
    resetEqual:true,rewindEqual,layerCount:data.layers.length,hashes,snapshots},null,2)+"\n");
}finally{
  socket?.close();
  server.closeAllConnections();
  await new Promise(ok=>server.close(ok));
  if(chrome.exitCode===null){
    try{chrome.kill("SIGTERM");await Promise.race([once(chrome,"exit"),sleep(2000)]);}catch{}
  }
  await rm(profile,{recursive:true,force:true,maxRetries:5,retryDelay:120});
}

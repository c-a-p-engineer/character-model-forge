/** Drive an independent three-vrm viewer in headless Chromium over CDP. */
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile, writeFile, mkdtemp, mkdir, rm } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";

import { demoState, fps as snsFps, duration as snsDuration } from "./sns_motion.mjs";
import { jointCases } from "./joint_motion.mjs";
import { motionPlan, motionState, vowels } from "./motion.mjs";

const out = resolve(process.argv[2]);
const quality = process.argv.includes("--joints");
const sns = process.argv.includes("--sns");
const stylized = process.argv.includes("--stylized");
const speechOnly = process.argv.includes("--speech-only");
const modularStudy = process.argv.includes("--modular-study");
const hairStudy = process.argv.includes("--hair-study");
const stills = process.argv.includes("--stills");
const bodyStudy = process.argv.includes("--body-study");
const voiceDirectory = process.argv.slice(3).find(value => !value.startsWith("--"));
const library = import.meta.dirname;
const profile = await mkdtemp(join(tmpdir(), "forge-paper-chromium-"));
const server = createServer(async (request, response) => {
  const path = new URL(request.url, "http://localhost").pathname;
  const file = path === "/" ? join(library, "index.html")
    : ["/viewer.mjs", "/motion.mjs", "/joint_metrics.mjs", "/stylized.mjs", "/sns.mjs"].includes(path) ? join(library, path)
    : ["/paper-avatar.vrm", "/export.json", "/stylized-avatar.vrm", "/stylized-export.json"].includes(path) ? join(out, path)
    : /^\/node_modules\/[a-zA-Z0-9@_.\/-]+\.js$/.test(path) && path.split("/").every(p => p !== "..")
      ? join(library, path) : null;
  try {
    if (!file) throw new Error("Unknown path");
    const type = path === "/" ? "text/html" : path.endsWith(".vrm")
      ? "application/octet-stream" : "text/javascript";
    let data = await readFile(file);
    if (path === "/" && sns) data = data.toString().replace("/viewer.mjs", "/sns.mjs");
    else if (path === "/" && stylized) data = data.toString().replace("/viewer.mjs", "/stylized.mjs");
    response.writeHead(200, { "Content-Type": type }).end(data);
  } catch {
    if (!response.headersSent) response.writeHead(404);
    response.end();
  }
});
server.listen(0, "127.0.0.1");
await once(server, "listening");

const chromium = spawn(process.env.CHROMIUM || "chromium", [
  "--headless", "--no-sandbox", "--disable-dev-shm-usage", "--no-first-run",
  "--disable-background-networking", "--use-gl=angle", "--use-angle=swiftshader",
  "--enable-unsafe-swiftshader", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
  "about:blank",
], { stdio: ["ignore", "ignore", "pipe"] });
let socket;
let stderr = "";
let sequence = 0;
let deadline;
const requests = new Map();

async function evaluate(expression) {
  const id = ++sequence;
  const result = new Promise((resolve, reject) => requests.set(id, { resolve, reject }));
  socket.send(JSON.stringify({ id, method: "Runtime.evaluate", params: { expression, returnByValue: true } }));
  const reply = await result;
  if (reply.exceptionDetails) throw new Error(reply.exceptionDetails.exception?.description ?? reply.exceptionDetails.text);
  return reply.result.value;
}

async function capture(path, angle, tilt = 0, wave = 0, wrist = 0) {
  const base64 = await evaluate(`window.paperFrame(${angle}, ${tilt}, ${wave}, ${wrist})`);
  await writeFile(path, Buffer.from(base64, "base64"));
}

async function renderSocial(status) {
  const clips=JSON.parse(await readFile(join(out,"sns-audio.json"),"utf8"));
  const frames=join(out,"sns-frames");
  await mkdir(frames,{recursive:true});
  const seen=new Set();
  let maxFloorCorrection=0;
  // The introduction starts on original art, so capture VRM only during the transition onward.
  for (let i=66;i<snsFps*snsDuration;i++) {
    const state=demoState(i/snsFps,clips,clips.length===0);
    for (const [name,value] of Object.entries(state.mouth))
      if (value>.25 && status.vowels.includes(name)) seen.add(name);
    const result=await evaluate(`window.snsFrame(${JSON.stringify(state)})`);
    maxFloorCorrection=Math.max(maxFloorCorrection,Math.abs(result.floor));
    await writeFile(join(frames,`${String(i).padStart(4,"0")}.jpg`),Buffer.from(result.jpeg,"base64"));
  }
  await writeFile(join(out,"sns-viewer.json"),JSON.stringify({...status,fps:snsFps,
    firstFrame:66,renderedFrames:snsFps*snsDuration-66,activeVisemes:[...seen].sort(),maxFloorCorrection},null,2)+"\n");
}

async function renderStylized(status) {
  const poses = await evaluate("window.stylizedPoses");
  async function render(path, state) {
    const data = await evaluate(`window.stylizedFrame(${JSON.stringify(state)})`);
    await writeFile(path, Buffer.from(data, "base64"));
  }
  if (modularStudy) {
    for (const [id,state] of Object.entries(poses)) await render(join(out,`${id}.png`),state);
    let frames=0;
    if (!stills) for (;frames<48;frames++) {
      const t=frames/48;
      const pulse=Math.sin(Math.PI*(frames-32)/16)**2;
      const state=t<2/3 ? {azimuth:frames*360/32} : {azimuth:25,
        blink:Math.max(0,Math.sin((frames-32)*.9))**12,aa:pulse,viseme:pulse>.24 ? "aa" : undefined,
        angles:{rightUpperArm:[0,0,.72*pulse],rightLowerArm:[-.52*pulse,0,.5*pulse],
          leftUpperLeg:[.33*pulse,0,0],leftLowerLeg:[-.4*pulse,0,0],head:[0,.2*pulse,0]}};
      await render(join(out,`frame-${String(frames).padStart(3,"0")}.png`),state);
    }
    await writeFile(join(out,"modular-viewer.json"),JSON.stringify({...status,frames},null,2)+"\n");
    return;
  }
  if (hairStudy) {
    const views = Object.fromEntries([0,45,90,135,180].map(angle =>
      [`hair-${angle}`,{face:true,azimuth:angle}]));
    Object.assign(views, {
      "hair-top":{face:true,azimuth:15,pitch:1.38},
      "hair-close":{face:true,azimuth:45,closeup:true},
      "hair-wire":{face:true,azimuth:45,wire:true},
    });
    for (const angle of [0,45,180]) for (const material of ["clay","unlit"])
      views[`hair-${angle}-${material}`] = {face:true,azimuth:angle,material};
    for (const [id,state] of Object.entries(views)) await render(join(out,`${id}.png`),state);
    const timeline = [];
    if (!stills) for (let frame=0; frame<72; frame++) {
      const motion=frame>=48 ? Math.sin((frame-48)/24*2*Math.PI) : 0;
      const state={face:true,azimuth:frame<48 ? frame*7.5 : 30,
        angles:{head:[0,.27*motion,.09*motion]},
        hair:{hair_tuft:.14*motion,hair_tuft_mid:-.22*motion,hair_tuft_tip:.24*motion}};
      const filename=`hair-motion-${String(frame).padStart(3,"0")}.png`;
      await render(join(out,filename),state);
      timeline.push(filename);
    }
    await writeFile(join(out,"hair-viewer.json"),JSON.stringify({...status,views:Object.keys(views),timeline},null,2)+"\n");
    return;
  }
  for (const [id, pose] of Object.entries(poses)) await render(join(out,`${id}.png`),pose);
  if (stills) {
    await writeFile(join(out,"stylized-viewer.json"),JSON.stringify({...status,renderedStills:Object.keys(poses)},null,2)+"\n");
    return;
  }
  const influence = (pose, amount) => Object.fromEntries(Object.entries(pose.angles)
    .map(([name, angles]) => [name, angles.map(angle => angle*amount)]));
  const bodyPhases = [
    ["walk","その場で歩行",36,p => {
      const step=2*Math.PI*2*p;
      const beat=Math.sin(step);
      return {azimuth:34,angles:{
        leftUpperLeg:[.41*beat,0,0],rightUpperLeg:[-.41*beat,0,0],
        leftLowerLeg:[.68*Math.max(0,-beat),0,0],rightLowerLeg:[.68*Math.max(0,beat),0,0],
        leftUpperArm:[-.32*beat,0,.06],rightUpperArm:[.32*beat,0,-.06],
        leftFoot:[-.18*beat,0,0],rightFoot:[.18*beat,0,0],
        head:[0,.05*beat,0],
      }};
    }],
    ["wave","手を振る",36,p => {
      const lift=Math.sin(Math.PI*p)**.55;
      return {azimuth:-17,angles:{
        rightUpperArm:[-.18*lift,0,-.82*lift],rightLowerArm:[-.28*lift,0,-.80*lift],
        rightHand:[0,0,.32*lift*Math.sin(8*Math.PI*p)],head:[0,-.07*lift,.10*lift],
      }};
    }],
  ];
  const phases = bodyStudy ? bodyPhases : [
    ["turn", "360° 回転", 54, p => ({ azimuth:360*p })],
    ...[["shoulder","肩と袖"],["elbow","肘を曲げる"],["knee","膝を曲げる"],["head-turn","首を回す"]]
      .map(([id,label]) => [id,label,24,p => ({ azimuth:poses[id].azimuth,
        angles:influence(poses[id], Math.sin(Math.PI*p)**2) })]),
    ["blink","まばたき",24,p => ({ face:true,blink:Math.max(0,Math.sin(4*Math.PI*p))**8 })],
  ];
  if (poses.grip && !bodyStudy) {
    phases.push(
      ["grip","指の開閉",26,p => ({ ...poses.grip,angles:influence(poses.grip,Math.sin(Math.PI*p)**2) })],
      ["cowlick","アホ毛の動き",24,p => ({ face:true,hair:{
        hair_tuft_mid:.26*Math.sin(2*Math.PI*p),hair_tuft_tip:.35*Math.sin(2*Math.PI*p-.25),
      } })],
    );
  }
  const frames = join(out,"frames");
  await mkdir(frames);
  const chapters = [];
  let index = 0;
  for (const [id,label,count,pose] of phases) {
    chapters.push({ id,label,start:index,count });
    for (let i=0; i<count; i++) {
      const filename = `${String(index++).padStart(3,"0")}.png`;
      await render(join(frames,filename),pose(i/(count-1)));
    }
  }
  const fps = 18;
  const speech = voiceDirectory && !bodyStudy ? JSON.parse(await readFile(join(voiceDirectory,"zundamon-timing.json"),"utf8")) : null;
  let speechReport;
  if (speech) {
    const leadFrames = 6;
    if (!(speech.duration_seconds > 0) || !speech.credit)
      throw new Error("Speech timing must include a positive duration and credit");
    const count = leadFrames+Math.ceil((speech.duration_seconds+.4)*fps);
    const sequence = [];
    chapters.push({ id:"speech",label:"ずんだもんの発話・口パク",start:index,count });
    speechReport = { startSeconds:(index+leadFrames)/fps, durationSeconds:speech.duration_seconds,
      credit:speech.credit, sequence };
    for (let frame=0; frame<count; frame++) {
      const time = (frame-leadFrames)/fps;
      const viseme = time>=0 && time<speech.duration_seconds
        ? motionState({id:"speech",count},frame-leadFrames,fps,speech,0).expressions[0] : undefined;
      sequence.push(viseme ?? null);
      const filename = `${String(index++).padStart(3,"0")}.png`;
      await render(join(frames,filename),{face:true,viseme,angles:{
        head:[0,time>0 && time<speech.duration_seconds ? .043*Math.sin(2*time) : 0,0],
      }});
    }
    if (!Object.values(vowels).every(name => sequence.includes(name)) ||
        sequence[0] !== null || sequence.at(-1) !== null) {
      throw new Error("Speech must exercise all vowels and reset the mouth in silence");
    }
  }
  await writeFile(join(out,"stylized-viewer.json"), JSON.stringify({
    ...status, fps, frameCount:index, chapters, speech:speechReport,
  },null,2)+"\n");
}

async function verify() {
  const address = await new Promise((resolve, reject) => {
    chromium.on("error", reject);
    chromium.on("exit", code => {
      reject(new Error(`Chromium exited ${code}: ${stderr.slice(-1500)}`));
      for (const { reject } of requests.values()) reject(new Error("Chromium exited"));
    });
    chromium.stderr.on("data", bytes => {
      stderr = (stderr + bytes.toString()).slice(-12000);
      const match = stderr.match(/DevTools listening on ws:\/\/(127\.0\.0\.1:\d+)\//);
      if (match) resolve(match[1]);
    });
  });
  const url = `http://127.0.0.1:${server.address().port}/`;
  const target = await fetch(`http://${address}/json/new?${encodeURIComponent(url)}`, { method: "PUT" });
  if (!target.ok) throw new Error(`Cannot open verifier page: ${target.status}`);
  socket = new WebSocket((await target.json()).webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  socket.addEventListener("message", event => {
    const { id, result, error } = JSON.parse(event.data);
    const request = requests.get(id);
    if (!request) return;
    requests.delete(id);
    if (error) request.reject(new Error(error.message));
    else request.resolve(result);
  });
  let status;
  for (let attempt = 0; attempt < 600; attempt++) {
    status = await evaluate("window.paperStatus");
    if (status?.error) throw new Error(status.error);
    if (status?.ready) break;
    await pause(50);
  }
  if (!status?.ready) throw new Error("Timed out while loading VRM");
  if (sns) {
    await renderSocial(status);
    return;
  }
  if (stylized) {
    await renderStylized(status);
    return;
  }
  if (await evaluate("typeof window.hybridView === 'function'")) {
    for (const angle of [0, 45, 90, 180, 270]) {
      const frame = await evaluate(`window.hybridView(${angle})`);
      await writeFile(join(out,`hybrid-${angle}.png`),Buffer.from(frame,"base64"));
    }
  }
  const bindPose = await evaluate("window.paperBindFrame()");
  await writeFile(join(out, "bind-pose.png"), Buffer.from(bindPose, "base64"));
  await capture(join(out, "front.png"), 0);
  await capture(join(out, "left.png"), -15);
  await capture(join(out, "right.png"), 15);
  await capture(join(out, "wave.png"), 0, -.06, 1, .15);
  for (const preset of Object.keys(status.expressionChecks)) {
    const data = await evaluate(`window.paperSequenceFrame(${JSON.stringify({ expressions: [preset] })})`);
    await writeFile(join(out, `face-${preset}.png`), Buffer.from(data, "base64"));
  }
  for (const [name, state] of [
    ["neutral", {}],
    ...Object.keys(status.hairChecks).map(name => [name, { hair: { [name]: .26 } }]),
  ]) {
    const data = await evaluate(`window.paperSequenceFrame(${JSON.stringify(state)})`);
    await writeFile(join(out, `hair-${name}.png`), Buffer.from(data, "base64"));
  }
  if (quality) {
    const cases = join(out, "joint-frames");
    await mkdir(cases);
    const checks = [];
    const fps = 12;
    const framesPerCase = 13;
    let index = 0;
    for (const [id, label, state] of jointCases) {
      const start = index;
      for (let frame=0; frame<framesPerCase; frame++) {
        const p = frame / (framesPerCase-1);
        const payload = JSON.stringify(state(p));
        const base64 = await evaluate(`window.paperSequenceFrame(${payload}, ${status.jointMargin ?? 1.24})`);
        const filename = `${String(index++).padStart(3, "0")}.png`;
        await writeFile(join(cases, filename), Buffer.from(base64, "base64"));
        if ([0,3,6,9,12].includes(frame)) {
          const metrics = await evaluate(`window.paperJointMetrics(${payload})`);
          checks.push({id,label,frame,filename,metrics});
        }
      }
      if (index !== start+framesPerCase) throw new Error("Incomplete joint capture");
    }
    await writeFile(join(out, "joint-viewer.json"), JSON.stringify({
      ...status, fps, framesPerCase, frameCount:index, checks,
    }, null, 2) + "\n");
    return;
  }
  if (voiceDirectory) {
    const voice = JSON.parse(await readFile(join(voiceDirectory, "zundamon-timing.json"), "utf8"));
    const fps = 24;
    const plan = motionPlan(voice, fps);
    const phases = speechOnly ? plan.phases.filter(phase => phase.id === "speech")
      .map(phase => ({ ...phase,start:0 })) : plan.phases;
    const seen = new Set();
    const frames = join(out, "frames");
    await mkdir(frames);
    for (const phase of phases) {
      for (let i = 0; i < phase.count; i++) {
        const state = motionState(phase, i, fps, voice, plan.speechLead);
        if (phase.id === "speech") for (const name of state.expressions) seen.add(name);
        const data = await evaluate(`window.paperSequenceFrame(${JSON.stringify(state)})`);
        await writeFile(join(frames, `${String(phase.start + i).padStart(3, "0")}.png`),
          Buffer.from(data, "base64"));
      }
    }
    if (!["aa", "ih", "ou", "ee", "oh"].every(name => seen.has(name))) {
      throw new Error(`Speech fixture did not exercise all five vowels: ${[...seen]}`);
    }
    await writeFile(join(out, "viewer.json"), JSON.stringify({
      ...status, independentViewer: "three-vrm 3.6.0 / three.js 0.180.0",
      frameCount: speechOnly ? phases[0].count : plan.frames, fps,
      speechStartSeconds: speechOnly ? plan.speechLead : plan.speechStartSeconds,
      voiceSeconds: voice.duration_seconds, speechVisemes: [...seen].sort(), phases,
    }, null, 2) + "\n");
    return;
  }
  const frames = join(out, "frames");
  await mkdir(frames);
  const count = 60;
  for (let i = 0; i < count; i++) {
    const t = (i % 20) / 19;
    const pulse = Math.sin(Math.PI * t) ** 2;
    const angle = i < 20 ? 15 * Math.sin(Math.PI * 2 * t) : 0;
    const tilt = i >= 20 && i < 40 ? .16 * Math.sin(Math.PI * 2 * t) : 0;
    const wave = i >= 40 ? pulse : 0;
    await capture(join(frames, `${String(i).padStart(3, "0")}.png`),
      angle, tilt, wave, .20 * wave * Math.sin(4 * Math.PI * t));
  }
  await writeFile(join(out, "viewer.json"), JSON.stringify({
    ...status, independentViewer: "three-vrm 3.6.0 / three.js 0.180.0",
    frameCount: count, fps: 15,
  }, null, 2) + "\n");
}

try {
  const timeout = new Promise((_, reject) => {
    deadline = setTimeout(() => reject(new Error(`Verification timed out: ${stderr.slice(-1500)}`)), sns ? 900000 : voiceDirectory || quality || stylized ? 220000 : 120000);
  });
  await Promise.race([verify(), timeout]);
} finally {
  clearTimeout(deadline);
  socket?.close();
  chromium.kill();
  server.closeAllConnections();
  server.close();
  if (chromium.exitCode === null && chromium.signalCode === null) await once(chromium, "exit");
  await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}

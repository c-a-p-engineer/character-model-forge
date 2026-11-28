/** Drive an independent three-vrm viewer in headless Chromium over CDP. */
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile, writeFile, mkdtemp, mkdir, rm } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";

import { jointCases } from "./joint_motion.mjs";
import { motionPlan, motionState } from "./motion.mjs";

const out = resolve(process.argv[2]);
const quality = process.argv.includes("--joints");
const voiceDirectory = process.argv.slice(3).find(value => !value.startsWith("--"));
const library = import.meta.dirname;
const profile = await mkdtemp(join(tmpdir(), "forge-paper-chromium-"));
const server = createServer(async (request, response) => {
  const path = new URL(request.url, "http://localhost").pathname;
  const file = path === "/" ? join(library, "index.html")
    : ["/viewer.mjs", "/motion.mjs", "/joint_metrics.mjs"].includes(path) ? join(library, path)
    : ["/paper-avatar.vrm", "/export.json"].includes(path) ? join(out, path)
    : /^\/node_modules\/[a-zA-Z0-9@_.\/-]+\.js$/.test(path) && path.split("/").every(p => p !== "..")
      ? join(library, path) : null;
  try {
    if (!file) throw new Error("Unknown path");
    const type = path === "/" ? "text/html" : path.endsWith(".vrm")
      ? "application/octet-stream" : "text/javascript";
    const data = await readFile(file);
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
  if (!status?.ready) throw new Error("Timed out while loading paper VRM");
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
        const base64 = await evaluate(`window.paperSequenceFrame(${payload}, 1.24)`);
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
    const seen = new Set();
    const frames = join(out, "frames");
    await mkdir(frames);
    for (const phase of plan.phases) {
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
      frameCount: plan.frames, fps, speechStartSeconds: plan.speechStartSeconds,
      voiceSeconds: voice.duration_seconds, speechVisemes: [...seen].sort(), phases: plan.phases,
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
    deadline = setTimeout(() => reject(new Error(`Verification timed out: ${stderr.slice(-1500)}`)), voiceDirectory || quality ? 220000 : 120000);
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

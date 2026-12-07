import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {glbJSON,loadMotion,bindAvatar,analyze} from './engine.mjs';
const load=async f=>(new Uint8Array(await fs.readFile(f))).buffer;
const [clip,a,b]=process.argv.slice(2);
if(!clip||!a||!b) throw Error('Usage: node scripts/smoke.mjs RUN.vrma LONG.vrm SHORT.vrm');
const m=await loadMotion(await load(clip));
assert.ok(m.contact,'run the Forge gait generator to supply stance metadata');
const models=await Promise.all([a,b].map(async f=>bindAvatar(await load(f),f,m)));
const results=models.map(v=>analyze(v,m,60,true));
assert.equal(results[0].sampledPoses,results[1].sampledPoses);
assert.ok(results[0].hipsRetargetScale>results[1].hipsRetargetScale);
assert.ok(results[0].metrics.left.stanceAnkleDriftMeters<.002);
assert.ok(results[1].metrics.left.stanceAnkleDriftMeters>.006);
assert.equal(analyze(models[0],m,60,false).metrics.left.stanceAnkleDriftMeters,null);
for(const model of models){
 model.seek(0);const from=model.bones().leftFoot;
 model.seek(m.animation.duration);model.seek(m.animation.duration*.18);const after=model.bones().leftFoot;
 assert.ok(from.distanceTo(after)>0.10,'seek after reaching the endpoint');
 model.seek(0);assert.ok(from.distanceTo(model.bones().leftFoot)<1e-6,'restart at the same pose');
}
assert.throws(()=>glbJSON(new ArrayBuffer(8)));
await assert.rejects(loadMotion(await load(clip),50),/Choose a VRMA clip/);
console.log(JSON.stringify(results,null,2));

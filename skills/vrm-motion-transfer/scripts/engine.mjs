import {AnimationMixer, LoopOnce, Quaternion, Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {VRMLoaderPlugin} from '@pixiv/three-vrm';
import {createVRMAnimationClip, VRMAnimationLoaderPlugin, VRMLookAtQuaternionProxy} from '@pixiv/three-vrm-animation';

const segments = ['Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes'];
export const boneNames = ['hips','spine','chest','upperChest','neck','head', ...['left','right'].flatMap(s=>segments.map(p=>s+p))];
const point=(n)=>n.getWorldPosition(new Vector3());
const orient=(n)=>n.getWorldQuaternion(new Quaternion());
const round=(n)=>Math.round(n*1e6)/1e6;
export function glbJSON(ab) {
  const v=new DataView(ab);
  if(ab.byteLength<20 || v.getUint32(0,true)!==0x46546c67 || v.getUint32(4,true)!==2 || v.getUint32(8,true)!==ab.byteLength || v.getUint32(16,true)!==0x4e4f534a) throw Error('Valid embedded GLB required');
  const size=v.getUint32(12,true);
  if(size>ab.byteLength-20) throw Error('GLB JSON chunk exceeds file size');
  const d=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,20,size)));
  if([...(d.buffers??[]),...(d.images??[])].some(x=>x.uri&&!x.uri.startsWith('data:'))) throw Error('External asset URIs are not supported; embed them before comparing');
  return d;
}
export function gaitContact(doc,index,duration) {
  const meta=doc.animations?.[index]?.extras;
  if(meta?.mode!=='in-place') return null;
  const {period,stanceFraction,treadmillSpeedMps}=meta;
  if(!Number.isFinite(period)||period<.1||Math.abs(period-duration)>.005||!(stanceFraction>0&&stanceFraction<1)||!Number.isFinite(treadmillSpeedMps)||treadmillSpeedMps<0) return null;
  return {period,stanceFraction,treadmillSpeedMps};
}
function loader() {
  return new GLTFLoader().register(p=>new VRMLoaderPlugin(p)).register(p=>new VRMAnimationLoaderPlugin(p));
}
export async function loadMotion(ab,index=0) {
  const d=glbJSON(ab);
  if(d.extensions?.VRMC_vrm_animation?.specVersion!=='1.0') throw Error('VRMA 1.0 required');
  const a=(await loader().parseAsync(ab,'')).userData.vrmAnimations?.[index];
  if(!a||!Number.isFinite(a.duration)||a.duration<=0||a.duration>30) throw Error('Choose a VRMA clip between 0 and 30 seconds');
  return {animation:a,contact:gaitContact(d,index,a.duration), index};
}
export async function bindAvatar(ab,name,motion) {
  const d=glbJSON(ab);
  if(d.extensions?.VRMC_vrm?.specVersion!=='1.0') throw Error('VRM 1.0 required: '+name);
  const {userData}=await loader().parseAsync(ab,'');
  const vrm=userData.vrm;
  if(!vrm?.humanoid) throw Error('Humanoid mapping missing: '+name);
  if(vrm.lookAt) {const proxy=new VRMLookAtQuaternionProxy(vrm.lookAt);proxy.name='vrmMotionTransferLookAt';vrm.scene.add(proxy);}
  const nodes={};
  for(const n of boneNames) {
    const k=vrm.humanoid.getRawBoneNode(n);if(k)nodes[n]=k;
  }
  vrm.scene.updateMatrixWorld(true);
  const rest=Object.fromEntries(Object.entries(nodes).map(([n,o])=>[n,point(o)]));
  const handRest=Object.fromEntries(['left','right'].map(s=>[s,orient(nodes[s+'Hand']).invert()]));
  // Animated transforms of the two models must stay in their own world origins.
  const a=new AnimationMixer(vrm.scene);
  const clip=createVRMAnimationClip(motion.animation,vrm);
  a.clipAction(clip).setLoop(LoopOnce,1).play().clampWhenFinished=true;
  let meshCount=0;vrm.scene.traverse(o=>{if(o.isMesh){meshCount++;o.frustumCulled=false;}});
  function seek(time) {
    const action=a.existingAction(clip);action.paused=false;action.enabled=true;
    a.setTime(Math.max(0,Math.min(time,clip.duration)));
    vrm.update(0);vrm.scene.updateMatrixWorld(true);
  }
  function bones(){return Object.fromEntries(Object.entries(nodes).map(([n,o])=>[n,point(o)]));}
  function palm(s) {return new Vector3(0,-1,0).applyQuaternion(handRest[s]).applyQuaternion(orient(nodes[s+'Hand']));}
  const sourceHips=motion.animation.restHipsPosition.y;
  const scale=sourceHips>1e-6 ? vrm.humanoid.getNormalizedBoneNode('hips').position.y/sourceHips : null;
  return {name,vrm,nodes,rest,seek,bones,palm,meshCount,scale};
}
export function analyze(bound,motion,fps=60,useContact=false) {
  if(!Number.isFinite(fps)||fps<12||fps>120) throw Error('Sampling rate must be 12–120');
  const duration=motion.animation.duration,count=Math.max(2,Math.ceil(duration*fps));
  const sides=['left','right'];
  const footStats=Object.fromEntries(sides.map(s=>[s,{ankleMin:Infinity,ankleMax:-Infinity,kneePeak:-Infinity,palmUpPeak:-1,footSamples:[],spans:[]}]));
  const contact=useContact?motion.contact:null;
  for(let i=0;i<=count;i++){
    const t=i/count*duration;bound.seek(t);const p=bound.bones();
    for(const [k,s] of sides.entries()){
      const f=footStats[s], ankle=p[s+'Foot'], knee=p[s+'LowerLeg'], hip=p[s+'UpperLeg'];
      f.ankleMin=Math.min(f.ankleMin,ankle.y-bound.rest[s+'Foot'].y);
      f.ankleMax=Math.max(f.ankleMax,ankle.y-bound.rest[s+'Foot'].y);
      f.kneePeak=Math.max(f.kneePeak,knee.y-hip.y);
      f.palmUpPeak=Math.max(f.palmUpPeak,bound.palm(s).y);
      if(contact && i<count){
        const cycle=t/contact.period+k*.5, phase=cycle%1;
        if(phase<contact.stanceFraction){
          const j=Math.floor(cycle);
          const pt=ankle.clone();pt.z+=contact.treadmillSpeedMps*(bound.scale??1)*t;
          (f.spans[j]??=[]).push(pt);
        }
      }
    }
  }
  bound.seek(0);
  const values={};
  for(const s of sides){
    const f=footStats[s];
    const spans=f.spans.filter(q=>q?.length>=2);
    let drift=null;
    if(spans.length) {
      drift=0;
      for(const a of spans)for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++)
        drift=Math.max(drift,Math.hypot(a[j].x-a[i].x,a[j].z-a[i].z));
    }
    values[s]={ankleHeightVsRestMeters:[round(f.ankleMin),round(f.ankleMax)],kneePeakRelativeToHipMeters:round(f.kneePeak),
      palmUpProxyPeak:round(f.palmUpPeak),stanceAnkleDriftMeters:drift===null?null:round(drift),stanceRunsMeasured:spans.length};
  }
  return {name:bound.name,clipDurationSeconds:duration,sampledPoses:count+1,renderedMeshes:bound.meshCount,
    hipsRetargetScale:Number.isFinite(bound.scale)?round(bound.scale):null,
    stance:contact && bound.scale!==null?{...contact,appliedTreadmillSpeedMps:round(contact.treadmillSpeedMps*bound.scale)}:null,
    metrics:values};
}

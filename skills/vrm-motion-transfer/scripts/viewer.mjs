import * as T from 'three';
import {loadMotion, bindAvatar, analyze} from './engine.mjs';
const $=s=>document.getElementById(s);
const bones=['hips|spine','spine|chest','chest|upperChest','chest|neck','neck|head',...['left','right'].flatMap(s=>[
 ['upperChest',s+'Shoulder'],['chest',s+'Shoulder'],[s+'Shoulder',s+'UpperArm'],[s+'UpperArm',s+'LowerArm'],[s+'LowerArm',s+'Hand'],['hips',s+'UpperLeg'],[s+'UpperLeg',s+'LowerLeg'],[s+'LowerLeg',s+'Foot'],[s+'Foot',s+'Toes']
].map(x=>x.join('|'))) ].map(x=>x.split('|'));

let views=[],replay=null,report=null,playing=false,origin=0;
const time=$('time'),status=$('status');
function makeView(b,i){
  const canvas=$('panel'+i);
  const renderer=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(480,420,false);
  renderer.setClearColor(0x172334);
  const scene=new T.Scene();
  scene.add(b.vrm.scene,new T.HemisphereLight(0xeaf3ff,0x536376,2.0));
  const lamp=new T.DirectionalLight(0xfff3d6,2.1);lamp.position.set(2,3,4);scene.add(lamp);
  const floor=new T.GridHelper(6,30,0x647e99,0x32475f);scene.add(floor);
  const data=new Float32Array(bones.length*6);
  const geom=new T.BufferGeometry();geom.setAttribute('position',new T.BufferAttribute(data,3));
  const lines=new T.LineSegments(geom,new T.LineBasicMaterial({color:i?0xefa66b:0x95e3ff,depthTest:false}));lines.frustumCulled=false;lines.renderOrder=10;scene.add(lines);
  const camera=new T.OrthographicCamera(-1,1,1,-1,.01,100);
  return {b,renderer,scene,camera,lines,data};
}
function disposeViews(){
  for(const v of views) {
    const seen=new Set();const dispose=x=>{if(x&&!seen.has(x)){seen.add(x);x.dispose?.()}};
    v.scene.traverse(o=>{dispose(o.geometry);for (const m of (Array.isArray(o.material)?o.material:[o.material])) if(m){for(const k in m) if(m[k]?.isTexture) dispose(m[k]);dispose(m)}});
    v.renderer.dispose();
  }
  views=[];
}
function render(t){
  if(!replay)return;
  const angle=+$('angle').value;const h=Math.max(1.25,...views.map(v=>(v.b.rest.head?.y??1.5)+.34)); const a=480/420;
  for(const v of views){
    v.b.seek(t);
    const p=v.b.bones();
    v.lines.visible=$('bones').checked||v.b.meshCount===0;
    for(const [i,[j,k]] of bones.entries()){
      const A=p[j],B=p[k];
      if(A&&B){A.toArray(v.data,i*6);B.toArray(v.data,i*6+3);} else v.data.fill(0,i*6,i*6+6);
    }
    v.lines.geometry.attributes.position.needsUpdate=true;
    const q=v.camera;q.left=-h*a*.60;q.right=h*a*.60;q.top=h*.60;q.bottom=-h*.60;q.updateProjectionMatrix();
    // Keep world origins aligned. For travelling clips, use a common camera center, not per-model tracking.
    q.position.set(Math.sin(angle)*5,h*.66,Math.cos(angle)*5);q.lookAt(0,h*.43,0);
    v.renderer.render(v.scene,q);
  }
  time.value=t;$('stamp').value=t.toFixed(2)+' s';
}
function configure(data,labels,i,useContact){
  return loadMotion(data[0],i).then(async motion=>{
    const models=await Promise.all(data.slice(1).map((v,i)=>bindAvatar(v,labels[i],motion)));
    const results=models.map(b=>analyze(b,motion,60,useContact));
    disposeViews();
    for(const [i,b] of models.entries())views.push(makeView(b,i));
    replay=motion;playing=false;
    report={clipIndex:i,footMeasure:'ankle joint; not mesh sole',palmMeasure:'T-pose down direction transformed by wrist; not mesh normal',modelResults:results};
    for(const [j,r] of results.entries()){
      $('name'+j).textContent=r.name+(r.renderedMeshes?'':'（骨格のみ）');
      $('info'+j).textContent=['足首の接地滑り（左／右）: '+['left','right'].map(s=>r.metrics[s].stanceAnkleDriftMeters===null?'未計測': Math.round(1000*r.metrics[s].stanceAnkleDriftMeters)+' mm').join(' / '),
        '膝の最高点（股関節との差・左／右）: '+['left','right'].map(s=>Math.round(100*r.metrics[s].kneePeakRelativeToHipMeters)+' cm').join(' / '),
        '掌の上向き度（−1～+1・左／右）: '+['left','right'].map(s=>r.metrics[s].palmUpProxyPeak.toFixed(2)).join(' / ')].join('\n');
    }
    time.max=motion.animation.duration;time.disabled=false;$('play').disabled=false;$('play').textContent='再生';$('save').disabled=false;render(0);
    status.textContent=motion.contact&&useContact?'比較準備完了。接地滑りはForgeの接地時間・速度を使って推定。':'比較準備完了。接地区間の指定がないため、接地滑りは未計測。';
    return report;
  });
}
$('load').onclick=async()=>{
  const files=['motion','a','b'].map(s=>$(s).files[0]);
  if(files.some(f=>!f)){status.textContent='3つの入力ファイルを選んでください。';return;}
  if(files.some(f=>f.size>64*1024*1024)){status.textContent='この試作では64 MiB以下のファイルを使用してください。';return;}
  const index=+$('clip').value;
  if(!Number.isSafeInteger(index)||index<0){status.textContent='クリップ番号は0以上の整数です。';return;}
  $('load').disabled=true;status.textContent='読み込み中…';
  try{await configure(await Promise.all(files.map(f=>f.arrayBuffer())),files.slice(1).map(f=>f.name),index,$('stance').checked);}
  catch(e){status.textContent='読み込めませんでした: '+e.message;}finally{$('load').disabled=false;}
};
$('play').onclick=()=>{if(!replay)return;playing=!playing;origin=performance.now()-1000*(+time.value);$('play').textContent=playing?'一時停止':'再生';};
time.oninput=()=>{playing=false;$('play').textContent='再生';render(+time.value);};
$('angle').onchange=$('bones').onchange=()=>render(+time.value);
$('save').onclick=()=>{
 if(!report)return;
 const uri=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=uri;a.download='vrm-motion-comparison.json';a.click();setTimeout(()=>URL.revokeObjectURL(uri),1000);
};
function tick(now){if(playing&&replay)render(((now-origin)/1000)%replay.animation.duration);requestAnimationFrame(tick);}
requestAnimationFrame(tick);

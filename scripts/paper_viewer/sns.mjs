/** Reusable vertical demo camera and normalized VRM humanoid motion. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin } from "@pixiv/three-vrm";

window.paperStatus={ready:false};
try {
  const loader=new GLTFLoader();
  loader.register(parser=>new VRMLoaderPlugin(parser));
  const vrm=(await loader.loadAsync("/stylized-avatar.vrm")).userData.vrm;
  if (!vrm?.humanoid) throw new Error("Expected a rigged VRM");
  const manifest=await fetch("/stylized-export.json").then(r=>r.json());
  const scene=new THREE.Scene(), group=new THREE.Group();
  scene.add(group);
  group.add(vrm.scene);
  const width=432,height=576;
  const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(width,height);
  renderer.setClearColor(0xf2efe7);
  renderer.outputColorSpace=THREE.SRGBColorSpace;
  renderer.toneMapping=THREE.NeutralToneMapping;
  scene.add(new THREE.HemisphereLight(0xfffaf1,0xe6e7ef,2.10));
  const key=new THREE.DirectionalLight(0xfffbf2,1.45);
  key.position.set(-2,3,4);
  scene.add(key);
  const camera=new THREE.OrthographicCamera(-.75,.75,1,-1,.01,20);
  const target=new THREE.Vector3(0,.82,0);
  const controls=["head","hips","chest","spine",...["left","right"].flatMap(side=>
    ["UpperArm","LowerArm","Hand","UpperLeg","LowerLeg","Foot"].map(name=>side+name))];
  const bones=Object.fromEntries(controls.flatMap(name=>{
    const node=vrm.humanoid.getNormalizedBoneNode(name);
    return node ? [[name,node]] : [];
  }));
  const neutral={};
  scene.updateMatrixWorld(true);
  for (const [side,sign] of [["left",1],["right",-1]]) {
    for (const [p,c] of [["UpperArm","LowerArm"],["LowerArm","Hand"],["UpperLeg","LowerLeg"],["LowerLeg","Foot"]]) {
      const name=side+p, child=side+c;
      if (!bones[name] || !bones[child]) continue;
      const current=bones[child].getWorldPosition(new THREE.Vector3())
        .sub(bones[name].getWorldPosition(new THREE.Vector3()));
      const a=manifest.reference_joints?.[name], b=manifest.reference_joints?.[child];
      const desired=a&&b ? Math.atan2(b[1]-a[1],b[0]-a[0])
        : p.includes("Arm") ? Math.atan2(-.66,sign*.75) : Math.atan2(current.y,current.x);
      neutral[name]=desired-Math.atan2(current.y,current.x);
      bones[name].rotation.z=neutral[name];
      scene.updateMatrixWorld(true);
    }
  }
  const expression=vrm.expressionManager;
  const bound=name=>Boolean(expression?.getExpression(name)?.binds.length);
  const vowels=["aa","ih","ou","ee","oh"];
  vrm.update(0);
  scene.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(vrm.scene,true);
  const size=box.getSize(new THREE.Vector3());
  if (size.y <= 0) throw new Error("Empty model");
  const scale=1.6/size.y;
  group.scale.setScalar(scale);
  const center=box.getCenter(new THREE.Vector3());
  group.position.set(-center.x*scale,-box.min.y*scale,-center.z*scale);

  // Soft floor contact shadow on a plain, warm portrait background.
  const canvas=document.createElement("canvas");
  canvas.width=canvas.height=64;
  const ctx=canvas.getContext("2d");
  const gradient=ctx.createRadialGradient(32,32,1,32,32,31);
  gradient.addColorStop(0,"rgba(78,53,60,.27)");
  gradient.addColorStop(1,"rgba(78,53,60,0)");
  ctx.fillStyle=gradient; ctx.fillRect(0,0,64,64);
  const shadow=new THREE.Mesh(new THREE.PlaneGeometry(.85,.52),
    new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(canvas),transparent:true,depthWrite:false}));
  shadow.rotation.x=-Math.PI/2;
  shadow.position.y=-.004;
  scene.add(shadow);

  window.snsFrame=state=>{
    for (const [name,bone] of Object.entries(bones)) {
      const [x,y,z]=state.angles?.[name] ?? [0,0,0];
      bone.rotation.set(x,y,z+(neutral[name] ?? 0),"ZYX");
    }
    for (const [name,value] of Object.entries({blink:state.blink ?? 0,happy:state.happy ?? 0,
      ...Object.fromEntries(vowels.map(v=>[v,state.mouth?.[v] ?? 0]))})) {
      if (bound(name)) expression.setValue(name,value);
    }
    vrm.update(0);
    scene.updateMatrixWorld(true);
    // Correct vertical motion from the actual skinned floor contact.
    box.setFromObject(vrm.scene,true);
    group.position.y-=box.min.y;
    scene.updateMatrixWorld(true);
    const angle=state.azimuth*Math.PI/180;
    camera.position.set(3*Math.sin(angle),1.20,3*Math.cos(angle));
    camera.lookAt(target);
    renderer.render(scene,camera);
    const floor=box.min.y;
    return {jpeg:renderer.domElement.toDataURL("image/jpeg",.91).split(",")[1],floor};
  };
  window.paperStatus={ready:true, name:vrm.meta.name,
    bones:Object.keys(bones), blink:bound("blink"), happy:bound("happy"),
    vowels:vowels.filter(bound), renderer:"three-vrm 3.6.0 / three.js 0.180.0"};
} catch (error) { window.paperStatus={error:String(error.stack ?? error)}; }

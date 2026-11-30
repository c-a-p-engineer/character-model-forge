/** Render and exercise the volumetric VRM with independent three-vrm controls. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";

function relaxedArms(vrm,scene) {
  const neutral = {};
  const armAngle = Math.PI * .35;
  scene.updateMatrixWorld(true);
  for (const side of ["left","right"]) {
    const name=side+"UpperArm";
    const arm=vrm.humanoid.getNormalizedBoneNode(name);
    const elbow=vrm.humanoid.getNormalizedBoneNode(side+"LowerArm");
    const direction=arm.parent.worldToLocal(elbow.getWorldPosition(new THREE.Vector3()))
      .sub(arm.parent.worldToLocal(arm.getWorldPosition(new THREE.Vector3())));
    const desired=Math.atan2(-Math.sin(armAngle),Math.sign(direction.x)*Math.cos(armAngle));
    const delta=desired-Math.atan2(direction.y,direction.x);
    neutral[name]=Math.atan2(Math.sin(delta),Math.cos(delta));
  }
  return neutral;
}

window.paperStatus = { ready: false };
try {
  const loader = new GLTFLoader();
  loader.register(parser => new VRMLoaderPlugin(parser));
  const loaded = await loader.loadAsync("/stylized-avatar.vrm");
  const vrm = loaded.userData.vrm;
  if (!vrm) throw new Error("The independent loader did not recognize the VRM");
  const manifest = await fetch("/stylized-export.json").then(response => response.json());
  const scene = new THREE.Scene();
  scene.add(vrm.scene, new THREE.HemisphereLight(0xfff6ee, 0xf0d9d2, 2.15));
  const light = new THREE.DirectionalLight(0xfff4e1, 1.95);
  light.position.set(-2, 3, 4);
  const rim = new THREE.DirectionalLight(0xffe8cd, 1.25);
  rim.position.set(1, 2, -3);
  scene.add(light, rim);
  const camera = new THREE.OrthographicCamera(-.72, .72, .96, -.96, .01, 10);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setSize(540,720);
  renderer.setClearColor(0,0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = .9;

  if (manifest.npr_review && vrm.meta.metaVersion==="0") VRMUtils.rotateVRM0(vrm);
  if (manifest.reference_only) {
    const box = new THREE.Box3().setFromObject(vrm.scene);
    const extent=box.getSize(new THREE.Vector3());
    if (!(extent.y>0)) throw new Error("Empty reference bounds");
    const center=box.getCenter(new THREE.Vector3());
    const {scale:scaling,origin}=manifest.reference_alignment ?? {
      scale:1.60/extent.y,origin:[center.x,box.min.y,center.z],
    };
    if (!(scaling>0) || !Number.isFinite(scaling) || origin.length!==3 || !origin.every(Number.isFinite)) {
      throw new Error("Invalid reference alignment");
    }
    vrm.scene.scale.multiplyScalar(scaling);
    vrm.scene.position.sub(new THREE.Vector3(...origin).multiplyScalar(scaling));
    if (manifest.npr_review) {
      vrm.update(0);
      scene.updateMatrixWorld(true);
      const head = vrm.humanoid.getNormalizedBoneNode("head").getWorldPosition(new THREE.Vector3());
      const neck = vrm.humanoid.getNormalizedBoneNode("neck")?.getWorldPosition(new THREE.Vector3()) ?? head.clone().add(new THREE.Vector3(0,-.07,0));
      const framing = manifest.art_first_review ? {headHeight:.62,headCenter:1.29} :
        {headHeight:1.60-neck.y, headCenter:(1.6+neck.y)/2};
      let armDrop;
      if (manifest.art_first_review) {
        const neutral = relaxedArms(vrm,scene);
        for (const [name, angle] of Object.entries(neutral))
          vrm.humanoid.getNormalizedBoneNode(name).rotation.z = angle;
        vrm.update(0);
        scene.updateMatrixWorld(true);
        armDrop = ["left","right"].map(side => {
          const shoulder = vrm.humanoid.getNormalizedBoneNode(side+"UpperArm").getWorldPosition(new THREE.Vector3());
          const elbow = vrm.humanoid.getNormalizedBoneNode(side+"LowerArm").getWorldPosition(new THREE.Vector3());
          return shoulder.y - elbow.y;
        });
        if (!armDrop.every(drop => drop > .05)) throw new Error("Arms must point down for art-first comparison");
      }
      const materials=new Map(), unlit=new Map(), clays=new Map();
      vrm.scene.traverse(o=>{ if (o.isMesh) materials.set(o,o.material); });
      const clay = mat=>{
        if (!clays.has(mat)) {
          const neutral=new THREE.MeshStandardMaterial({
            map:mat.map,roughness:.9,side:mat.side,transparent:mat.transparent,
            alphaTest:mat.alphaTest,depthWrite:mat.depthWrite,
          });
          neutral.onBeforeCompile=program=>{
            program.fragmentShader=program.fragmentShader.replace("#include <map_fragment>",
              "#include <map_fragment>\n diffuseColor.rgb = vec3(0.36,0.39,0.46);");
          };
          clays.set(mat,neutral);
        }
        return clays.get(mat);
      };
      const basic = mat=>{
        if (!unlit.has(mat)) unlit.set(mat,new THREE.MeshBasicMaterial({
          map:mat.map, color:mat.color, side:mat.side, transparent:mat.transparent,
          alphaTest:mat.alphaTest, depthWrite:mat.depthWrite,
        }));
        return unlit.get(mat);
      };
      const hemisphere=scene.children.find(o=>o.isHemisphereLight);
      window.stylizedFrame=state=>{
        const angle=(state.azimuth ?? 0)*Math.PI/180;
        const close=state.face;
        const y=close ? framing.headCenter : .81;
        camera.zoom=close ? 1.52/Math.max(.18,framing.headHeight) : 1;
        camera.updateProjectionMatrix();
        camera.position.set(3*Math.sin(angle),y+.035,3*Math.cos(angle));
        camera.lookAt(0,y,0);
        renderer.toneMapping=state.neutral ? THREE.NoToneMapping : THREE.NeutralToneMapping;
        light.color.set(state.neutral ? 0xffffff : 0xfff4e1);
        rim.intensity=state.neutral ? .55 : 1.25;
        hemisphere.color.set(state.neutral ? 0xffffff : 0xfff6ee);
        for (const [obj,original] of materials) {
          const map=m=>state.mode==="unlit" ? basic(m) : state.mode==="clay" ? clay(m) : m;
          obj.material=Array.isArray(original) ? original.map(map) : map(original);
          for (const mat of Array.isArray(obj.material) ? obj.material : [obj.material]) mat.wireframe=state.mode==="wire";
        }
        renderer.render(scene,camera);
        return renderer.domElement.toDataURL("image/png").split(",")[1];
      };
      window.stylizedPoses={
        head:{face:true},quarter:{face:true,azimuth:45},profile:{face:true,azimuth:90},
        full:{},side:{azimuth:90},rear:{azimuth:180},
        clay:{face:true,azimuth:45,mode:"clay"},unlit:{face:true,azimuth:45,mode:"unlit"},
        wire:{face:true,azimuth:45,mode:"wire"},neutral:{face:true,azimuth:45,neutral:true},
      };
      if (manifest.anime_mesh_review) Object.assign(window.stylizedPoses,{
        rearQuarter:{face:true,azimuth:135},rearHead:{face:true,azimuth:180},
        rearClay:{face:true,azimuth:180,mode:"clay"},
        rearWire:{face:true,azimuth:135,mode:"wire"},
      });
      if (manifest.art_first_review) Object.assign(window.stylizedPoses,{
        wideQuarter:{azimuth:45},wideRearQuarter:{azimuth:135},wideClay:{azimuth:45,mode:"clay"},
        wideUnlit:{azimuth:45,mode:"unlit"},wideWire:{azimuth:45,mode:"wire"},
      });
      window.paperStatus={ready:true,referenceOnly:true,title:vrm.meta.name,framing,armDrop,referenceAlignment:{scale:scaling,origin}};
    } else if (manifest.modular_review) {
      const neutral = relaxedArms(vrm,scene);
      const materials=new Set();
      vrm.scene.traverse(obj => { if (obj.isMesh) (Array.isArray(obj.material) ? obj.material : [obj.material]).forEach(mat=>materials.add(mat)); });
      const controls=["leftUpperArm","rightUpperArm","leftLowerArm","rightLowerArm","leftUpperLeg","leftLowerLeg","head"];
      const expressions=["blink","aa","happy"];
      const performance = Boolean(manifest.performance_review);
      if (performance) {
        controls.push("rightHand","leftHand","rightUpperLeg","rightLowerLeg","spine");
        expressions.push("blinkLeft","surprised","angry","sad","ih","ou","ee","oh");
      }
      function pose(state) {
        for (const name of controls) {
          const bone=vrm.humanoid.getNormalizedBoneNode(name);
          if (!bone) throw new Error("Missing modular control "+name);
          const rotation=state.angles?.[name] ?? [0,0,0];
          bone.rotation.set(rotation[0],rotation[1],rotation[2]+(neutral[name] ?? 0),"ZYX");
        }
        for (const name of expressions) vrm.expressionManager.setValue(name,state[name] ?? 0);
        vrm.update(performance ? state.dt ?? 0 : 0);
        scene.updateMatrixWorld(true);
      }
      window.stylizedFrame = (state={}) => {
        pose(state);
        if (performance) {
          const requestedWidth = state.highResolution ? 1080 : 540;
          if (renderer.domElement.width !== requestedWidth)
            renderer.setSize(requestedWidth,requestedWidth*4/3);
        }
        for (const material of materials) material.wireframe=Boolean(state.wire);
        const angle=((state.azimuth ?? 0)%360)*Math.PI/180;
        const y=state.face ? 1.31 : .81;
        camera.zoom=state.face ? 2.3 : 1;
        camera.updateProjectionMatrix();
        camera.position.set(3*Math.sin(angle),y+.035,3*Math.cos(angle));
        camera.lookAt(0,y,0);
        renderer.render(scene,camera);
        return renderer.domElement.toDataURL("image/png").split(",")[1];
      };
      window.stylizedPoses=Object.fromEntries([
        ["front",{}],["quarter",{azimuth:45}],["side",{azimuth:90}],["side-right",{azimuth:270}],["back",{azimuth:180}],
        ["face",{face:true}],["face-quarter",{face:true,azimuth:45}],["wire",{face:true,wire:true}],
        ["blink",{face:true,blink:1}],["mouth",{face:true,aa:1}],
        ["pose",{azimuth:25,angles:{rightUpperArm:[0,0,.72],rightLowerArm:[-.52,0,.5],leftUpperLeg:[.33,0,0],leftLowerLeg:[-.4,0,0]}}],
      ]);
      if (manifest.art_first_poses) Object.assign(window.stylizedPoses,{
        happy:{face:true,happy:1}, blinkTalk:{face:true,azimuth:35,blink:1,aa:1},
        armsUp:{azimuth:34,angles:{leftUpperArm:[0,0,1.3],rightUpperArm:[0,0,-1.3]}},
      });
      const draw=window.stylizedFrame;
      const neutralFace=draw({face:true});
      const probes={blink:neutralFace!==draw({face:true,blink:1}),mouth:neutralFace!==draw({face:true,aa:1}),
        pose:draw({azimuth:25})!==draw(window.stylizedPoses.pose),returned:draw()===draw({azimuth:360})};
      if (Object.values(probes).includes(false)) throw new Error("Modular comparison probe failed: "+JSON.stringify(probes));
      const performanceProbes = {};
      if (performance) {
        const springs = vrm.springBoneManager;
        if (!springs || !springs.joints.size) throw new Error("No spring joints loaded");
        const joints = [...springs.joints];
        pose({});
        springs.reset();
        const start = joints.map(joint => joint.bone.quaternion.clone());
        let maxRadians = 0;
        for (let frame=0; frame<45; frame++) {
          pose({angles:{head:[0,.26*Math.sin(frame*2*Math.PI/45),0]},dt:1/60});
          joints.forEach((joint,i) => {
            maxRadians = Math.max(maxRadians,start[i].angleTo(joint.bone.quaternion));
          });
        }
        if (!(maxRadians>.001)) throw new Error("Spring joints stayed at rest");
        pose({});
        springs.reset();
        Object.assign(performanceProbes,{springJoints:joints.length,maxLocalRadians:maxRadians});
        const neutral = draw({face:true});
        const visemes = new Set();
        for (const expression of ["aa","ih","ou","ee","oh","surprised","blinkLeft","angry","sad"]) {
          const result = draw({face:true,[expression]:1});
          if (neutral===result) throw new Error("Inactive expression "+expression);
          if (["aa","ih","ou","ee","oh"].includes(expression)) visemes.add(result);
          window.stylizedPoses[expression]={face:true,[expression]:1};
        }
        if (visemes.size !== 5) throw new Error("Visemes must render distinctly");
        performanceProbes.uniqueVisemes = visemes.size;
        window.stylizedPoses.portrait = {highResolution:true,face:true,azimuth:9,happy:.16,aa:.015,angles:{head:[.045,-.095,.10]}};
        window.stylizedPoses.greeting = {highResolution:true,happy:.56,aa:.18,angles:{head:[0,.07,-.12],rightUpperArm:[-.25,0,-1.05],
          rightLowerArm:[-.45,0,-.95],rightHand:[0,0,-.15],leftUpperLeg:[.18,0,0],leftLowerLeg:[-.26,0,0]}};
      }
      window.paperStatus={ready:true,referenceOnly:true,title:vrm.meta.name,probes,
        ...(performance ? {performanceProbes} : {})};
    } else {
    window.stylizedFrame = state => {
      const angle=(state.azimuth ?? 0)*Math.PI/180;
      camera.zoom=state.face ? 2.55 : 1;
      camera.updateProjectionMatrix();
      const y=state.face ? 1.34 : .81;
      camera.position.set(3*Math.sin(angle),y+.04,3*Math.cos(angle));
      camera.lookAt(0,y,0);
      renderer.render(scene,camera);
      return renderer.domElement.toDataURL("image/png").split(",")[1];
    };
    window.stylizedPoses=Object.fromEntries([["front",{}],["three-quarter",{azimuth:45}],
      ["side",{azimuth:90}],["rear-quarter",{azimuth:135}],["back",{azimuth:180}],
      ["face-open",{face:true}],["face-quarter",{face:true,azimuth:45}]]);
    window.paperStatus={ready:true,referenceOnly:true,title:vrm.meta.name};
    }
  } else {
  const meshes = new Map();
  vrm.scene.traverse(mesh => {
    const association=loaded.parser.associations.get(mesh)?.meshes;
    if (mesh.isSkinnedMesh && association!==undefined) {
      mesh.frustumCulled = false;
      meshes.set(association, mesh);
    }
  });
  const controls = ["head", ...["left","right"].flatMap(side =>
    ["UpperArm","LowerArm","UpperLeg","LowerLeg","Hand","Foot"].map(suffix => side+suffix))];
  controls.push(...(manifest.finger_bones ?? []));
  const bones = Object.fromEntries(controls.map(name => [name,vrm.humanoid.getNormalizedBoneNode(name)]));
  if (controls.some(name => !bones[name])) throw new Error("Missing humanoid control");
  const neutral = {};
  scene.updateMatrixWorld(true);
  for (const side of ["left","right"]) {
    for (const [parent,child] of [["UpperArm","LowerArm"],["LowerArm","Hand"],["UpperLeg","LowerLeg"],["LowerLeg","Foot"]]) {
      const a = side+parent;
      const b = side+child;
      const desired = new THREE.Vector3().fromArray(manifest.reference_joints[b]).sub(
        new THREE.Vector3().fromArray(manifest.reference_joints[a]));
      const current = bones[b].getWorldPosition(new THREE.Vector3()).sub(bones[a].getWorldPosition(new THREE.Vector3()));
      const delta = Math.atan2(desired.y,desired.x)-Math.atan2(current.y,current.x);
      neutral[a] = Math.atan2(Math.sin(delta),Math.cos(delta));
      bones[a].rotation.z = neutral[a];
      scene.updateMatrixWorld(true);
    }
  }
  const tuft = Object.fromEntries(["hair_tuft","hair_tuft_mid","hair_tuft_tip"].map(name =>
    [name,vrm.scene.getObjectByName(name)]));
  const restHair = Object.fromEntries(Object.entries(tuft).filter(([,node]) => node)
    .map(([name,node]) => [name,node.quaternion.clone()]));
  const hairAxis = new THREE.Vector3(1,0,0);
  const rotation = new THREE.Quaternion();
  const grip = Object.fromEntries((manifest.finger_bones ?? []).filter(name=>name.startsWith("right"))
    .map(name=>[name,name.endsWith("Distal") ? [-.57,-.24,0] : [-.91,-.38,0]]));
  const visemes = ["aa","ih","ou","ee","oh"];
  function update(state = {}) {
    for (const name of controls) {
      const [x,y,z] = state.angles?.[name] ?? [0,0,0];
      bones[name].rotation.set(x,y,(neutral[name] ?? 0)+z,"ZYX");
    }
    for (const [name,rest] of Object.entries(restHair)) {
      rotation.setFromAxisAngle(hairAxis,state.hair?.[name] ?? 0);
      tuft[name].quaternion.copy(rest).multiply(rotation);
    }
    vrm.expressionManager.setValue("blink",state.blink ?? 0);
    for (const name of visemes) vrm.expressionManager.setValue(name,Number(name === state.viseme));
    vrm.update(0);
    scene.updateMatrixWorld(true);
  }

  const studyHair = [...meshes.values()].filter(mesh => /hair|bang|cowlick|flyaway|lock|strand/i.test(mesh.name));
  const studyMaterials = new Map();
  function studyMaterial(material, mode) {
    if (!studyMaterials.has(material)) studyMaterials.set(material, {});
    const variants = studyMaterials.get(material);
    if (!variants[mode]) {
      variants[mode] = mode === "clay"
        ? new THREE.MeshStandardMaterial({color:0x959cad,roughness:.85})
        : new THREE.MeshBasicMaterial({color:material.color, map:material.map, side:material.side});
    }
    return variants[mode];
  }

  function draw(state = {}) {
    update(state);
    const azimuth = (state.azimuth ?? 0)%360 * Math.PI/180;
    const center = new THREE.Vector3(0,state.face ? 1.28 : .81,0);
    if (state.focus) {
      bones[state.focus].getWorldPosition(center);
      center.y -= .024;
    }
    camera.zoom = state.focus ? 6.6 : state.face ? 2.55 : 1;
    camera.updateProjectionMatrix();
    const pitch = state.pitch ?? 0;
    camera.position.copy(center).add(new THREE.Vector3(
      3*Math.cos(pitch)*Math.sin(azimuth),.04+3*Math.sin(pitch),3*Math.cos(pitch)*Math.cos(azimuth)));
    if (state.closeup) {
      camera.zoom = 3.0;
      camera.updateProjectionMatrix();
    }
    camera.lookAt(center);
    const materials = new Set([...meshes.values()].flatMap(mesh => mesh.material));
    for (const mat of materials) mat.wireframe=Boolean(state.wire);
    const swapped = (state.material ? studyHair : []).map(mesh => {
      const original = mesh.material;
      mesh.material = Array.isArray(original)
        ? original.map(m => studyMaterial(m,state.material)) : studyMaterial(original,state.material);
      return [mesh,original];
    });
    try {
      renderer.render(scene,camera);
      return renderer.domElement.toDataURL("image/png").split(",")[1];
    } finally {
      for (const [mesh,original] of swapped) mesh.material = original;
    }
  }

  const probes = [
    ["shoulder","Sleeve left",{azimuth:25,angles:{leftUpperArm:[0,0,1.16]}}],
    ["elbow","Arm right",{azimuth:-28,angles:{rightUpperArm:[0,0,-.64],rightLowerArm:[-.83,0,-.86]}},
      {rightUpperArm:[0,0,-.64]}],
    ["knee","Leg left",{azimuth:65,angles:{leftLowerLeg:[1.24,0,0]}}],
    ["head-turn","Head",{angles:{head:[0,.52,0]}}],
  ];
  if (manifest.finger_bones?.length) {
    if (Object.keys(restHair).length !== 3) throw new Error("Missing one of the three tuft bones");
    probes.push(
      ["grip","Finger rightIndex",{azimuth:-56,focus:"rightHand",angles:grip}],
      ["wrist","Arm right",{azimuth:-30,focus:"rightHand",angles:{rightHand:[-.60,0,.25]}}],
      ["cowlick","Cowlick",{face:true,hair:{hair_tuft_mid:.26,hair_tuft_tip:.35}}],
    );
  }
  const sample = mesh => {
    const positions = mesh.geometry.attributes.position;
    return Array.from({length:positions.count},(_,i) => {
      const vertex = new THREE.Vector3().fromBufferAttribute(positions,i);
      return mesh.localToWorld(mesh.applyBoneTransform(i,vertex));
    });
  };
  const maxMovement = (a,b) => Math.max(...a.map((point,i) => point.distanceTo(b[i])));
  const measurements = {};
  for (const [id,name,pose,baselineAngles] of probes) {
    const mesh = meshes.get(manifest.mesh_indices[name]);
    if (!mesh) throw new Error(`Could not locate skinned probe ${name}`);
    const baseline = {azimuth:pose.azimuth, face:pose.face, focus:pose.focus, angles:baselineAngles};
    const before = draw(baseline);
    const rest = sample(mesh);
    const after = draw(pose);
    const movement = maxMovement(rest,sample(mesh));
    update(baseline);
    const reset = maxMovement(rest,sample(mesh));
    const minimum = ["grip","cowlick","wrist"].includes(id) ? .003 : .025;
    if (movement < minimum || reset > .00001 || before === after) {
      throw new Error(`Skin probe ${id} failed: movement=${movement}, reset=${reset}`);
    }
    measurements[id] = { maxSkinnedVertexMovementM:movement, resetErrorM:reset };
  }
  if (manifest.finger_bones?.length) {
    const hand = bones.rightHand.getWorldPosition(new THREE.Vector3());
    update({angles:grip});
    if (hand.distanceTo(bones.rightHand.getWorldPosition(new THREE.Vector3())) > 1e-6)
      throw new Error("Finger motion moved the wrist anchor");
    update();
  }
  const open = draw({face:true});
  const blink = draw({face:true,blink:1});
  const activeBinds = () => [...meshes.values()].reduce((sum,mesh) =>
    sum+(mesh.morphTargetInfluences ?? []).filter(influence => influence>.99).length,0);
  const blinkBinds = activeBinds();
  if (blinkBinds !== manifest.blink_bind_count || open === blink || open !== draw({face:true})) {
    throw new Error(`Blink failed: ${blinkBinds} active binds`);
  }
  const seen = new Set([open,blink]);
  const visemeBinds = {};
  for (const viseme of visemes) {
    const posed = draw({face:true,viseme});
    const binds = activeBinds();
    if (seen.has(posed) || binds !== manifest.expression_bind_counts[viseme] || open !== draw({face:true})) {
      throw new Error(`Independent expression check failed for ${viseme}: ${binds} binds`);
    }
    seen.add(posed);
    visemeBinds[viseme] = binds;
  }
  if (draw() !== draw({azimuth:360})) throw new Error("Turn does not return to the front");
  window.stylizedFrame = draw;
  window.stylizedPoses = Object.fromEntries([
    ["front",{}],["three-quarter",{azimuth:45}],["side",{azimuth:90}],["side-right",{azimuth:270}],["rear-quarter",{azimuth:135}],["back",{azimuth:180}],
    ["face-open",{face:true}],["face-quarter",{face:true,azimuth:45}],
    ["face-profile",{face:true,azimuth:80}],["blink-quarter",{face:true,azimuth:45,blink:1}],
    ["blink-talk",{face:true,azimuth:45,blink:1,viseme:"aa"}],
    ["hair-rear",{face:true,azimuth:180}],["hair-rear-quarter",{face:true,azimuth:135}],["wire",{face:true,azimuth:35,wire:true}],["blink",{face:true,blink:1}],
    ...(manifest.finger_bones?.length ? [["open-hand",{azimuth:-56,focus:"rightHand"}]] : []),
    ...visemes.map(viseme => [`viseme-${viseme}`,{face:true,viseme}]), ...probes.map(([id,,pose]) => [id,pose]),
  ]);
  window.paperStatus = {
    ready:true, measurements, fingerBones:manifest.finger_bones?.length ?? 0, blinkBinds, visemeBinds, skinnedMeshes:meshes.size,
    renderer:renderer.getContext().getParameter(
      renderer.getContext().getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
    independentViewer:"three-vrm 3.6.0 / three.js 0.180.0",
  };
  }
} catch (error) {
  window.paperStatus = { error:String(error.stack ?? error) };
}

import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin } from "@pixiv/three-vrm";
import { fullBody } from "./motion.mjs";
import { geometryMetrics, prepareGeometry } from "./joint_metrics.mjs";

const loader = new GLTFLoader();
loader.register(parser => new VRMLoaderPlugin(parser));

window.paperStatus = { ready: false };
try {
  const loaded = await loader.loadAsync("/paper-avatar.vrm");
  const vrm = loaded.userData.vrm;
  if (!vrm) throw new Error("three-vrm did not detect a VRM");
  const scene = new THREE.Scene();
  scene.add(vrm.scene);
  const manifest = await fetch("/export.json").then(response => response.json());
  if (manifest.backing_shading === "mtoon") {
    const lamp = new THREE.DirectionalLight(0xffffff,2.3);
    lamp.position.set(-1,2,3);
    scene.add(lamp,new THREE.AmbientLight(0xffffff,1.1));
  }

  const [artWidth, artHeight] = manifest.source_canvas_px ?? [1024,1536];
  const halfWidth = .8 * artWidth / artHeight;
  const camera = new THREE.OrthographicCamera(-halfWidth, halfWidth, .8, -.8, .01, 10);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setSize(2*Math.round(360*artWidth/artHeight), 720);
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.body.append(renderer.domElement);

  const reference = manifest.reference_joints;
  const names = ["hips", "spine", "head", ...["left", "right"].flatMap(side =>
    ["UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot"].map(name => side + name))];
  const bones = Object.fromEntries(names.map(name => [name, vrm.humanoid.getNormalizedBoneNode(name)]));
  if (names.some(name => !bones[name])) throw new Error("Required controls missing");
  const meshes = [];
  vrm.scene.traverse(object => {
    if (object.isSkinnedMesh) {
      object.frustumCulled = false;
      meshes.push(object);
    }
  });
  if (!meshes.length) throw new Error("No skinned objects were loaded");
  const part = name => {
    const mesh = meshes.find(object => object.material.name === (manifest.merged_surfaces?.[name] ?? name));
    if (!mesh) throw new Error(`Missing skinned part: ${name}`);
    return mesh;
  };
  const head = part("head");
  const hand = part("hand_l");

  function draw(angle, margin = 1) {
    camera.zoom = 1 / margin;
    camera.updateProjectionMatrix();
    const azimuth = angle * Math.PI / 180;
    camera.position.set(3 * Math.sin(azimuth), .8, 3 * Math.cos(azimuth));
    camera.lookAt(0, .8, 0);
    renderer.render(scene, camera);
    return renderer.domElement.toDataURL("image/png").split(",")[1];
  }

  scene.updateMatrixWorld(true);
  const bindFrame = draw(0);
  window.paperBindFrame = () => bindFrame;
  const neutral = {};
  for (const side of ["left", "right"]) {
    for (const [from, to] of [["UpperArm", "LowerArm"], ["LowerArm", "Hand"],
      ["UpperLeg", "LowerLeg"], ["LowerLeg", "Foot"]]) {
      const start = side + from;
      const end = side + to;
      const source = new THREE.Vector3().fromArray(reference[end]).sub(
        new THREE.Vector3().fromArray(reference[start]));
      const actual = bones[end].getWorldPosition(new THREE.Vector3()).sub(
        bones[start].getWorldPosition(new THREE.Vector3()));
      const difference = Math.atan2(source.y, source.x) - Math.atan2(actual.y, actual.x);
      neutral[start] = Math.atan2(Math.sin(difference), Math.cos(difference));
      bones[start].rotation.z = neutral[start];
      scene.updateMatrixWorld(true);
    }
  }

  scene.updateMatrixWorld(true);
  const tuft = part("hair_tuft");
  const hair = manifest.hair_bones.map(name => {
    const joint = tuft.skeleton.bones.find(bone => bone.name === name);
    if (!joint) throw new Error(`Missing hair bone: ${name}`);
    return {
      name, joint, rest: joint.quaternion.clone(),
      axis: new THREE.Vector3(0, 0, 1).applyQuaternion(
        joint.getWorldQuaternion(new THREE.Quaternion()).invert()),
    };
  });
  const bend = new THREE.Quaternion();
  const manager = vrm.expressionManager;
  const presets = manifest.expression_presets;
  const hipPosition = bones.hips.position.clone();
  function update(state = {}) {
    for (const name of names) bones[name].rotation.z = (neutral[name] ?? 0) + (state.angles?.[name] ?? 0);
    const [x, y] = state.shift ?? [0, 0];
    bones.hips.position.copy(hipPosition);
    bones.hips.position.x += x;
    bones.hips.position.y += y;
    vrm.scene.rotation.y = state.turn ?? 0;
    for (const { name, joint, rest, axis } of hair) {
      bend.setFromAxisAngle(axis, state.hair?.[name] ?? 0);
      joint.quaternion.copy(rest).multiply(bend);
    }
    for (const preset of presets) manager.setValue(preset, Number(state.expressions?.includes(preset) ?? false));
    vrm.update(0);
    scene.updateMatrixWorld(true);
  }

  function pose(tilt, wave, wrist) {
    update({ angles: { head: tilt, rightUpperArm: -.53 * wave,
      rightLowerArm: -.40 * wave, rightHand: wrist } });
  }

  function vertex(mesh, i = 0) {
    const point = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, i);
    mesh.applyBoneTransform(i, point);
    return mesh.localToWorld(point);
  }

  function sampleIndex(mesh, coordinate) {
    if (!coordinate) return 0;
    const target = new THREE.Vector3().fromArray(coordinate);
    let closest = 0;
    let distance = Infinity;
    for (let i=0; i<mesh.geometry.attributes.position.count; i++) {
      const candidate = vertex(mesh,i).distanceToSquared(target);
      if (candidate < distance) { distance = candidate; closest = i; }
    }
    return closest;
  }

  pose(0, 0, 0);
  const headIndex = sampleIndex(head, manifest.sample_sites?.head ?? [0, 1.38, 0]);
  const handIndex = sampleIndex(hand, manifest.sample_sites?.hand_l);
  const restHead = vertex(head, headIndex);
  const restHand = vertex(hand, handIndex);
  pose(.16, 1, .16);
  const headChange = restHead.distanceTo(vertex(head, headIndex));
  const handChange = restHand.distanceTo(vertex(hand, handIndex));
  if (headChange < .015 || handChange < .08) throw new Error(`The exported mesh did not follow humanoid posing: head ${headChange}, hand ${handChange}`);
  pose(0, 0, 0);
  const resetError = Math.max(restHead.distanceTo(vertex(head, headIndex)), restHand.distanceTo(vertex(hand, handIndex)));
  if (resetError > 1e-5) throw new Error("The model did not return to neutral");

  window.paperFrame = (angle, tilt, wave, wrist) => {
    pose(tilt, wave, wrist);
    return draw(angle);
  };
  const neutralFrame = draw(0);
  const expressionChecks = {};
  for (const preset of presets) {
    update({ expressions: [preset] });
    const influence = part("face-" + preset).morphTargetInfluences[0];
    const changedRender = draw(0) !== neutralFrame;
    if (influence < .99 || !changedRender) throw new Error(`Expression failed: ${preset}`);
    expressionChecks[preset] = { influence, changedRender };
  }
  update();
  const movingParts = ["head", "torso", "hand_l", "hand_r", "foot_l", "foot_r"];
  const movingIndices = movingParts.map(name => name === "head" ? headIndex :
    sampleIndex(part(name), manifest.sample_sites?.[name]));
  const stations = movingParts.map((name, i) => vertex(part(name), movingIndices[i]));
  update(fullBody(.39));
  const simultaneousMovementM = Object.fromEntries(movingParts.map((name, i) =>
    [name, stations[i].distanceTo(vertex(part(name), movingIndices[i]))]));
  if (Object.values(simultaneousMovementM).some(distance => distance < .008)) {
    throw new Error(`Whole-body pose did not move every sampled part: ${JSON.stringify(simultaneousMovementM)}`);
  }
  update();
  const count = tuft.geometry.attributes.position.count;
  const tuftVertices = () => Array.from({ length: count }, (_, i) => vertex(tuft, i));
  const still = tuftVertices();
  const stillImage = draw(0);
  const weights = tuft.geometry.attributes.skinWeight;
  const indices = tuft.geometry.attributes.skinIndex;
  const rootIndex = tuft.skeleton.bones.indexOf(hair[0].joint);
  const rootAnchors = still.map((_, i) => [0, 1, 2, 3].some(
    c => indices.getComponent(i, c) === rootIndex && weights.getComponent(i, c) > .999)).map(
      (root, i) => root ? i : -1).filter(i => i >= 0);
  const blendedVertices = still.filter((_, i) =>
    [0, 1, 2, 3].filter(c => weights.getComponent(i, c) > .01).length > 1).length;
  if (!rootAnchors.length || !blendedVertices) throw new Error("Hair weighting lacks anchored or blended vertices");
  const hairChecks = {};
  for (const { name } of hair) {
    update({ hair: { [name]: .26 } });
    const changes = tuftVertices().map((point, i) => still[i].distanceTo(point));
    const maxVertexDisplacementM = Math.max(...changes);
    const maxRootDisplacementM = Math.max(...rootAnchors.map(i => changes[i]));
    const changedRender = draw(0) !== stillImage;
    if (maxVertexDisplacementM < .005 || !changedRender ||
        (name === hair.at(-1).name && maxRootDisplacementM > 1e-5)) {
      throw new Error(`Hair articulation failed for ${name}: ${maxVertexDisplacementM}, root ${maxRootDisplacementM}`);
    }
    hairChecks[name] = { maxVertexDisplacementM, maxRootDisplacementM, changedRender };
  }
  update();
  const shirt = part("torso");
  const shirtVertices = Array.from({ length: shirt.geometry.attributes.position.count },
    (_, i) => vertex(shirt, i));
  const nearestShirtVertex = coordinates => {
    const point = new THREE.Vector3().fromArray(coordinates);
    let closest = 0;
    for (let i = 1; i < shirtVertices.length; i++) {
      if (shirtVertices[i].distanceToSquared(point) < shirtVertices[closest].distanceToSquared(point)) closest = i;
    }
    return closest;
  };
  const chestIndex = nearestShirtVertex(manifest.shirt_probes.chest);
  const sleeveChecks = {};
  for (const side of ["left", "right"]) {
    const cuffIndex = nearestShirtVertex(manifest.shirt_probes[side]);
    update({ angles: { [side + "UpperArm"]: side === "left" ? .45 : -.45 } });
    const cuffDisplacementM = shirtVertices[cuffIndex].distanceTo(vertex(shirt, cuffIndex));
    const chestDisplacementM = shirtVertices[chestIndex].distanceTo(vertex(shirt, chestIndex));
    if (cuffDisplacementM < .012 || chestDisplacementM > 1e-5) {
      throw new Error(`Sleeve failed for ${side}: cuff ${cuffDisplacementM}, chest ${chestDisplacementM}`);
    }
    sleeveChecks[side] = { cuffDisplacementM, chestDisplacementM };
  }
  update();
  const startTurn = draw(0, 1.075);
  update({ turn: 2 * Math.PI });
  const endsAtStart = draw(0, 1.075) === startTurn;
  if (!endsAtStart) throw new Error("The full turn did not return to the initial render");
  update();
  const armReach = side => {
    const [shoulder,elbow,wrist] = ["UpperArm","LowerArm","Hand"].map(part =>
      new THREE.Vector3().fromArray(reference[side+part]));
    return Math.abs(shoulder.x)+shoulder.distanceTo(elbow)+elbow.distanceTo(wrist)+.11;
  };
  const jointMargin = manifest.profile === "hybrid"
    ? Math.max(1.24, Math.max(armReach("left"),armReach("right"))/(halfWidth*.94)) : 1.24;
  window.paperSequenceFrame = (state, margin = 1.075) => {
    update(state);
    return draw(0, margin);
  };
  let geometry;
  const localVertex = (mesh,i) => vrm.scene.worldToLocal(vertex(mesh,i));
  window.paperJointMetrics = state => {
    if (!geometry) { update(); geometry=prepareGeometry(meshes.filter(mesh => typeof mesh.material?.name === "string" &&
      !mesh.material.isMToonMaterial && !mesh.material.name.startsWith("relief-")),localVertex); }
    update(state);
    const names = ["neck","leftUpperArm","rightUpperArm","leftLowerArm","rightLowerArm","leftHand","rightHand",
      "leftUpperLeg","rightUpperLeg","leftLowerLeg","rightLowerLeg","leftFoot","rightFoot"];
    const probes = Object.fromEntries(names.map(name=>{
      const bone=vrm.humanoid.getNormalizedBoneNode(name);
      if (!bone) return [name,null];
      const position=bone.getWorldPosition(new THREE.Vector3()).project(camera);
      return [name,[(position.x/2+.5)*renderer.domElement.width,(.5-position.y/2)*renderer.domElement.height]];
    }));
    return {...geometryMetrics(geometry,localVertex),probes};
  };
  if (manifest.profile === "hybrid") {
    const rear = draw(180);
    if (rear === neutralFrame || draw(90) === draw(0))
      throw new Error("Hybrid angle renders did not change");
    window.hybridView = angle => { update(); return draw(angle,1.18); };
  }
  window.paperStatus = {
    ready: true, jointMargin,
    title: vrm.meta.name,
    renderer: renderer.getContext().getParameter(
      renderer.getContext().getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL
    ),
    skinnedMeshes: meshes.length,
    headVertexDisplacementM: headChange,
    handVertexDisplacementM: handChange,
    resetErrorM: resetError,
    expressionChecks, simultaneousMovementM, endsAtStart, hairChecks,
    hairMeshVertices: count, blendedHairVertices: blendedVertices, sleeveChecks,
    referenceJointAnglesRad: neutral,
  };
} catch (error) {
  window.paperStatus = { ready: false, error: String(error.stack ?? error) };
}

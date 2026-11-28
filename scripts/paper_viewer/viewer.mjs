import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin } from "@pixiv/three-vrm";

const loader = new GLTFLoader();
loader.register(parser => new VRMLoaderPlugin(parser));

window.paperStatus = { ready: false };
try {
  const loaded = await loader.loadAsync("/paper-avatar.vrm");
  const vrm = loaded.userData.vrm;
  if (!vrm) throw new Error("three-vrm did not detect a VRM");
  const scene = new THREE.Scene();
  scene.add(vrm.scene);
  const camera = new THREE.OrthographicCamera(-1.6 / 3, 1.6 / 3, .8, -.8, .01, 10);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setSize(480, 720);
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.body.append(renderer.domElement);

  const manifest = await fetch("/export.json").then(response => response.json());
  const reference = manifest.reference_joints;
  const names = ["head", ...["left", "right"].flatMap(side =>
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
    const mesh = meshes.find(object => object.material.name === name);
    if (!mesh) throw new Error(`Missing skinned part: ${name}`);
    return mesh;
  };
  const head = part("head");
  const hand = part("hand_l");

  function draw(angle) {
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

  function pose(tilt, wave, wrist) {
    bones.head.rotation.z = tilt;
    bones.rightUpperArm.rotation.z = neutral.rightUpperArm - .53 * wave;
    bones.rightLowerArm.rotation.z = neutral.rightLowerArm - .40 * wave;
    bones.rightHand.rotation.z = wrist;
    vrm.update(0);
    scene.updateMatrixWorld(true);
  }

  function vertex(mesh) {
    const point = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, 0);
    mesh.applyBoneTransform(0, point);
    return mesh.localToWorld(point);
  }

  pose(0, 0, 0);
  const restHead = vertex(head);
  const restHand = vertex(hand);
  pose(.16, 1, .16);
  const headChange = restHead.distanceTo(vertex(head));
  const handChange = restHand.distanceTo(vertex(hand));
  if (headChange < .015 || handChange < .08) throw new Error("The exported mesh did not follow humanoid posing");
  pose(0, 0, 0);
  const resetError = Math.max(restHead.distanceTo(vertex(head)), restHand.distanceTo(vertex(hand)));
  if (resetError > 1e-5) throw new Error("The model did not return to neutral");

  window.paperFrame = (angle, tilt, wave, wrist) => {
    pose(tilt, wave, wrist);
    return draw(angle);
  };
  window.paperStatus = {
    ready: true,
    title: vrm.meta.name,
    renderer: renderer.getContext().getParameter(
      renderer.getContext().getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL
    ),
    skinnedMeshes: meshes.length,
    headVertexDisplacementM: headChange,
    handVertexDisplacementM: handChange,
    resetErrorM: resetError,
    referenceJointAnglesRad: neutral,
  };
} catch (error) {
  window.paperStatus = { ready: false, error: String(error.stack ?? error) };
}

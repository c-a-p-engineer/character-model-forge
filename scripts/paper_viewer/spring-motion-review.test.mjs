import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Bone, BufferAttribute, BufferGeometry, Matrix4, MeshBasicMaterial, Skeleton, SkinnedMesh, Vector3 } from 'three';
import { measureMotionDelta, sampleRelativeVertices } from './spring-motion-review.mjs';

test('head-space samples discard shared transforms and retain local spring bending', () => {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array([0,0,0, 0,-1,0]), 3));
  g.setAttribute('skinIndex', new BufferAttribute(new Uint16Array([0,0,0,0,1,0,0,0]), 4));
  g.setAttribute('skinWeight', new BufferAttribute(new Float32Array([1,0,0,0,1,0,0,0]), 4));
  const m = new SkinnedMesh(g, new MeshBasicMaterial());
  const head = new Bone();
  const hair = new Bone();
  head.add(hair); m.add(head);
  const skeleton = new Skeleton([head,hair],[new Matrix4(),new Matrix4()]);
  m.bind(skeleton,new Matrix4());
  const sample = () => {m.updateMatrixWorld(true);skeleton.update();return sampleRelativeVertices(m,head,[0,1]);};
  const rest = sample();
  head.rotateY(.9);head.position.add(new Vector3(2,1,-2));
  const moved = sample();
  hair.rotateZ(.2);
  const bent = sample();
  const rigidOnly = measureMotionDelta([rest],[moved],[0],[1]);
  assert.ok(rigidOnly.movingMax < 1e-6);
  const result = measureMotionDelta([rest,moved],[rest,bent],[0],[1]);
  assert.ok(result.fixedMax < 1e-6);
  assert.ok(Math.abs(result.movingMax - 2*Math.sin(.1)) < 1e-6);
  assert.equal(result.peakFrame,1);
  assert.throws(()=>sampleRelativeVertices(m,head,[-1]),RangeError);
});

test('invalid and empty measurements cannot be mistaken for a static pass', () => {
  assert.throws(()=>measureMotionDelta([],[],[0],[1]),RangeError);
  assert.throws(()=>measureMotionDelta([[[0,0,0]]],[[[0,0,0]]],[0],[1]),RangeError);
  assert.throws(()=>measureMotionDelta([[[0,0,0]]],[[[0,0,Infinity]]],[0],[0]),RangeError);
});

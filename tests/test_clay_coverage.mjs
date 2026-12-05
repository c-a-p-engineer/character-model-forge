import test from 'node:test';
import assert from 'node:assert/strict';
import { alphaOnlyBaseMap, makeClayCoverageMaterial } from '../scripts/paper_viewer/clay_coverage.mjs';

test('removes base-map RGB sampling, retaining alpha and the standard alphaMap chunk', () => {
  const shader = alphaOnlyBaseMap('#include <map_fragment>\n#include <alphamap_fragment>');
  assert.match(shader, /diffuseColor\.a \*= texture2D\(map, vMapUv\)\.a/);
  assert.doesNotMatch(shader, /diffuseColor\.rgb/);
  assert.match(shader, /#include <alphamap_fragment>/);
  assert.throws(() => alphaOnlyBaseMap('unknown shader layout'), /chunk not found/);
});

test('preserves map identity and cutout state; does not replace original material', () => {
  const THREE = {MeshStandardMaterial: class { constructor(opts) { Object.assign(this, opts); } }};
  const source = {isMaterial:true, map:{id:1}, alphaMap:{id:2}, alphaTest:0.43,
    alphaHash:false, alphaToCoverage:true, transparent:true, opacity:0.7, depthWrite:false,
    depthTest:true, side:2, polygonOffset:false, polygonOffsetFactor:0, polygonOffsetUnits:0};
  const clay = makeClayCoverageMaterial(THREE, source);
  assert.notEqual(clay, source);
  for (const key of ['map','alphaMap','alphaTest','alphaHash','alphaToCoverage','opacity','depthWrite','depthTest','transparent','side'])
    assert.equal(clay[key], source[key]);
  assert.equal(clay.metalness,0);
  assert.throws(() => makeClayCoverageMaterial(THREE, {}), TypeError);
});

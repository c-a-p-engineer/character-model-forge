/** Make a lit neutral diagnostic material without removing standard texture cutouts. */
export function alphaOnlyBaseMap(fragmentShader) {
  const anchor = '#include <map_fragment>';
  if (!fragmentShader.includes(anchor)) throw new Error('Three.js base-map chunk not found');
  return fragmentShader.replace(anchor, `
    #ifdef USE_MAP
      diffuseColor.a *= texture2D(map, vMapUv).a;
    #endif
  `);
}

export function makeClayCoverageMaterial(THREE, source, color = 0xc6b8ac) {
  if (!source?.isMaterial) throw new TypeError('Expected one Three.js material');
  // Reuse the maps, their UV transforms, and alpha settings, but not vertex
  // colors, RGB texture/normal detail, or custom source shader logic.
  const clay = new THREE.MeshStandardMaterial({
    color, roughness: 0.9, metalness: 0,
    map: source.map ?? null, alphaMap: source.alphaMap ?? null,
    opacity: source.opacity, alphaTest: source.alphaTest,
    alphaHash: source.alphaHash, alphaToCoverage: source.alphaToCoverage,
    transparent: source.transparent, depthWrite: source.depthWrite,
    depthTest: source.depthTest, side: source.side,
    polygonOffset: source.polygonOffset, polygonOffsetFactor: source.polygonOffsetFactor,
    polygonOffsetUnits: source.polygonOffsetUnits,
  });
  clay.onBeforeCompile = shader => {
    shader.fragmentShader = alphaOnlyBaseMap(shader.fragmentShader);
  };
  return clay;
}

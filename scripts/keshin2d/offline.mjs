// Injected into the pinned engine module only for an explicit offline URL.
if (q.has("forgeOffline")) {
  setMode("manual");
  const initial = { ...VIEW };
  const sway = tune.sway, strand = tune.strand;
  let tick = 0;
  window.__forgeFrame = (state = {}) => {
    if (state.expression) {
      if (!Object.hasOwn(EXPR,state.expression)) throw new Error("Unknown expression");
      setExpr(state.expression);
    }
    idle = state.breath !== false;
    tune.sway = sway * (state.hair ?? 1);
    tune.strand = strand * (state.hair ?? 1);
    const [x,y,scale] = state.camera || [0,0,1];
    Object.assign(VIEW,{cx:initial.cx+x,cy:initial.cy+y,half:initial.half/scale});
    if (state.vowel) {
      const weights = Object.fromEntries(LS.VOWELS.map(v=>[v,Number(state.vowel===v)]));
      applyVowels(weights,1,1,state.mouthOpen ?? 1);
    } else restMouth();
    for (const p of PARAMS) {
      if (typeof state[p.key]==="number" && (p.key!=="mouthOpen" || !state.vowel))
        target[p.key] = clamp(state[p.key],p.min,p.max);
    }
    tick++;
    step(tick*1000/60,1/60);
    return {tick,...window.__state(),physics:window.__phys(),eyeR:F.eyeR,mouthOpen:F.mouthOpen,breath:body.breath};
  };
  window.__forgeMesh = () => ({view:VIEW,parts:parts.map(({L,mesh,cell})=>({name:L.name,
    cols:Math.max(2,Math.ceil(L.w/cell))+1, positions:Array.from(mesh.pos),triangles:mesh.count/3}))});
  window.__forgeGl = () => {
    const debug=gl.getExtension("WEBGL_debug_renderer_info");
    return {version:gl.getParameter(gl.VERSION),
            renderer:gl.getParameter(debug?debug.UNMASKED_RENDERER_WEBGL:gl.RENDERER)};
  };
}

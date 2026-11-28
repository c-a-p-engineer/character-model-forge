/** Pose geometry diagnostics. Areas and crossings are measured in the model's paper plane. */
const cross = (a,b,c) => (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
const length = (a,b) => Math.hypot(b.x-a.x,b.y-a.y);
const edgeKey = (a,b) => a<b ? `${a}:${b}` : `${b}:${a}`;

function alphaSampler(texture) {
  const image=texture?.image;
  if (!image) return () => true;
  const canvas=document.createElement("canvas");
  canvas.width=image.width; canvas.height=image.height;
  const ctx=canvas.getContext("2d",{willReadFrequently:true});
  ctx.drawImage(image,0,0);
  const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  const coord=(x,n)=>Math.max(0,Math.min(n-1,Math.round(x*(n-1))));
  return (u,v)=>pixels[4*(coord(v,canvas.height)*canvas.width+coord(u,canvas.width))+3]>=108;
}

export function prepareGeometry(meshes, vertex) {
  return meshes.filter(m=>!m.material.name.startsWith("face-") && !m.material.name.startsWith("cap-")).map(mesh=>{
    const geo=mesh.geometry;
    const uv=geo.attributes.uv;
    const weight=geo.attributes.skinWeight, index=geo.attributes.skinIndex;
    const rest=Array.from({length:geo.attributes.position.count},(_,i)=>vertex(mesh,i));
    const vectors=rest.map((_,i)=>{
      const result=new Map();
      for (let c=0;c<4;c++) {
        const w=weight.getComponent(i,c);
        if (w) result.set(index.getComponent(i,c),w);
      }
      return result;
    });
    const triangles=[];
    const edges=new Map();
    const alpha=alphaSampler(mesh.material.map);
    const count=geo.index?.count??rest.length;
    const at=i=>geo.index?geo.index.getX(i):i;
    for (let i=0;i<count;i+=3) {
      const tri=[at(i),at(i+1),at(i+2)];
      const center=[tri.reduce((sum,v)=>sum+uv.getX(v),0)/3,tri.reduce((sum,v)=>sum+uv.getY(v),0)/3];
      if (!alpha(...center) && !tri.some(v=>alpha(uv.getX(v),uv.getY(v)))) continue;
      triangles.push({tri,area:cross(...tri.map(v=>rest[v]))});
      for (const [a,b] of [[tri[0],tri[1]],[tri[1],tri[2]],[tri[2],tri[0]]]) {
        const key=edgeKey(a,b);
        if (edges.has(key)) edges.get(key).count++;
        else edges.set(key,{a,b,count:1,len:length(rest[a],rest[b])});
      }
    }
    let maxWeightError=0,maxWeightJump=0;
    for (const v of vectors) maxWeightError=Math.max(maxWeightError,Math.abs([...v.values()].reduce((a,b)=>a+b,0)-1));
    for (const {a,b} of edges.values()) {
      const va=vectors[a],vb=vectors[b];
      maxWeightJump=Math.max(maxWeightJump,[...new Set([...va.keys(),...vb.keys()])]
        .reduce((sum,key)=>sum+Math.abs((va.get(key)??0)-(vb.get(key)??0)),0));
    }
    return { mesh, rest, triangles, edges:[...edges.values()],maxWeightError,maxWeightJump };
  });
}

export function geometryMetrics(prepared, vertex) {
  let triangles=0, flipped=0, crossings=0, maxWeightError=0, maxWeightJump=0;
  const stretch=[], perSurface={};
  for (const surface of prepared) {
    const {mesh,rest,edges}=surface;
    const moved=rest.map((_,i)=>vertex(mesh,i));
    let flippedHere=0,crossingsHere=0;
    for (const {tri,area} of surface.triangles) {
      if (Math.abs(area)<1e-9) continue;
      triangles++;
      if (cross(...tri.map(i=>moved[i]))*area<0) flippedHere++;
    }
    const boundary=edges.filter(edge=>edge.count===1);
    for (let i=0;i<boundary.length;i++) {
      const {a,b}=boundary[i];
      for (let j=i+1;j<boundary.length;j++) {
        const {a:c,b:d}=boundary[j];
        if ([a,b].includes(c) || [a,b].includes(d)) continue;
        const [p,q,r,s]=[a,b,c,d].map(k=>moved[k]);
        if (cross(p,q,r)*cross(p,q,s)<-1e-13 && cross(r,s,p)*cross(r,s,q)<-1e-13) crossingsHere++;
      }
    }
    for (const {a,b,len} of edges) if (len>1e-5) stretch.push(length(moved[a],moved[b])/len);
    flipped+=flippedHere; crossings+=crossingsHere;
    maxWeightError=Math.max(maxWeightError,surface.maxWeightError);
    maxWeightJump=Math.max(maxWeightJump,surface.maxWeightJump);
    perSurface[mesh.material.name]={flipped:flippedHere,projectedBoundaryCrossings:crossingsHere};
  }
  stretch.sort((a,b)=>a-b);
  const quantile=t=>stretch[Math.floor((stretch.length-1)*t)]??null;
  return {triangles,flipped,projectedBoundaryCrossings:crossings,edgeStretchP05:quantile(.05),
    edgeStretchP95:quantile(.95),maxWeightError,maxAdjacentWeightL1:maxWeightJump,perSurface};
}

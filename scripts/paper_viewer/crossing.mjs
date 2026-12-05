// Surface-crossing test. AABB broad phase then edges against opposing faces.
// Intentionally ignores parallel/coplanar contact, vertex-only touches and
// containment with no intersecting edges. Use it with closed-shape/visual checks.
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const axes=[0,1,2];
const bounds=ps=>[axes.map(i=>Math.min(...ps.map(x=>x[i]))),axes.map(i=>Math.max(...ps.map(x=>x[i])))];
const overlap=(a,b)=>axes.every(i=>a[0][i]<b[1][i]+1e-6&&b[0][i]<a[1][i]+1e-6);
function crossesEdge(edge, face) {
 const d=sub(edge[1],edge[0]), a=sub(face[1],face[0]), b=sub(face[2],face[0]);
 const p=cross(d,b), det=dot(a,p);
 if (Math.abs(det)<1e-13)return false;
 const s=sub(edge[0],face[0]), u=dot(s,p)/det;
 if(u<=1e-6||u>=1-1e-6)return false;
 const q=cross(s,a), v=dot(d,q)/det;
 if(v<=1e-6||u+v>=1-1e-6)return false;
 const t=dot(b,q)/det;
 return t>1e-6&&t<1-1e-6;
}
export function triangleCrosses(a,b) {
 return [0,1,2].some(i=>crossesEdge([a[i],a[(i+1)%3]],b)||crossesEdge([b[i],b[(i+1)%3]],a));
}
export function countCrossings(hairPts,hairIdx,otherPts,otherIdx,limit=Infinity){
 const rows=(pts,idx,filter)=>{const r=[];for(let i=0;i<idx.length;i+=3){
   const q=[pts[idx[i]],pts[idx[i+1]],pts[idx[i+2]]];const b=bounds(q);
   if(!filter||overlap(b,filter))r.push([q,b,i/3]);
 }return r;};
 const outer=bounds(hairPts),comp=rows(otherPts,otherIdx,outer);
 if(!comp.length)return 0;
 let count=0;
 for(const [q,g] of rows(hairPts,hairIdx)){
  for(const [r,b] of comp)if(overlap(g,b)&&triangleCrosses(q,r)){if(++count>=limit)return count;}
 }return count;
}

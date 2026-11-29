// Direct draw of image2live2d's image-space meshes and interpolated IRR keyforms.
const canvas = document.querySelector("#art");
const status = document.querySelector("#status");
const offline = new URLSearchParams(location.search).has("offline");
if (offline) document.body.dataset.offline = "";
const gl = canvas.getContext("webgl2", {alpha:true,premultipliedAlpha:true,preserveDrawingBuffer:true});
if (!gl) throw new Error("WebGL2 is required");
const vs = `#version 300 es
in vec2 position;
in vec2 uv;
out vec2 texcoord;
void main(){gl_Position=vec4(position.x*2.-1.,position.y*2.-1.,0.,1.);texcoord=uv;}`;
const fs = `#version 300 es
precision mediump float;
in vec2 texcoord;
out vec4 color;
uniform sampler2D tex;
uniform float opacity;
void main(){color=texture(tex,texcoord)*opacity;}`;
function compile(kind, text) {
  const shader = gl.createShader(kind);
  gl.shaderSource(shader,text);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
  return shader;
}
const program = gl.createProgram();
gl.attachShader(program,compile(gl.VERTEX_SHADER,vs));
gl.attachShader(program,compile(gl.FRAGMENT_SHADER,fs));
gl.linkProgram(program);
if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
gl.useProgram(program);
gl.enable(gl.BLEND);
gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
const alpha = gl.getUniformLocation(program,"opacity");
const json = async path => {
  const response = await fetch(path);
  if (!response.ok) throw new Error("Failed to fetch " + path);
  return response.json();
};
function buffer(type,data,usage) {
  const result=gl.createBuffer();
  gl.bindBuffer(type,result);
  gl.bufferData(type,data,usage);
  return result;
}
function attr(name, array, usage) {
  const slot=gl.getAttribLocation(program,name);
  const result=buffer(gl.ARRAY_BUFFER,array,usage);
  gl.enableVertexAttribArray(slot);
  gl.vertexAttribPointer(slot,2,gl.FLOAT,false,0,0);
  return result;
}
function image(path) {
  return new Promise((resolve,reject) => {
    const pic=new Image();
    pic.onload=()=>resolve(pic);
    pic.onerror=()=>reject(new Error("Failed to load "+path));
    pic.src=path;
  });
}
function keys(parameter,value) {
  const forms=parameter.keyforms;
  if (!forms.length) return [];
  if (value<=forms[0].value) return [[forms[0],1]];
  for (let i=1;i<forms.length;i++) {
    if (value<=forms[i].value) {
      const k=(value-forms[i-1].value)/(forms[i].value-forms[i-1].value);
      return [[forms[i-1],1-k],[forms[i],k]];
    }
  }
  return [[forms.at(-1),1]];
}
function groupTransform(group,settings,parameters) {
  const values={x:0,y:0,z:0};
  for (const [id,[axis,atExtreme]] of Object.entries(group.rot)) {
    const p=parameters[id];
    if (p) values[axis]=(settings[id]??p.default)*atExtreme/Math.max(Math.abs(p.min),Math.abs(p.max));
  }
  const [px,py]=group.pivot;
  const c=Math.cos(values.z),s=Math.sin(values.z), cx=Math.cos(values.y),cy=Math.cos(values.x);
  return (x,y) => [(x-px)*cx*c-(y-py)*cy*s+px,(x-px)*cx*s+(y-py)*cy*c+py];
}
function gridWarp(grid,keysets) {
  const {id,grid_rows:rows,grid_cols:cols,grid_vertices:points}=grid;
  const [x0,y0]=points[0], [x1,y1]=points.at(-1);
  const shift=points.map(()=>[0,0]);
  for(const forms of keysets){
    for(const [key,weight] of forms){
      const values=key.deformer_offsets[id];
      if(!values||weight===0)continue;
      values.forEach(([x,y],i)=>{shift[i][0]+=.42*x*weight;shift[i][1]+=.42*y*weight;});
    }
  }
  return (x,y)=>{
    const gx=Math.min(cols-1,Math.max(0,(cols-1)*(x-x0)/(x1-x0)));
    const gy=Math.min(rows-1,Math.max(0,(rows-1)*(y-y0)/(y1-y0)));
    const a=Math.min(cols-2,Math.floor(gx)), b=Math.min(rows-2,Math.floor(gy));
    const u=gx-a,v=gy-b,i=b*cols+a;
    const sample=k=>(1-v)*((1-u)*shift[i][k]+u*shift[i+1][k])+v*((1-u)*shift[i+cols][k]+u*shift[i+cols+1][k]);
    return [x+sample(0), y+sample(1)];
  };
}
try {
  const [rig, groups] = await Promise.all([json("./rig.json"),json("./groups.json")]);
  const meshes=Object.fromEntries(rig.meshes.map(mesh=>[mesh.part_id,mesh]));
  const textures=Object.fromEntries(rig.textures.map(tex=>[tex.id,tex.path]));
  const params=Object.fromEntries(rig.parameters.map(p=>[p.id,p]));
  const head=new Set(groups.head.parts);
  const bodyAxes=new Set(Object.keys(groups.body.rot));
  const headAxes=new Set(Object.keys(groups.head.rot));
  const warpGrids=rig.deformers.filter(d=>d.type==="warp"&&d.grid_rows>=2&&d.grid_cols>=2);
  const ordered=rig.parts.filter(p=>meshes[p.id]).sort((a,b)=>a.draw_order-b.draw_order);
  const bitmaps=await Promise.all(ordered.map(p=>image("./textures/"+encodeURIComponent(textures[p.texture_id]))));
  const parts=ordered.map((p,i)=>{
    const mesh=meshes[p.id], original=new Float32Array(mesh.vertices.flat());
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    const position=attr("position",original,gl.DYNAMIC_DRAW);
    attr("uv",new Float32Array(mesh.uvs.flat()),gl.STATIC_DRAW);
    const indices=new Uint32Array(mesh.triangles.flat());
    buffer(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    const tex=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,bitmaps[i]);
    return {p,vao,position,tex,original,count:indices.length};
  });
  const rigInfo=groups.canvas;
  const cssWidth=Math.min(rigInfo[0],480);
  function draw(settings={}, options={}) {
    const width=options.width??cssWidth;
    const height=options.height??Math.round(width*rigInfo[1]/rigInfo[0]);
    if (canvas.width!==width || canvas.height!==height){canvas.width=width;canvas.height=height;}
    gl.viewport(0,0,width,height);
    gl.clearColor(0,0,0,0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    const bounded=Object.fromEntries(Object.entries(settings).filter(([k,v])=>params[k]&&Number.isFinite(v))
      .map(([k,v])=>[k,Math.min(params[k].max,Math.max(params[k].min,v))]));
    const selected=rig.parameters.map(p=>[p.id,keys(p,bounded[p.id]??p.default)]);
    const moveHead=groupTransform(groups.head,bounded,params);
    const rollHead=groupTransform(groups.head,{...bounded,ParamAngleX:0,ParamAngleY:0},params);
    const directionKeys=selected.filter(([id])=>id==="ParamAngleX"||id==="ParamAngleY").map(([,forms])=>forms);
    const warps=Object.fromEntries(warpGrids.map(grid=>[grid.id,gridWarp(grid,directionKeys)]));
    const moveBody=groupTransform(groups.body,bounded,params);
    const scale=options.scale??1, [px,py]=options.position??[0,0];
    for (const part of parts) {
      const {id,opacity:base}=part.p;
      const isHead=head.has(id), dest=part.original.slice();
      const warp=isHead ? warps[part.p.parent_deformer] : null;
      let opacity=base;
      for (const [p, forms] of selected) {
        if (forms.some(([k])=>Object.hasOwn(k.opacity_overrides,id)))
          opacity*=forms.reduce((n,[k,w])=>n+w*(k.opacity_overrides[id]??base),0)/(base||1);
        if ((isHead&&headAxes.has(p))||(!isHead&&bodyAxes.has(p))) continue;
        for (const [key,weight] of forms) {
          const delta=key.mesh_offsets[id];
          if (!delta||!weight) continue;
          for(let i=0;i<delta.length;i++){dest[2*i]+=delta[i][0]*weight;dest[2*i+1]+=delta[i][1]*weight;}
        }
      }
      if (opacity<=0.001) continue;
      for (let j=0;j<dest.length;j+=2) {
        let x=dest[j],y=dest[j+1];
        if (warp) [x,y]=rollHead(...warp(x,y));
        else if (isHead) [x,y]=moveHead(x,y);
        [x,y]=moveBody(x,y);
        dest[j]=(x-.5)*scale+.5+px;dest[j+1]=(y-.5)*scale+.5+py;
      }
      gl.uniform1f(alpha,opacity);
      gl.bindTexture(gl.TEXTURE_2D,part.tex);
      gl.bindVertexArray(part.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER,part.position);
      gl.bufferSubData(gl.ARRAY_BUFFER,0,dest);
      gl.drawElements(gl.TRIANGLES,part.count,gl.UNSIGNED_INT,0);
    }
    return canvas;
  }
  window.forgeFrame = (frame,frames,options) => draw(frames[frame]??{},options).toDataURL("image/png").split(",")[1];
  window.forgePose = (settings,options) => draw(settings,options).toDataURL("image/png").split(",")[1];
  window.forgeGL = () => {
    const d=gl.getExtension("WEBGL_debug_renderer_info");
    return gl.getParameter(d?d.UNMASKED_RENDERER_WEBGL:gl.RENDERER);
  };
  draw();
  status.textContent="準備完了";
  if(!offline){
    const inputs=[];
    const holder=document.querySelector("#controls");
    const state={};
    const labelNames={ParamAngleX:"顔の左右",ParamAngleY:"顔の上下",ParamAngleZ:"首の傾き",
      ParamEyeLOpen:"目（左）",ParamEyeROpen:"目（右）",ParamEyeBallX:"視線の左右",ParamEyeBallY:"視線の上下",
      ParamMouthOpenY:"開口",ParamMouthForm:"口の形",ParamBodyAngleZ:"身体の傾き",ParamBreath:"呼吸",
      ParamArmLA:"左腕",ParamArmRA:"右腕",ParamArmLB:"左ひじ",ParamArmRB:"右ひじ",
      ParamLegLA:"左脚",ParamLegRA:"右脚",ParamLegLB:"左ひざ",ParamLegRB:"右ひざ"};
    for(const [id,name] of Object.entries(labelNames)){
      const p=params[id];
      if(!p)continue;
      const label=document.createElement("label"),input=document.createElement("input");
      label.append(name,input);
      Object.assign(input,{type:"range",min:p.min,max:p.max,value:p.default,step:(p.max-p.min)/100});
      input.oninput=()=>{state[id]=Number(input.value);draw(state);};
      holder.append(label);
      inputs.push([input,p]);
    }
    document.querySelector("#reset").onclick=()=>{
      for(const [input,p] of inputs){input.value=p.default;delete state[p.id];}
      draw();
    };
  }
} catch(e) {
  status.textContent=e.message;
  window.forgeError=e.message;
}

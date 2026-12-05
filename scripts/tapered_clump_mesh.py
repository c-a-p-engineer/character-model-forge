"""Evaluate actual Blender Curve beveled geometry, one taper per secondary lock."""
import bpy,json,sys
from pathlib import Path
from collections import Counter
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=2:raise SystemExit('Usage: blender -b --python-exit-code 2 -P SCRIPT -- guides.json output.json')
source,output=map(Path,args)
if source.resolve()==output.resolve() or output.exists():raise ValueError("Output must be a new, separate path")

result=[]
for spec in json.loads(source.read_text()):
 pts=spec['points']
 if not isinstance(spec['label'],str) or len(pts)<2 or not 0<float(spec['bevel'])<1:raise ValueError("Invalid guide")
 if any(len(q['p'])!=3 or not 0<float(q['radius'])<=2 for q in pts):raise ValueError('Guide point shape/radius')
 data=bpy.data.curves.new(spec['label'],'CURVE');data.dimensions='3D';data.resolution_u=5
 data.bevel_depth=spec['bevel'];data.bevel_resolution=2;data.use_fill_caps=True
 sp=data.splines.new('BEZIER');sp.bezier_points.add(len(spec['points'])-1)
 for dst,src in zip(sp.bezier_points,spec['points']):
  dst.co=src['p'];dst.handle_left_type='AUTO';dst.handle_right_type='AUTO';dst.radius=src['radius']
 ob=bpy.data.objects.new(spec['label'],data);bpy.context.scene.collection.objects.link(ob)
 dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);m=ev.to_mesh();m.calc_loop_triangles()
 # Blender's cap corner copies must be welded numerically before writing one closed glTF surface.
 keys={};P=[];lookup=[]
 for v in m.vertices:
  p=tuple(v.co);k=tuple(round(t,7) for t in p)
  if k not in keys:keys[k]=len(P);P.append(p)
  lookup.append(keys[k])
 F=[[lookup[v] for v in t.vertices] for t in m.loop_triangles]
 F=[t for t in F if len(set(t))==3]
 h=Counter((a,b) for row in F for a,b in zip(row,row[1:]+row[:1]))
 assert all(h[(b,a)]==1 for a,b in h) and max(h.values(),default=0)==1,(spec['label'],len(P),len(F))
 result.append({'label':spec['label'],'positions':P,'triangles':F})
 ev.to_mesh_clear()
output.write_text(json.dumps(result,separators=(',',':'))+'\n')
print('MODELED',[(a['label'],len(a['triangles'])) for a in result])

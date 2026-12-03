"""Blender CPU correspondence and mesh audit for the two public fixtures and ring."""
import bpy, bmesh, json, sys,time,resource
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);report={}
def clear():bpy.ops.wm.read_factory_settings(use_empty=True)
def audit(obj,prefix):
    dep=bpy.context.evaluated_depsgraph_get()
    o=obj.evaluated_get(dep);mesh=o.to_mesh()
    mesh.calc_loop_triangles()
    v=[list(o.matrix_world@p.co) for p in mesh.vertices]
    f=[list(tri.vertices) for tri in mesh.loop_triangles]
    uv=sum(len(l.data) for l in mesh.uv_layers)
    texcoords=len(set(tuple(round(q,5) for q in x.uv) for layer in mesh.uv_layers for x in layer.data))
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    r={'vertices':len(v),'triangles':len(f),'quads':sum(len(p.vertices)==4 for p in mesh.polygons),'uv_layers':len(mesh.uv_layers),'uv_values':texcoords,'welded_verts':len(bm.verts),'nonmanifold_after_positional_weld':sum(not e.is_manifold for e in bm.edges),'bbox':[list(map(min,zip(*v))),list(map(max,zip(*v)))]}
    prefix.write_text(json.dumps({'p':v,'f':f}))
    bm.free();o.to_mesh_clear()
    return r
for case in ['head','prop','hinge']:
    path=root/case
    clear();start=time.perf_counter()
    bpy.ops.import_scene.gltf(filepath=str((path/'model.glb').resolve()))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    end=time.perf_counter()
    a=audit(obj,path/'forma-geometry.json');a['blender_import_seconds']=end-start
    clear();start=time.perf_counter()
    if case=='head':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.25)
        obj=bpy.context.object;obj.scale=(.9,.8,1)
    else:
        if case=='prop':
            bpy.ops.mesh.primitive_cube_add(size=1);obj=bpy.context.object;obj.scale=(.30,.20,.10)
            bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.12,depth=.05);obj=bpy.context.object
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.04,depth=.20);cut=bpy.context.object
        mod=obj.modifiers.new('Through bore','BOOLEAN');mod.object=cut;mod.operation='DIFFERENCE';mod.solver='EXACT'
    bpy.context.view_layer.update()
    b=audit(obj,path/'blender-geometry.json');b['construct_evaluate_and_audit_s']=time.perf_counter()-start
    report[case]={'forma_glb':a,'blender':b}
report['blender_version']=bpy.app.version_string;report['whole_blender_process_peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
(root/'blender-comparison.json').write_text(json.dumps(report,indent=2))

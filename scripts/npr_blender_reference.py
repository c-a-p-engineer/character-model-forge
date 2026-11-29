"""Capture a VRM using Blender's add-on MToon preview, without re-exporting."""
import argparse
import json
from pathlib import Path
import sys

import addon_utils
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from external_head_study import camera_setup, render_set


def load_reference(addon_root, source, fbx):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fbx:
        if bpy.ops.import_scene.fbx(filepath=str(source.resolve())) != {"FINISHED"}:
            raise RuntimeError("FBX import did not finish")
    else:
        sys.path.insert(0,str(addon_root.resolve()))
        addon = addon_utils.enable("VRM_Addon_for_Blender-release",default_set=True)
        if not addon or tuple(addon.bl_info["version"]) != (4,10,5):
            raise RuntimeError("Expected VRM Add-on 4.10.5")
        if bpy.ops.import_scene.vrm("EXEC_DEFAULT",filepath=str(source.resolve())) != {"FINISHED"}:
            raise RuntimeError("VRM import did not finish")
    bpy.context.view_layer.update()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("addon","vrm","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--fbx",action="store_true",help="Clay render of an FBX with its source shaders excluded")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    load_reference(args.addon, args.vrm, args.fbx)
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type=="MESH"]
    coordinates = [o.matrix_world @ Vector(p) for o in meshes for p in o.bound_box]
    bottom,top = min(p.z for p in coordinates),max(p.z for p in coordinates)
    height = top-bottom
    target = Vector((0,0,top-.16*height))
    ortho = height*.55
    if not args.fbx:
        rig = next(obj for obj in scene.objects if obj.type=="ARMATURE")
        neck = rig.data.vrm_addon_extension.vrm1.humanoid.human_bones.neck.node.bone_name
        if neck:
            neck_height = (rig.matrix_world @ rig.data.bones[neck].head_local).z
            target.z = (top+neck_height)/2
            ortho = (top-neck_height)*1.92/1.52
    camera = camera_setup(target,ortho,360)
    args.out.mkdir(parents=True,exist_ok=True)
    records = {}
    for obj in meshes:
        obj.data.calc_loop_triangles()
        records[obj.name] = {"vertices":len(obj.data.vertices), "triangles":len(obj.data.loop_triangles),
                             "uv":len(obj.data.uv_layers),
                             "morphs":len(obj.data.shape_keys.key_blocks)-1 if obj.data.shape_keys else 0}
    (args.out/"blender-structure.json").write_text(json.dumps(records,indent=2)+"\n")
    angles={"front":0,"quarter":45,"side":90}
    if args.fbx:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "SINGLE"
        scene.display.shading.single_color = (.61,.64,.70)
        scene.display.shading.show_cavity = True
        angles.update(other=180,other_quarter=225)
    render_set(args.out,"blender",meshes,camera,target,angles)


if __name__=="__main__":
    main()

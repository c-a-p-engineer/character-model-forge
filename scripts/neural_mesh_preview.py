"""Render a neural GLB or VRM with normalized orthographic CPU review cameras."""
import argparse
import math
import re
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from external_head_study import camera_setup
from npr_blender_reference import load_reference

ANGLES = {"front": 0, "quarter": 45, "side": 90, "back": 180}


def load(source, addon):
    if source.suffix.lower() == ".vrm":
        if addon is None:
            raise ValueError("VRM preview requires --addon")
        load_reference(addon, source, False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if bpy.ops.import_scene.gltf(filepath=str(source.resolve())) != {"FINISHED"}:
            raise ValueError("GLB import failed")
    bpy.context.view_layer.update()
    return [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and not obj.hide_render]


def render_views(output, scene, camera, target, height, scale, suffix, angles):
    camera.data.ortho_scale = height * scale
    for view, degrees in angles.items():
        angle = math.radians(degrees)
        camera.location = target + Vector((math.sin(angle), -math.cos(angle), 0)) * height * 3
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output / f"{suffix}-{view}.png")
        bpy.ops.render.render(write_still=True)


def main(args):
    start = time.perf_counter()
    meshes = load(args.source, args.addon)
    if args.mesh_pattern:
        selected = []
        for obj in meshes:
            if re.search(args.mesh_pattern, obj.name, re.IGNORECASE):
                selected.append(obj)
            else:
                obj.hide_render = True
        meshes = selected
    if not meshes:
        raise ValueError("No meshes matched the preview")
    bounds = [obj.matrix_world @ Vector(p) for obj in meshes for p in obj.bound_box]
    minima = Vector(tuple(min(p[axis] for p in bounds) for axis in range(3)))
    maxima = Vector(tuple(max(p[axis] for p in bounds) for axis in range(3)))
    height = maxima.z - minima.z
    if height <= 0:
        raise ValueError("No mesh height")
    target = (minima + maxima) * 0.5
    frame = max(maxima - minima) if args.part else height
    face = Vector((target.x, target.y, maxima.z - height * 0.17))
    scene = bpy.context.scene
    camera = camera_setup(target, frame * 1.16, args.size)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "16"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "SINGLE"
    shading.single_color = (0.54, 0.60, 0.69)
    args.out.mkdir(parents=True, exist_ok=True)
    render_views(args.out, scene, camera, target, frame, 1.16, "clay", ANGLES)
    if not args.part:
        render_views(args.out, scene, camera, face, height, 0.51, "head", ANGLES)
    if args.source.suffix.lower() == ".glb":
        shading.light = "FLAT"
        shading.color_type = "VERTEX"
        render_views(args.out, scene, camera, target, frame, 1.16, "vertex", ANGLES)

    solid = bpy.data.materials.new("Surface")
    solid.diffuse_color = (0.54, 0.60, 0.69, 1)
    lines = bpy.data.materials.new("Lines")
    lines.diffuse_color = (0.03, 0.04, 0.07, 1)
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    for obj in meshes:
        obj.data.materials.clear()
        obj.data.materials.append(solid)
        obj.data.materials.append(lines)
        for p in obj.data.polygons:
            p.material_index = 0
        wire = obj.modifiers.new("Topology overlay", "WIREFRAME")
        wire.use_replace = False
        wire.use_even_offset = False
        wire.use_boundary = True
        wire.thickness = height * 0.0006 / max(obj.matrix_world.to_scale())
        wire.offset = 1
        wire.material_offset = 1
    render_views(args.out, scene, camera, target, frame, 1.16, "wire", {"quarter": ANGLES["quarter"]})
    print(f"{len(meshes)} meshes. Preview time {time.perf_counter()-start:.2f}s")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--addon", type=Path)
    cli.add_argument("--size", type=int, default=384)
    cli.add_argument("--mesh-pattern", help="Include only mesh objects matching this regular expression")
    cli.add_argument("--part", action="store_true", help="Frame the widest axis and omit head close-ups")
    main(cli.parse_args(sys.argv[sys.argv.index("--") + 1:]))

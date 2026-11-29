"""Dress a licensed modular avatar with existing rigged parts in a matched rest pose."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from time import perf_counter

import bpy
import bmesh
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modular_avatar import normalize_mtoon_fallback, transform_mesh
from npr_blender_reference import load_reference


def humanoid(rig):
    bones = rig.data.vrm_addon_extension.vrm1.humanoid.human_bones
    return {key.value: item.node.bone_name for key, item in bones.human_bone_name_to_human_bone().items()
            if item.node.bone_name}


def rest_joints(rig, mapping):
    return {key: rig.matrix_world @ rig.data.bones[name].head_local for key, name in mapping.items()}


def interpolate(stations, x):
    if x <= stations[0][0]:
        return stations[0][1]
    for (a, u), (b, v) in zip(stations, stations[1:]):
        if x <= b:
            return u + (v - u) * (x - a) / (b - a)
    return stations[-1][1]


def shape_body(rig, meshes, profile):
    if any(a[0] >= b[0] or a[1] >= b[1] for a, b in zip(profile, profile[1:])):
        raise ValueError("Body control rows must be monotone")

    def remap(point):
        return Vector((point.x * interpolate([(row[0], row[2]) for row in profile], point.z),
                       point.y * interpolate([(row[0], row[3]) for row in profile], point.z),
                       interpolate([row[:2] for row in profile], point.z) + max(0., point.z - profile[-1][0])))

    for obj in meshes:
        # Leave already-matched head UV, skin, split normals and morphs alone.
        if min((obj.matrix_world @ co).z for co in map(Vector, obj.bound_box)) < profile[-1][0]:
            transform_mesh(obj, remap)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    world = rig.matrix_world.copy()
    inv = world.inverted()
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in rig.data.edit_bones:
        bone.use_connect = False
    for bone in rig.data.edit_bones:
        bone.head = inv @ remap(world @ bone.head)
        bone.tail = inv @ remap(world @ bone.tail)
    bpy.ops.object.mode_set(mode="OBJECT")


def remove_material_regions(obj, names):
    if obj.data.shape_keys:
        raise ValueError("Wardrobe removal cannot edit a morph mesh")
    slots = {i for i, slot in enumerate(obj.material_slots) if any(s in slot.name for s in names)}
    if len(slots) != len(names):
        raise ValueError("Wardrobe selectors no longer match the licensed source")
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    try:
        faces = [f for f in mesh.faces if f.material_index in slots]
        removed = len(faces)
        bmesh.ops.delete(mesh, geom=faces, context="FACES")
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()
    for index in sorted(slots, reverse=True):
        obj.data.materials.pop(index=index)
    return removed


def clean_covered_skin(obj, config):
    """Hide skin under the torso shell and sample an unused plain-skin UV patch for the legs."""
    skin, = (i for i, material in enumerate(obj.data.materials) if "_Body_00_SKIN" in material.name)
    world = obj.matrix_world
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    try:
        min_z, max_z, half_width = config["covered_torso"]
        faces = [face for face in mesh.faces if face.material_index == skin
                 and min_z < (p := world @ face.calc_center_median()).z < max_z
                 and abs(p.x) < half_width]
        bmesh.ops.delete(mesh, geom=faces, context="FACES")
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()

    uv = obj.data.uv_layers.active.data
    mtoon = obj.data.materials[skin].vrm_addon_extension.mtoon1
    image = mtoon.pbr_metallic_roughness.base_color_texture.index.source
    if not image:
        raise ValueError("Missing original body texture")
    width, height = image.size
    colors = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(colors)
    colors = colors.reshape(height, width, 4)
    world_points = [world @ v.co for v in obj.data.vertices]
    eligible = []
    for face in obj.data.polygons:
        if face.material_index != skin:
            continue
        center = world @ face.center
        if config["skin_sample_z"][0] < center.z < config["skin_sample_z"][1]:
            for loop in face.loop_indices:
                u, v = uv[loop].uv
                if 0 <= u < 1 and 0 <= v < 1:
                    px = min(width - 1, int(u * width))
                    py = min(height - 1, int(v * height))
                    rgb = colors[py, px]
                    # Favor plain, warm skin and exclude the belt/boot decoration.
                    if rgb[3] > .95 and rgb[0] > .75 and rgb[1] > .57 and rgb[2] > .43:
                        eligible.append((u, v, rgb[:3]))
    if not eligible:
        raise ValueError("No plain skin texel sample matched the original body")
    median = np.median([rgb for _, _, rgb in eligible], axis=0)
    u, v, _ = min(eligible, key=lambda row: np.linalg.norm(row[2] - median))
    edited = 0
    for face in obj.data.polygons:
        if face.material_index == skin and (world @ face.center).z < config["leg_uv_below"]:
            for loop in face.loop_indices:
                co = world_points[obj.data.loops[loop].vertex_index]
                # Give the loops distinct UVs within one source texel.
                uv[loop].uv = (u + (co.y + .23 * co.x) * .001 / width,
                               v + co.z * .001 / height)
            edited += 1
    obj.data.update()
    return {"covered_skin_faces": len(faces), "leg_skin_faces": edited,
            "leg_texture_probe_uv": [u, v]}


def fit_part(obj, category, source_map, target_map, source, target, rig, config):
    if obj.data.shape_keys:
        raise ValueError(f"Cannot transplant morph mesh {obj.name}")
    by_bone = {value: name for name, value in source_map.items()}
    transform = obj.matrix_world.copy()
    inv = transform.inverted()
    group_names = {g.index: by_bone.get(g.name) for g in obj.vertex_groups}
    new_weights = []
    new_points = []
    depth_scale = config["depth_scale"][category]
    width_scale = config["width_scale"][category]
    anchors = {
        "shirt": ("hips", "spine", "chest", "neck"),
        "shorts": ("hips", "spine"),
    }
    if category in anchors:
        stations = [(source[name].z, target[name].z) for name in anchors[category]]
    for vertex in obj.data.vertices:
        p = transform @ vertex.co
        weights = [(group_names[g.group], g.weight) for g in vertex.groups if g.weight > 1e-7]
        if not weights or any(name not in target_map for name, _ in weights):
            raise ValueError(f"Unmapped garment influence on {obj.name}")
        if category == "shirt" or category == "shorts":
            dz = interpolate(stations, p.z) - min(max(p.z, stations[0][0]), stations[-1][0])
            offset = sum(((target[name].x - source[name].x * width_scale) * w
                          for name, w in weights if "Arm" in name or "Shoulder" in name
                          or (category == "shorts" and "Leg" in name)), 0.0)
            if category == "shirt":
                dz += sum(((target[name].z - interpolate(stations, source[name].z)) * w
                           for name, w in weights if "Arm" in name or "Shoulder" in name), 0.0)
            if category == "shirt" and obj.name.startswith("Sleeve") and "sleeve_height_scale" in config:
                arm = "leftUpperArm" if p.x > 0 else "rightUpperArm"
                z = target[arm].z + (p.z - source[arm].z) * config["sleeve_height_scale"]
            else:
                hem_drop = 0.0
                if category == "shirt":
                    t = max(0., min(1., (source["spine"].z - p.z) / (source["spine"].z - source["hips"].z)))
                    hem_drop = config.get("shirt_hem_drop", 0.0) * t*t*(3 - 2*t)
                z = p.z + dz - hem_drop
            q = Vector((p.x * width_scale + offset, p.y * depth_scale, z))
        elif category == "shoes":
            foot, = {name for name, _ in weights}
            o, d = source[foot], target[foot]
            q = Vector((d.x + (p.x - o.x) * width_scale,
                        d.y + (p.y - o.y) * depth_scale,
                        config["shoe_floor_m"] + (p.z - config["donor_shoe_floor_m"]) * config["shoe_height_scale"]))
        else:
            q = Vector((p.x * width_scale, p.y * depth_scale + config["tuft_offset"][0],
                        p.z + config["tuft_offset"][1]))
        new_weights.append(weights)
        new_points.append(inv @ q)

    for vertex, point in zip(obj.data.vertices, new_points, strict=True):
        vertex.co = point
    obj.vertex_groups.clear()
    groups = {}
    for vertex, weights in enumerate(new_weights):
        for name, weight in weights:
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=target_map[name])
            groups[name].add([vertex], weight, "REPLACE")
    for modifier in list(obj.modifiers):
        if modifier.type == "ARMATURE":
            obj.modifiers.remove(modifier)
    bpy.context.view_layer.objects.active = obj
    if obj.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    obj.parent = rig
    obj.matrix_world = transform
    obj.modifiers.new("Fitted VRM skin", "ARMATURE").object = rig
    obj.data.update()


def main(args):
    started = perf_counter()
    config = json.loads(args.configuration.read_text())
    load_reference(args.addon, args.base, False)
    rig, = (obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
    target_map = humanoid(rig)
    base_objects = set(bpy.context.scene.objects)
    meshes = [obj for obj in base_objects if obj.type == "MESH"]
    skin, = (obj for obj in meshes if obj.name == config["body"])
    shape_body(rig, meshes, config["body_profile"])
    removed = remove_material_regions(skin, config["old_wardrobe"])
    bpy.context.view_layer.update()
    coverage = clean_covered_skin(skin, config) if "covered_torso" in config else {}

    if bpy.ops.import_scene.vrm("EXEC_DEFAULT", filepath=str(args.parts.resolve())) != {"FINISHED"}:
        raise RuntimeError("Parts source could not be imported")
    added = set(bpy.context.scene.objects) - base_objects
    source_rig, = (obj for obj in added if obj.type == "ARMATURE")
    source_map = humanoid(source_rig)
    # The existing sculpted tuft has descendant spring weights. Treat it as a rigid head accessory here.
    for bone in source_rig.data.bones:
        if bone.name.startswith("hair_tuft"):
            source_map[bone.name] = bone.name
            target_map[bone.name] = target_map["head"]
    source, target = rest_joints(source_rig, source_map), rest_joints(rig, target_map)
    kept = set()
    counts = Counter()
    for category, pattern in config["parts"].items():
        group = sorted((obj for obj in added if obj.type == "MESH" and re.fullmatch(pattern, obj.name)),
                       key=lambda obj: obj.name)
        if not group or kept.intersection(group):
            raise ValueError(f"Invalid selection for {category}")
        for obj in group:
            fit_part(obj, category, source_map, target_map, source, target, rig, config)
            obj.data.calc_loop_triangles()
            counts[category] += len(obj.data.loop_triangles)
            kept.add(obj)
    for obj in added - kept:
        bpy.data.objects.remove(obj, do_unlink=True)

    # The donor permission does not describe the added design and textures.
    meta = rig.data.vrm_addon_extension.vrm1.meta
    meta.vrm_name = "Forge art-first wardrobe study"
    meta.authors.add().value = "Character Model Forge"
    meta.other_license_url = ""
    meta.avatar_permission = "onlySeparatelyLicensedPerson"
    meta.references.add().value = "https://github.com/c-a-p-engineer/character-model-forge"
    meta.allow_redistribution = False
    meta.modification = "allowModification"
    meta.commercial_usage = "personalNonProfit"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [rig, *meshes, *kept]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "stylized-avatar.vrm"
    if bpy.ops.export_scene.vrm("EXEC_DEFAULT", filepath=str(path), armature_object_name=rig.name,
                                export_only_selections=True) != {"FINISHED"} or not path.is_file():
        raise RuntimeError("Art-first VRM export failed")
    normalize_mtoon_fallback(path, root_skinned_meshes=True)
    (args.output / "build-report.json").write_text(json.dumps({
        "seconds": round(perf_counter() - started, 3), "bytes": path.stat().st_size,
        "base_sha256": hashlib.sha256(args.base.read_bytes()).hexdigest(),
        "parts_sha256": hashlib.sha256(args.parts.read_bytes()).hexdigest(),
        "removed_wardrobe_faces": removed, "inserted_triangles": dict(counts),
        "skin_cleanup": coverage,
        "inserted_objects": sorted(o.name for o in kept),
    }, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("addon", "base", "parts", "configuration", "output"):
        cli.add_argument(name, type=Path)
    main(cli.parse_args(sys.argv[sys.argv.index("--") + 1:]))

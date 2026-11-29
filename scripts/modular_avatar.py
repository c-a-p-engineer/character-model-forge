"""Build the small modular-avatar experiment from pinned, licensed VRM assets."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
from time import perf_counter

import addon_utils
import bpy
from mathutils import Vector
import numpy as np


PRESET_MAP = dict(a="aa", i="ih", u="ou", e="ee", o="oh", joy="happy", fun="relaxed",
                  sorrow="sad", blink_l="blink_left", blink_r="blink_right")


def load_asset(folder, entry):
    path = folder / entry["file"]
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"Source checksum mismatch: {path}")
    size = struct.unpack_from("<I", raw, 12)[0]
    meta = json.loads(raw[20:20 + size])["extensions"]["VRM"]["meta"]
    if meta["title"] != entry["title"] or meta["licenseName"] != "CC0":
        raise ValueError(f"Unexpected source license or title: {path}")
    before = set(bpy.context.scene.objects)
    if bpy.ops.import_scene.vrm("EXEC_DEFAULT", filepath=str(path)) != {"FINISHED"}:
        raise RuntimeError(f"VRM import did not finish: {path}")
    added = set(bpy.context.scene.objects) - before
    rig, = (obj for obj in added if obj.type == "ARMATURE")
    meshes = [obj for obj in added if obj.type == "MESH"]
    return rig, meshes, added


def human_bones(rig):
    return {h.bone: h.node.bone_name for h in rig.data.vrm_addon_extension.vrm0.humanoid.human_bones
            if h.node.bone_name}


def is_hair(material):
    return "_HAIR" in material.name


def hair_mesh(meshes):
    return next(obj for obj in meshes if all(is_hair(mat) for mat in obj.data.materials))


def head_point(rig, mapping):
    return rig.matrix_world @ rig.data.bones[mapping["head"]].head_local


def face_bounds(meshes):
    obj = next(obj for obj in meshes if obj.data.shape_keys)
    ids = {i for p in obj.data.polygons if "_Face_00_SKIN" in obj.data.materials[p.material_index].name
           for i in p.vertices}
    pts = [obj.matrix_world @ obj.data.vertices[i].co for i in ids]
    return [Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in (min, max)]


def transform_mesh(obj, transform):
    matrix = obj.matrix_world.copy()
    inverse = matrix.inverted()
    if obj.data.shape_keys:
        # Snapshot before writing. Blender's base-coordinate storage can overlap Basis.
        blocks = obj.data.shape_keys.key_blocks
        for block in reversed(list(blocks)):
            for point in block.data:
                point.co = inverse @ transform(matrix @ point.co)
        for vertex, point in zip(obj.data.vertices, blocks[0].data, strict=True):
            vertex.co = point.co
    else:
        for vertex in obj.data.vertices:
            vertex.co = inverse @ transform(matrix @ vertex.co)
    bpy.context.view_layer.objects.active = obj
    if obj.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    obj.data.update()


def swap_hair(rig, meshes, donor_rig, donor_meshes, donor_objects):
    old = hair_mesh(meshes)
    new = hair_mesh(donor_meshes)
    base_head = head_point(rig, human_bones(rig))
    donor_head = head_point(donor_rig, human_bones(donor_rig))
    base_low, base_high = face_bounds(meshes)
    donor_low, donor_high = face_bounds(donor_meshes)
    ratio = (base_high.x - base_low.x) / (donor_high.x - donor_low.x)
    if not .75 <= ratio <= 1.33:
        raise ValueError(f"Incompatible donor face width ratio: {ratio}")
    transform_mesh(new, lambda p: base_head + ratio * (p - donor_head))
    world = new.matrix_world.copy()
    new.parent = rig
    new.matrix_world = world
    for modifier in list(new.modifiers):
        if modifier.type == "ARMATURE":
            new.modifiers.remove(modifier)
    new.vertex_groups.clear()
    group = new.vertex_groups.new(name=human_bones(rig)["head"])
    group.add(list(range(len(new.data.vertices))), 1., "REPLACE")
    new.modifiers.new("Base head skin", "ARMATURE").object = rig
    for obj in donor_objects - {new}:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.objects.remove(old, do_unlink=True)
    return [obj for obj in meshes if obj != old] + [new], ratio


def fit_proportions(rig, meshes, mapping, config, reference_crown):
    points = [obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
    floor = min(v.z for v in points)
    crown = reference_crown
    neck = (rig.matrix_world @ rig.data.bones[mapping["neck"]].head_local).z
    height = config["target_height_m"]
    neck_target = height * (1 - config["head_fraction"])
    head_amount = config["head_width_scale"]

    def remap(p):
        z = p.z
        if z <= neck:
            target_z = neck_target * (z - floor) / (neck - floor)
        else:
            target_z = neck_target + (height - neck_target) * (z - neck) / (crown - neck)
        t = max(0., min(1., (z - neck) / ((crown - neck) * .25)))
        scale = 1. + (head_amount - 1.) * t*t*(3 - 2*t)
        return Vector((p.x * scale, p.y * scale, target_z))

    for obj in meshes:
        transform_mesh(obj, remap)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    world = rig.matrix_world.copy()
    local = world.inverted()
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in rig.data.edit_bones:
        bone.use_connect = False
    for bone in rig.data.edit_bones:
        bone.head = local @ remap(world @ bone.head)
        bone.tail = local @ remap(world @ bone.tail)
    bpy.ops.object.mode_set(mode="OBJECT")
    return {"source_floor": floor, "source_crown": crown, "source_neck": neck, "target_neck": neck_target}


def tint_materials(meshes, config):
    materials = {mat for obj in meshes for mat in obj.data.materials if mat}
    converted = {}
    for mat in sorted(materials, key=lambda item: item.name):
        is_iris = "EyeIris" in mat.name
        if not is_iris and not is_hair(mat):
            continue
        tint = config["iris_tint_linear" if is_iris else "hair_tint_linear"]
        if tint is None:
            continue
        mtoon = mat.vrm_addon_extension.mtoon1
        inputs = (mtoon.pbr_metallic_roughness.base_color_texture.index,
                  mtoon.extensions.vrmc_materials_mtoon.shade_multiply_texture.index)
        for slot in inputs:
            source = slot.source
            if source is None:
                continue
            key = (source.name, is_iris)
            if key not in converted:
                pixels = np.empty(len(source.pixels), dtype=np.float32)
                source.pixels.foreach_get(pixels)
                rgba = pixels.reshape(-1, 4)
                gray = rgba[:, :3] @ np.array([.2126, .7152, .0722])
                # Preserve the donor's gradients and highlights, including alpha.
                low, high = np.quantile(gray[rgba[:, 3] > .5], (.10, .92))
                variation = np.clip((gray - low) / max(.04, high - low), 0, 1)
                values = .28 + .72 * variation
                rgba[:, :3] = values[:, None] * np.array(tint) + .14 * variation[:, None] ** 8
                np.clip(rgba, 0, 1, out=rgba)
                image = bpy.data.images.new(source.name + " recolor", *source.size, alpha=True)
                image.pixels.foreach_set(pixels)
                image.pack()
                converted[key] = image
            slot.source = converted[key]
        mtoon.pbr_metallic_roughness.base_color_factor = (1., 1., 1., 1.)
        mtoon.extensions.vrmc_materials_mtoon.shade_color_factor = (.85, .75, .69)
    return len(converted)


def configure_vrm1(rig, mapping, substitute):
    ext = rig.data.vrm_addon_extension
    ext.spec_version = "1.0"
    vrm = ext.vrm1
    vrm.meta.vrm_name = "Forge modular " + ("C" if substitute else "B")
    vrm.meta.authors.add().value = "pixiv Inc. / VRoid Project"
    vrm.meta.references.add().value = "https://opengameart.org/content/vroid-studio-cc0-models"
    vrm.meta.other_license_url = "https://creativecommons.org/publicdomain/zero/1.0/"
    vrm.meta.allow_redistribution = True
    vrm.meta.modification = "allowModificationRedistribution"
    vrm.meta.commercial_usage = "corporation"
    thumb = {"ThumbProximal": "ThumbMetacarpal", "ThumbIntermediate": "ThumbProximal"}
    for key, target in vrm.humanoid.human_bones.human_bone_name_to_human_bone().items():
        name = key.value
        for side in ("left", "right"):
            for old, new in thumb.items():
                if name == side + new:
                    name = side + old
                    break
        if name in mapping:
            target.node.bone_name = mapping[name]
    for group in ext.vrm0.blend_shape_master.blend_shape_groups:
        name = PRESET_MAP.get(group.preset_name, group.preset_name)
        preset = getattr(vrm.expressions.preset, name, None)
        if preset is None:
            continue
        for source in group.binds:
            bind = preset.morph_target_binds.add()
            bind.node.mesh_object_name = source.mesh.mesh_object_name
            bind.index = source.index
            bind.weight = source.weight
    return vrm


def normalize_mtoon_fallback(path, *, root_skinned_meshes=False):
    """Remove conflicting legacy Unlit flags and optionally lift identity skin children."""
    raw = path.read_bytes()
    length = struct.unpack_from("<I",raw,12)[0]
    gltf = json.loads(raw[20:20+length])
    unlit = "KHR_materials_unlit"
    cleaned = 0
    for material in gltf["materials"]:
        extensions = material.get("extensions", {})
        if "VRMC_materials_mtoon" in extensions and unlit in extensions:
            extensions.pop(unlit)
            cleaned += 1
    rooted = 0
    if root_skinned_meshes and len(gltf["scenes"]) == 1:
        for scene in gltf["scenes"]:
            for root in list(scene["nodes"]):
                wrapper = gltf["nodes"][root]
                if any(key in wrapper for key in ("matrix", "translation", "rotation", "scale", "mesh", "skin")):
                    continue
                indices = wrapper.get("children", [])
                children = [idx for idx in indices if {"mesh", "skin"} <= gltf["nodes"][idx].keys()
                            and not {"matrix", "translation", "rotation", "scale", "children"} &
                            gltf["nodes"][idx].keys()]
                wrapper["children"] = [idx for idx in indices if idx not in children]
                scene["nodes"].extend(children)
                rooted += len(children)
    if not (cleaned or rooted):
        return 0
    used = gltf.get("extensionsUsed", [])
    if unlit in used and all(unlit not in m.get("extensions", {}) for m in gltf["materials"]):
        used.remove(unlit)
        if unlit in gltf.get("extensionsRequired", []):
            gltf["extensionsRequired"].remove(unlit)
    json_chunk = json.dumps(gltf,separators=(",",":"),ensure_ascii=False).encode()
    json_chunk += b" " * (-len(json_chunk)%4)
    tail = raw[20+length:]
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(json_chunk)+len(tail),len(json_chunk),b"JSON")
                     + json_chunk + tail)
    return cleaned


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("addon", "sources", "configuration", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--candidate", choices=("B", "C"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    config = json.loads(args.configuration.read_text())
    candidate = args.candidate or config.get("build_mode")
    if candidate not in ("B", "C"):
        parser.error("Provide a build_mode in the selection or choose --candidate B/C")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(args.addon.resolve()))
    addon = addon_utils.enable("VRM_Addon_for_Blender-release", default_set=True)
    if not addon or tuple(addon.bl_info["version"]) != (4, 10, 5):
        raise RuntimeError("Expected the pinned VRM Add-on 4.10.5")
    rig, meshes, _ = load_asset(args.sources, config["base"])
    mapping = human_bones(rig)
    ratio = None
    reference_crown = max((obj.matrix_world @ v.co).z for obj in meshes for v in obj.data.vertices)
    if candidate == "C":
        donor = load_asset(args.sources, config["hair_part"])
        meshes, ratio = swap_hair(rig, meshes, *donor)
    dims = fit_proportions(rig, meshes, mapping, config, reference_crown)
    textures = tint_materials(meshes, config)
    configure_vrm1(rig, mapping, candidate == "C")
    target = args.output.resolve()
    target.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [rig, *meshes]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    out = target / "stylized-avatar.vrm"
    result = bpy.ops.export_scene.vrm("EXEC_DEFAULT", filepath=str(out),
                                      armature_object_name=rig.name, export_only_selections=True)
    if result != {"FINISHED"} or not out.exists():
        raise RuntimeError(f"VRM 1.0 export failed: {result}")
    removed_unlit = normalize_mtoon_fallback(out) if config.get("normalize_mtoon") else 0
    (target / "stylized-export.json").write_text(json.dumps({"reference_only": True, "modular_review": True}))
    (target / "build-report.json").write_text(json.dumps({
        "candidate": candidate, "seconds": round(perf_counter()-started, 3), "bytes": out.stat().st_size,
        "proportions": dims, "hair_anchor_scale": ratio, "recolored_textures": textures, "removed_conflicting_unlit": removed_unlit,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()

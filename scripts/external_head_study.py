"""Headless Blender study. Run separately from production VRM generation."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import struct
import sys
import time

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base_head_fitting import HeadFit

ANIFORGE_COMMIT = "54b9567ebd703dd4061919ca09693d08a383abd5"
VIVI_SHA256 = "eaf902e041a7a810f1423599ae75682f61184ab6ef0206da9a8ed9caa8ec3a9d"
ANGLES = {"front": 0, "quarter": 45, "side": 90, "rear-quarter": 135, "back": 180}


def world_vertices(obj, materials=None):
    mesh = obj.data
    indices = range(len(mesh.vertices))
    if materials is not None:
        indices = {
            index for polygon in mesh.polygons if materials(mesh.materials[polygon.material_index].name)
            for index in polygon.vertices
        }
    return [obj.matrix_world @ mesh.vertices[i].co for i in indices]


def bounds(points):
    return tuple(tuple(fun(p[i] for p in points) for i in range(3)) for fun in (min, max))


def row(points):
    low, high = bounds(points)
    return (low[2] + high[2]) * 0.5


def apply_fit(obj, fit):
    """Fit both the basis and absolute morph positions in the same coordinates."""
    matrix = obj.matrix_world.copy()
    inverse = matrix.inverted()
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            for point in key.data:
                point.co = inverse @ Vector(fit(matrix @ point.co))
    for vertex in obj.data.vertices:
        vertex.co = inverse @ Vector(fit(matrix @ vertex.co))
    # glTF split normals describe the source shape. Recompute after changing geometry.
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if obj.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    obj.select_set(False)
    obj.data.update()


def mesh_stats(objects):
    totals = Counter()
    parts = {}
    for obj in objects:
        faces = Counter(len(p.vertices) for p in obj.data.polygons)
        stats = {
            "vertices": len(obj.data.vertices),
            "triangles": sum((n - 2) * count for n, count in faces.items()),
            "polygons": sum(faces.values()),
            "quads": faces[4],
            "morphs": len(obj.data.shape_keys.key_blocks) - 1 if obj.data.shape_keys else 0,
            "uv_layers": len(obj.data.uv_layers),
            "weight_groups_used": len({group.group for v in obj.data.vertices for group in v.groups if group.weight > 0}),
        }
        totals.update(stats)
        parts[obj.name] = stats
    return {"totals": dict(totals), "parts": parts}


def face_material_stats(obj):
    result = {}
    for material in obj.data.materials:
        selected = [p for p in obj.data.polygons if obj.data.materials[p.material_index] == material]
        indices = {index for p in selected for index in p.vertices}
        result[material.name] = {
            "vertices": len(indices),
            "triangles": sum(len(p.vertices) - 2 for p in selected),
            "bounds": bounds(world_vertices(obj, lambda name: name == material.name)) if indices else None,
        }
    return result


def topology_attributes(obj):
    mesh = obj.data
    return {
        "faces": [tuple(p.vertices) for p in mesh.polygons],
        "uv_layers": [[tuple(uv.uv) for uv in layer.data] for layer in mesh.uv_layers],
        "weights": [[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
        "keys": [key.name for key in mesh.shape_keys.key_blocks],
    }


def donor_expressions(path):
    with path.open("rb") as stream:
        size = struct.unpack_from("<I", stream.read(20), 12)[0]
        gltf = json.loads(stream.read(size))
    vrm = gltf["extensions"]["VRM"]
    return {group["presetName"]: group["binds"]
            for group in vrm["blendShapeMaster"]["blendShapeGroups"]}


def save_uv(obj, path):
    mesh = obj.data
    uv = mesh.uv_layers.active.data
    skin_faces = [f for f in mesh.polygons if mesh.materials[f.material_index].name.endswith("_SKIN")]
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 650">',
             '<path d="M0 0H650V650H0Z" fill="#152030"/>',
             '<g fill="none" stroke="#94ddd3" stroke-width="0.4">']
    for face in skin_faces:
        points = " ".join(f"{uv[i].uv.x * 640 + 5:.2f},{645 - uv[i].uv.y * 640:.2f}" for i in face.loop_indices)
        lines.append(f'<polygon points="{points}"/>')
    lines.append("</g></svg>")
    path.write_text("\n".join(lines) + "\n")


def render_expression(out, target, camera, objects, face, binds, label):
    keys = face.data.shape_keys.key_blocks
    for bind in binds:
        if bind["mesh"] != 0 or not 0 <= bind["index"] < len(keys) - 1:
            raise ValueError("Unexpected mesh or index in pinned Vivi expression")
        keys[bind["index"] + 1].value = bind["weight"] / 100
    try:
        return render_set(out, "D-expressions", objects, camera, target, {label: 0})
    finally:
        for bind in binds:
            keys[bind["index"] + 1].value = 0


def render_geometry(out, camera, target, heads):
    scene = bpy.context.scene
    clay = bpy.data.materials.new("Head study clay")
    clay.diffuse_color = (0.46, 0.55, 0.65, 1.0)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    for label, head in heads.items():
        surface = bpy.data.objects.new(f"{label} clay", bpy.data.meshes.new(f"{label} clay"))
        scene.collection.objects.link(surface)
        surface.matrix_world = head.matrix_world.copy()
        mesh = bmesh.new()
        mesh.from_mesh(head.data)
        if label == "B-vivi-fit":
            skin = {i for i, mat in enumerate(head.data.materials) if mat.name.endswith("_SKIN")}
            bmesh.ops.delete(mesh, geom=[p for p in mesh.faces if p.material_index not in skin], context="FACES")
        for face in mesh.faces:
            face.material_index = 0
        mesh.to_mesh(surface.data)
        mesh.free()
        surface.data.materials.append(clay)
        render_set(out, label, [surface], camera, target, {"clay-front": 0, "clay-quarter": 45, "clay-side": 90})
        wire = surface.modifiers.new("Topology wire", "WIREFRAME")
        wire.thickness = 0.00055
        render_set(out, label, [surface], camera, target, {"wire-quarter": 45})
        bpy.data.objects.remove(surface, do_unlink=True)


def tint_iris(obj, tint):
    """Change the unlit iris color while keeping the donor alpha and UVs."""
    for mat in obj.data.materials:
        if not mat.use_nodes:
            continue
        if "EyeIris" not in mat.name:
            continue
        tree = mat.node_tree
        color = next(node.inputs["Color"] for node in tree.nodes if node.type == "EMISSION")
        original = color.links[0].from_socket
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.015, 0.008, 0.014, 1)
        ramp.color_ramp.elements[1].position = 0.58
        ramp.color_ramp.elements[1].color = (*tint, 1)
        tree.links.new(original, ramp.inputs[0])
        tree.links.new(ramp.outputs[0], color)


def import_donor(path, out):
    if hashlib.sha256(path.read_bytes()).hexdigest() != VIVI_SHA256:
        raise ValueError("Use the pinned CC0 Vivi.vrm from the documented source")
    # The core glTF importer requires a .glb filename. Use a disposable copy.
    glb = out / "_import_vivi.glb"
    shutil.copyfile(path, glb)
    try:
        bpy.ops.import_scene.gltf(filepath=str(glb))
    finally:
        glb.unlink()
    face = bpy.data.objects["Face"]
    hair = bpy.data.objects["Hair001"]
    # Hair underlay lives in the donor Body mesh. Keep its material islands for B.
    underlay = bpy.data.objects["Body"]
    mesh = bmesh.new()
    mesh.from_mesh(underlay.data)
    hair_materials = {i for i, mat in enumerate(underlay.data.materials) if "HAIR" in mat.name}
    bmesh.ops.delete(mesh, geom=[p for p in mesh.faces if p.material_index not in hair_materials], context="FACES")
    mesh.to_mesh(underlay.data)
    mesh.free()
    underlay.hide_render = True
    return face, hair, underlay


def forge_head():
    meshes = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        groups = {g.name for g in obj.vertex_groups}
        if groups and all(g == "head" or g.startswith("hair_") for g in groups):
            meshes.append(obj)
        obj.hide_render = True
    return meshes


def forge_hair(objects):
    return [obj for obj in objects if any(
        mat.name in {"hair", "underHair", "gold"} or mat.name.startswith(("Atlas gold", "Atlas hair"))
        for mat in obj.data.materials if mat
    )]


def camera_setup(target, scale, size):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 4
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.world = bpy.data.worlds.new("Head study ambient")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.47, 0.47, 0.47, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale
    scene.camera = camera
    for offset, energy in (((-0.58, -0.55, 0.62), 13), ((0.55, 0.36, 0.4), 7)):
        bpy.ops.object.light_add(type="AREA", location=target + Vector(offset))
        light = bpy.context.object
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = 0.55
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
    return camera


def render_set(out, candidate, objects, camera, target, angles=ANGLES):
    start = time.perf_counter()
    destination = out / candidate
    destination.mkdir(exist_ok=True)
    scene = bpy.context.scene
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj not in objects
    for name, degrees in angles.items():
        angle = math.radians(degrees)
        camera.location = target + Vector((math.sin(angle), -math.cos(angle), 0)) * 2
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(destination / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - start, 3)


def correct_aniforge_nose(head, prop):
    """Repair the nose component's unit-length profile from this pinned revision."""
    mesh = bmesh.new()
    mesh.from_mesh(head.data)
    tip = min(mesh.verts, key=lambda vertex: vertex.co.y)
    if tip.co.y >= -3 * prop.head_r:
        mesh.free()
        raise RuntimeError("Pinned AniForge nose has an unexpected depth")
    component = {tip}
    queue = [tip]
    while queue:
        vertex = queue.pop()
        for edge in vertex.link_edges:
            other = edge.other_vert(vertex)
            if other not in component:
                component.add(other)
                queue.append(other)
    if len(component) >= len(mesh.verts) / 4:
        mesh.free()
        raise RuntimeError("Unit correction requires an isolated nose component")
    left = max(vertex.co.y for vertex in component)
    root = sum((v.co for v in component if left - v.co.y < 0.001), Vector())
    root /= sum(left - v.co.y < 0.001 for v in component)
    axis = (tip.co - root).normalized()
    depth = max((v.co - root).dot(axis) for v in component)
    ratio = prop.head_r * 0.12 / depth
    for vertex in component:
        vertex.co += axis * (vertex.co - root).dot(axis) * (ratio - 1.0)
    mesh.to_mesh(head.data)
    mesh.free()
    return {"source_depth_m": depth, "adjusted_depth_m": depth * ratio, "vertices": len(component)}


def aniforge_head(path, config, target_bounds):
    commit = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(
        ["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"], text=True
    ).strip()
    if commit != ANIFORGE_COMMIT or dirty:
        raise ValueError("Use the pinned, clean AniForge source revision")
    sys.path.insert(0, str(path))
    from aniforge.core.params import Params
    from aniforge.gen.body import build_body, compute_proportions
    from aniforge.gen.common import collection_ensure
    from aniforge.gen.hair import build_hair
    from aniforge.gen.head import build_face, build_head
    from aniforge.gen.outfit import build_outfit
    from aniforge.gen.toon import build_materials

    params = Params.from_dict({"char": config})
    materials = build_materials(params)
    collection = collection_ensure("Head study AniForge")
    prop = compute_proportions(params)
    head = build_head(params, prop, collection, materials["AF_Skin"])
    face = build_face(params, prop, collection, materials["AF_Eyes"], materials["AF_Brow"], materials["AF_Mouth"])
    hair, extra = build_hair(params, prop, collection, materials["AF_Hair"], materials["AF_Accent"])
    body = build_body(params, prop, collection, materials["AF_Skin"])
    outfit = build_outfit(params, prop, collection, materials["AF_Cloth"], materials["AF_Accent"])
    meshes = [head, face, hair, *(obj for obj, bone in extra)]
    full_stats = mesh_stats([*meshes, body, outfit])
    full_stats["nose_adapter"] = correct_aniforge_nose(head, prop)
    bpy.context.view_layer.update()
    fit = HeadFit(*bounds(world_vertices(head)), *target_bounds)
    for obj in meshes:
        apply_fit(obj, fit)
    return meshes, commit, full_stats


def save_hybrid_preview(path, meshes, camera, target):
    """Save a standalone Blender head, retaining the original armature dependencies."""
    scene = bpy.context.scene
    keep = {camera, *meshes, *(obj for obj in scene.objects if obj.type == "LIGHT" and not obj.hide_render)}
    pending = list(meshes)
    while pending:
        obj = pending.pop()
        dependencies = [obj.parent, *(m.object for m in obj.modifiers if m.type == "ARMATURE")]
        for dependency in dependencies:
            if dependency is not None and dependency not in keep:
                keep.add(dependency)
                pending.append(dependency)
    for obj in list(scene.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in meshes:
        obj.hide_render = False
        obj.hide_viewport = False
        obj.hide_set(False)
    camera.location = target + Vector((0, -2, 0))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = "//head-preview.png"
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()), compress=True)


def run(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    config = json.loads(args.config.read_text())
    source_objects = forge_head()
    original_hair = forge_hair(source_objects)
    if not original_hair:
        raise ValueError("The baseline lacks the Forge hair materials required by the hybrid variant")
    target_bounds = bounds(world_vertices(bpy.data.objects[config["baseline_skin"]]))
    mouth = [bpy.data.objects[name] for name in config["baseline_mouth"]]
    eyes = [bpy.data.objects[name] for name in config["baseline_eyes"]]
    target_rows = tuple(row([point for obj in objects for point in world_vertices(obj)]) for objects in (mouth, eyes))
    scene_target = Vector((0, 0, (target_bounds[0][2] + target_bounds[1][2]) / 2 + args.scale * 0.085))
    camera = camera_setup(scene_target, args.scale, args.size)
    donor_face, donor_hair, donor_underlay = import_donor(args.donor, out)
    bpy.context.view_layer.update()
    donor_skin = world_vertices(donor_face, lambda name: name.endswith("_SKIN"))
    skin_min, skin_max = bounds(donor_skin)
    iris = world_vertices(donor_face, lambda name: "EyeIris" in name)
    iris_y = sum(p.y for p in iris) / len(iris)
    turn_donor = iris_y > (skin_min[1] + skin_max[1]) / 2
    def orient(point):
        x, y, z = point
        return (-x, -y, z) if turn_donor else (x, y, z)
    donor_bounds = bounds([orient(p) for p in donor_skin])
    donor_rows = (row(world_vertices(donor_face, lambda name: "FaceMouth" in name)), row(iris))
    raw_stats = face_material_stats(donor_face)
    donor_contract = topology_attributes(donor_face)
    fit = HeadFit(*donor_bounds, *target_bounds, donor_rows, target_rows)

    # Keep an unmodified, same-scale reference to isolate the changes introduced by fit.
    reference = []
    for obj in (donor_face, donor_hair, donor_underlay):
        duplicate = obj.copy()
        duplicate.data = obj.data.copy()
        bpy.context.scene.collection.objects.link(duplicate)
        reference.append(duplicate)
    register = HeadFit(*donor_bounds, *target_bounds)
    # Uniform display scale for the donor reference, including its native depth ratio.
    scale = (target_bounds[1][0] - target_bounds[0][0]) / (donor_bounds[1][0] - donor_bounds[0][0])
    def display(point):
        return tuple(b + (v - a) * scale for v, a, b in zip(orient(point), register.source_min, register.target_min))
    for obj in reference:
        apply_fit(obj, display)

    for obj in (donor_face, donor_hair, donor_underlay):
        apply_fit(obj, lambda point: fit(orient(point)))
    fitted_contract = topology_attributes(donor_face)
    if donor_contract != fitted_contract:
        raise RuntimeError("Fit changed donor connectivity, UVs, shape key list or skin weights")
    hybrid = donor_face.copy()
    hybrid.data = donor_face.data.copy()
    bpy.context.scene.collection.objects.link(hybrid)
    for index, mat in enumerate(hybrid.data.materials):
        hybrid.data.materials[index] = mat.copy()
    tint_iris(hybrid, config["hybrid_iris_tint"])
    if args.preview_blend is not None:
        save_hybrid_preview(args.preview_blend, [hybrid, *original_hair], camera, scene_target)
        return

    external, commit, external_totals = aniforge_head(args.aniforge, config["aniforge"], target_bounds)
    candidates = {
        "A-forge": source_objects,
        "B-vivi-fit": [donor_face, donor_hair, donor_underlay],
        "C-aniforge": external,
        "D-hybrid": [hybrid, *original_hair],
        "R-vivi": reference,
    }
    prep = round(time.perf_counter() - start, 3)
    results = {name: mesh_stats(objects) for name, objects in candidates.items()}
    for name, objects in candidates.items():
        results[name]["render_seconds"] = render_set(out, name, objects, camera, scene_target)
    expressions = donor_expressions(args.donor)
    expression_seconds = {
        preset: render_expression(out, scene_target, camera, candidates["D-hybrid"], hybrid, expressions[preset], preset)
        for preset in ("blink", "a")
    }
    save_uv(donor_face, out / "vivi-face-uv.svg")
    render_geometry(out, camera, scene_target, {"A-forge": bpy.data.objects[config["baseline_skin"]],
                                               "B-vivi-fit": donor_face, "C-aniforge": external[0]})
    report = {
        "blender": bpy.app.version_string, "renderer": "EEVEE software OpenGL", "size": args.size, "angles": ANGLES,
        "preparation_seconds": prep, "baseline_bytes": args.baseline_vrm.stat().st_size,
        "donor_sha256": VIVI_SHA256, "donor_bytes": args.donor.stat().st_size, "donor_face_materials": raw_stats,
        "aniforge_commit": commit, "aniforge_unsubdivided_full_character": external_totals,
        "fit": {"donor_bounds": donor_bounds, "target_bounds": target_bounds, "donor_rows": donor_rows,
                "target_rows": target_rows, "rows": ["mouth", "irises"], "depth": "donor prior",
                "turned_donor_180": turn_donor},
        "candidates": results, "donor_attributes_unchanged": True,
        "hybrid_expression_render_seconds": expression_seconds,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "config", "donor"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    for arg in ("aniforge", "baseline-vrm"):
        parser.add_argument(f"--{arg}", type=Path)
    parser.add_argument("--preview-blend", type=Path,
                        help="Save a standalone Blender hybrid head in place of the render suite")
    parser.add_argument("--size", type=int, default=384)
    parser.add_argument("--scale", type=float, default=0.78, help="Shared orthographic height in meters")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.preview_blend is None and (args.aniforge is None or args.baseline_vrm is None):
        parser.error("--aniforge and --baseline-vrm are required for the full comparison")
    if args.preview_blend and args.preview_blend.resolve() == Path(bpy.data.filepath).resolve():
        parser.error("--preview-blend must use a new file path")
    run(args)

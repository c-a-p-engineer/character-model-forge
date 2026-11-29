"""Measure imported mesh topology and save head-plane sections and reference wireframes."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from external_head_study import camera_setup, render_set
from npr_blender_reference import load_reference


def describe(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    faces_at_edge = defaultdict(list)
    for polygon in mesh.polygons:
        for edge in polygon.edge_keys:
            faces_at_edge[tuple(sorted(edge))].append(polygon.normal)
    angles = [math.degrees(normals[0].angle(normals[1], 0))
              for normals in faces_at_edge.values() if len(normals) == 2]
    material_triangles = Counter(mesh.materials[t.material_index].name
                                 for t in mesh.loop_triangles)
    lengths = [polygon.area for polygon in mesh.polygons if polygon.area > 0]
    return {
        "vertices": len(mesh.vertices),
        "triangles": len(mesh.loop_triangles),
        "faces_by_corners": dict(Counter(p.loop_total for p in mesh.polygons)),
        "triangles_by_material": dict(material_triangles),
        "polygon_area_max_to_median": round(max(lengths) / statistics.median(lengths), 2) if lengths else None,
        "median_internal_dihedral_degrees": round(statistics.median(angles), 2) if angles else None,
        "boundary_edges": sum(len(normals) == 1 for normals in faces_at_edge.values()),
        "uv_layers": len(mesh.uv_layers),
        "imported_custom_normals": mesh.has_custom_normals,
        "morphs": len(mesh.shape_keys.key_blocks) - 1 if mesh.shape_keys else 0,
    }


def hair_triangles(objects, kind):
    for obj in objects:
        mesh = obj.data
        material_hair = {i for i, m in enumerate(mesh.materials) if 'hair' in m.name.lower()}
        if kind == "unity":
            selected = obj.name in {"_Fhair", "_Fhair2", "_head"}
        elif kind == "toko":
            selected = obj.name == "toko_head"
        else:
            name = obj.name.lower()
            selected = any(token in name for token in ("hair", "bang", "strand", "lock"))
        if not selected:
            continue
        vertices = [obj.matrix_world @ v.co for v in mesh.vertices]
        for triangle in mesh.loop_triangles:
            if kind == "unity" and obj.name == "_head" and triangle.material_index not in material_hair:
                continue
            yield obj.name, [vertices[i] for i in triangle.vertices]


def slices(triangles):
    points = [v for _, triangle in triangles for v in triangle]
    x_center = (min(v.x for v in points) + max(v.x for v in points)) / 2
    y_center = (min(v.y for v in points) + max(v.y for v in points)) / 2
    width = max(v.x for v in points) - min(v.x for v in points)
    top, bottom = max(v.z for v in points), min(v.z for v in points)
    result = {}
    for level in (.40, .66):
        z = top - (top - bottom) * level
        lines = defaultdict(list)
        for name, triangle in triangles:
            crossing = [a.lerp(b, (z - a.z) / (b.z - a.z))
                        for a, b in zip(triangle, triangle[1:] + triangle[:1])
                        if (a.z <= z < b.z) or (b.z <= z < a.z)]
            if len(crossing) == 2:
                lines[name].append([[round((v.x - x_center) / width, 5),
                                     round((v.y - y_center) / width, 5)] for v in crossing])
        result[str(level)] = lines
    return result


def render_reference(objects, output):
    coordinates = [o.matrix_world @ Vector(p) for o in objects for p in o.bound_box]
    bottom, top = min(p.z for p in coordinates), max(p.z for p in coordinates)
    height = top - bottom
    target = Vector((0, 0, top - .205 * height))
    camera = camera_setup(target, .65 * height, 360)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    settings = scene.display.shading
    settings.light = "STUDIO"
    settings.color_type = "MATERIAL"
    solid = bpy.data.materials.new("Wire study surface")
    solid.diffuse_color = (.62, .67, .75, 1)
    ink = bpy.data.materials.new("Wire study line")
    ink.diffuse_color = (.026, .038, .063, 1)
    angle = 45
    for obj in objects:
        obj.data.materials.clear()
        obj.data.materials.append(solid)
        obj.data.materials.append(ink)
        for polygon in obj.data.polygons:
            polygon.material_index = 0
    render_set(output, "clay", objects, camera, target, {"quarter": angle})
    for obj in objects:
        overlay = obj.modifiers.new("Topology overlay", "WIREFRAME")
        overlay.use_replace = False
        overlay.use_even_offset = False
        overlay.use_boundary = True
        overlay.thickness = .0008 * height / max(abs(a) for a in obj.matrix_world.to_scale())
        overlay.offset = 1
        overlay.material_offset = 1
    render_set(output, "wire", objects, camera, target, {"quarter": angle})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("addon", "source", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("kind", choices=("unity", "toko", "forge"))
    cli.add_argument("--wire", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    load_reference(args.addon, args.source, args.kind != "forge")
    objects = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons)]
    info = {o.name: describe(o) for o in objects}
    hair = list(hair_triangles(objects, args.kind))
    report = {"parts": info, "hair_section_triangles": len(hair), "sections": slices(hair)}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "probe.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.wire:
        render_reference(objects, args.out)


if __name__ == "__main__":
    main()

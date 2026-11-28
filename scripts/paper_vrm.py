"""Export the verified four-head layered PNG rig as VRM 1.0 in Blender."""
import argparse
import json
from math import hypot
from pathlib import Path
import struct
import sys
import tempfile

import addon_utils
import bpy
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig import Renderer, local_png, write_json
import paper_joints as joints

HEIGHT = 1.6
DEPTH_STEP = .00014
ADDON = "VRM_Addon_for_Blender-release"
HAIR_BONES = ("hair_tuft", "hair_tuft_mid", "hair_tuft_tip")
# Native source pixels on the four-head cowlick's centerline, after the root pivot.
HAIR_POINTS = ((502, 47), (548, 30), (602, 53))
HAIR_GRID = (16, 10)
SHIRT_GRID = (48, 56)
GUIDE_SIZE = (433, 650)
SHOULDERS = {"l": (169, 254), "r": (264, 254)}
EXPRESSIONS = ("blink", "happy", "surprised", "aa", "ih", "ou", "ee", "oh")
REQUIRED = {"hips", "spine", "head"} | {
    side + bone for side in ("left", "right")
    for bone in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")
}


def skeleton(renderer, legacy):
    parts = {part["id"]: part for part in renderer.parts}
    pivot = {name: part["pivot"] for name, part in parts.items()}
    width, height = renderer.rig["canvas"]
    source_pivot = pivot.copy()
    shoulders = {}
    for side in "lr":
        if legacy:
            x, y = SHOULDERS[side]
            shoulder = (x * width / GUIDE_SIZE[0], y * height / GUIDE_SIZE[1])
        else:
            shoulder = joints.inferred_shoulder(source_pivot, side)
        shoulders[side] = shoulder
        pivot[f"arm_{side}"] = shoulder
    scale = HEIGHT / height

    def world(point, depth=0):
        return ((point[0] - width / 2) * scale, -depth, (height - point[1]) * scale)

    data = bpy.data.armatures.new("Paper humanoid")
    rig = bpy.data.objects.new("Paper humanoid", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, head, tail, parent=None):
        entry = data.edit_bones.new(name)
        entry.head = world(head)
        entry.tail = world(tail)
        if parent:
            entry.parent = data.edit_bones[parent]

    cx, neck_y = pivot["head"]
    hip_y = round(sum(pivot[f"thigh_{side}"][1] for side in "lr") / 2)
    shoulder_y = round(sum(pivot[f"arm_{side}"][1] for side in "lr") / 2)
    hip, spine = (cx, hip_y), (cx, (hip_y + shoulder_y) / 2)
    chest, neck = (cx, shoulder_y), (cx, (shoulder_y + neck_y) / 2)
    for name, start, end, parent in (
        ("hips", hip, spine, None), ("spine", spine, chest, "hips"),
        ("chest", chest, neck, "spine"), ("neck", neck, pivot["head"], "chest"),
        ("head", pivot["head"], (cx, neck_y - 70), "neck"),
    ):
        bone(name, start, end, parent)

    hair_path = ((pivot["hair_tuft"], *HAIR_POINTS) if legacy
                 else joints.hair_path(renderer, parts["hair_tuft"]))
    for name, start, end, parent in zip(
        HAIR_BONES, hair_path[:-1], hair_path[1:], ("head", *HAIR_BONES[:-1]), strict=True,
    ):
        bone(name, start, end, parent)

    mapping = {"torso": "chest", "head": "head", "hair_tuft": "hair_tuft"}
    for screen, side in (("l", "right"), ("r", "left")):
        arm, elbow, hand, thigh, shin, foot = (pivot[f"{name}_{screen}"]
            for name in ("arm", "forearm", "hand", "thigh", "shin", "foot"))
        hand_end = tuple(a + (a - b) * .3 for a, b in zip(hand, elbow, strict=True))
        for name, suffix, start, end, parent in (
            ("arm", "UpperArm", arm, elbow, "chest"),
            ("forearm", "LowerArm", elbow, hand, side + "UpperArm"),
            ("hand", "Hand", hand, hand_end, side + "LowerArm"),
            ("thigh", "UpperLeg", thigh, shin, "hips"),
            ("shin", "LowerLeg", shin, foot, side + "UpperLeg"),
            ("foot", "Foot", foot, (foot[0], foot[1] + 50), side + "LowerLeg"),
        ):
            bone(side + suffix, start, end, parent)
            mapping[f"{name}_{screen}"] = side + suffix
    bpy.ops.object.mode_set(mode="OBJECT")
    extension = data.vrm_addon_extension
    extension.spec_version = "1.0"
    vrm = extension.vrm1
    vrm.humanoid.initial_automatic_bone_assignment = False
    for name, assignment in vrm.humanoid.human_bones.human_bone_name_to_human_bone().items():
        if name.value in data.bones:
            assignment.node.bone_name = name.value
    vrm.meta.vrm_name = renderer.rig["id"] + " — Paper VRM"
    vrm.meta.version = "0.1"
    vrm.meta.authors.add().value = "Character Model Forge"
    vrm.meta.references.add().value = "https://github.com/c-a-p-engineer/character-model-forge"
    vrm.meta.avatar_permission = "onlySeparatelyLicensedPerson"
    vrm.meta.allow_redistribution = False
    vrm.meta.modification = "allowModification"
    return rig, mapping, world, source_pivot, shoulders, hair_path


def texture_grid(origin, size, divisions):
    x, y = origin
    width, height = size
    cols, rows = divisions
    uvs = [(col / cols, row / rows) for row in range(rows + 1) for col in range(cols + 1)]
    points = [(x + u * width, y + (1-v) * height) for u, v in uvs]
    faces = [(base, base + 1, base + cols + 2, base + cols + 1)
             for row in range(rows) for col in range(cols)
             for base in (row * (cols + 1) + col,)]
    return points, uvs, faces


def hair_influences(point, path):
    # Project onto the guide, then blend the neighboring joints along its arclength.
    lengths = [hypot(x1-x0, y1-y0) for (x0, y0), (x1, y1) in zip(path, path[1:])]
    nearest = (float("inf"), 0)
    cumulative = 0
    for (x0, y0), (x1, y1), length in zip(path[:-1], path[1:], lengths, strict=True):
        dx, dy = x1-x0, y1-y0
        position = ((point[0]-x0)*dx + (point[1]-y0)*dy) / length**2
        t = min(1, max(0, position))
        squared = (point[0]-x0-dx*t)**2 + (point[1]-y0-dy*t)**2
        if squared < nearest[0]:
            nearest = (squared, cumulative + t * length)
        cumulative += length
    distance = nearest[1]
    if distance < lengths[0]:
        weight = distance / lengths[0]
        return ((HAIR_BONES[0], 1-weight), (HAIR_BONES[1], weight))
    weight = min(1, (distance - lengths[0]) / lengths[1])
    return ((HAIR_BONES[1], 1-weight), (HAIR_BONES[2], weight))


def shirt_influences(point, canvas):
    """Blend the fixture's front sleeve fabric into the chest across the seams."""
    x, y = (value * guide / size for value, guide, size in zip(
        point, GUIDE_SIZE, canvas, strict=True,
    ))
    screen_left = x < GUIDE_SIZE[0] / 2
    inward = x if screen_left else GUIDE_SIZE[0] - x

    def ramp(value, low, high):
        t = min(1, max(0, (value - low) / (high - low)))
        return t*t*(3 - 2*t)

    cuff = (1-ramp(inward, 161, 180)) * ramp(y, 240, 274) * (1-ramp(y, 302, 313))
    side = "right" if screen_left else "left"
    return (("chest", 1-cuff), (side + "UpperArm", cuff))


def plane(rig, name, path, origin, depth, bone, world, preset=None, skinning=None, topology=None):
    texture = bpy.data.images.load(str(path), check_existing=True)
    width, height = texture.size
    x, y = origin
    if topology:
        points, uvs, faces, vertex_weights = topology
    elif skinning:
        divisions, weights_for_point = skinning
        points, uvs, faces = texture_grid(origin, texture.size, divisions)
    else:
        points = [(x, y+height), (x+width, y+height), (x+width, y), (x, y)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        faces = [(0, 1, 2, 3)]
    data = bpy.data.meshes.new(name)
    visible = [world(point, depth) for point in points]
    if preset:
        center = world((x + width / 2, y + height / 2), 0)
        vertices = [tuple(a + (b - a) * .001 for a, b in zip(center, point, strict=True))
                    for point in visible]
    else:
        vertices = visible
    data.from_pydata(vertices, [], faces)
    uv = data.uv_layers.new()
    for loop in data.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = rig
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = texture
    tex.extension = "EXTEND"
    shader = nodes.get("Principled BSDF")
    mat.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Alpha"], shader.inputs["Alpha"])
    data.materials.append(mat)
    if skinning or topology:
        groups = {}
        weights = vertex_weights if topology else (weights_for_point(point) for point in points)
        for index, influences in enumerate(weights):
            for joint, weight in influences:
                if weight > 0:
                    if joint not in groups:
                        groups[joint] = obj.vertex_groups.new(name=joint)
                    groups[joint].add([index], weight, "REPLACE")
    else:
        obj.vertex_groups.new(name=bone).add([0, 1, 2, 3], 1, "REPLACE")
    modifier = obj.modifiers.new("Paper skin", "ARMATURE")
    modifier.object = rig

    if preset:
        obj.shape_key_add(name="Basis")
        shape = obj.shape_key_add(name=preset)
        for vertex, point in zip(shape.data, visible, strict=True):
            vertex.co = point
        expression = getattr(rig.data.vrm_addon_extension.vrm1.expressions.preset, preset)
        expression.is_binary = True
        if preset in ("happy", "surprised"):
            expression.override_mouth = "block"
        binding = expression.morph_target_binds.add()
        binding.node.mesh_object_name = obj.name
        binding.index = shape.name
        binding.weight = 1


def expression_art(renderer, reference, temp, rig, world):
    overlays = renderer.rig["face"]["overlays"]
    blink = overlays["blink"]
    plane(rig, "face-blink", local_png(renderer.root, blink["file"]), blink["origin"],
          .0101, "head", world, "blink")
    mouth = overlays["mouth"]
    tile = renderer.tiles[mouth["file"]]
    width, height = tile.size
    x, y = mouth["origin"]
    color = reference.getpixel((x + width // 2, y - 5))[:3]
    shapes = {"happy": (34, 13), "surprised": (22, 26), "aa": (28, 22),
              "ih": (29, 8), "ou": (12, 14), "ee": (28, 14), "oh": (17, 22)}
    for index, (preset, (w, h)) in enumerate(shapes.items()):
        patch = Image.new("RGB", (106, 80), color)
        draw = ImageDraw.Draw(patch)
        cx, cy = 53, 40
        if preset == "happy":
            draw.polygon([(cx-w,cy-h),(cx,cy-3),(cx+w,cy-h),(cx+w-5,cy+2),
                          (cx+12,cy+h),(cx-11,cy+h),(cx-w+6,cy+3)], fill="#49242a")
            draw.polygon([(cx-w+8,cy-h+5),(cx,cy+1),(cx+w-8,cy-h+5),
                          (cx+w-12,cy+2),(cx,cy+5),(cx-w+12,cy+2)], fill="#fff3e8")
        else:
            draw.ellipse((cx-w,cy-h,cx+w,cy+h), fill="#49242a")
            if preset in ("ih", "ee"):
                draw.rounded_rectangle((cx-w+5,cy-h+3,cx+w-5,cy+1), radius=3, fill="#fff3e8")
            else:
                draw.ellipse((cx-w*.55,cy,cx+w*.55,cy+h-3), fill="#da777c")
        patch = patch.resize(tile.size, Image.Resampling.LANCZOS)
        patch.putalpha(tile.getchannel("A"))
        path = temp / f"face-{preset}.png"
        patch.save(path)
        plane(rig, f"face-{preset}", path, mouth["origin"], .0102 + index*.00004,
              "head", world, preset)


def finish_glb(raw, final, shading='unlit', profile='paper'):
    """Make alpha handling and source colors independent of viewer lighting."""
    buffer = raw.read_bytes()
    magic, version, size, json_size, chunk = struct.unpack_from("<4sIII4s", buffer)
    if (magic, version, size, chunk) != (b"glTF", 2, len(buffer), b"JSON"):
        raise ValueError("Unexpected GLB structure")
    gltf = json.loads(buffer[20:20 + json_size])
    vrm = gltf["extensions"]["VRMC_vrm"]
    bones = vrm["humanoid"]["humanBones"]
    if vrm["specVersion"] != "1.0" or not REQUIRED <= bones.keys():
        raise ValueError("Export did not contain the required VRM 1.0 humanoid mapping")
    presets = vrm["expressions"]["preset"]
    for name in EXPRESSIONS:
        binds = presets.get(name, {}).get("morphTargetBinds", [])
        if len(binds) != 1:
            raise ValueError(f"Missing expression binding: {name}")
        bind = binds[0]
        primitive, = gltf["meshes"][gltf["nodes"][bind["node"]]["mesh"]]["primitives"]
        if "POSITION" not in primitive["targets"][bind["index"]]:
            raise ValueError(f"Expression has no position morph target: {name}")
    for node in gltf["nodes"]:
        if "mesh" not in node:
            continue
        skin = gltf["skins"][node["skin"]]
        if not skin["joints"]:
            raise ValueError("Paper plane is missing skin joints")
        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
            if not {"JOINTS_0", "WEIGHTS_0"} <= primitive["attributes"].keys():
                raise ValueError("Paper plane lacks joint and weight accessors")
    for material in gltf["materials"]:
        if "baseColorTexture" not in material["pbrMetallicRoughness"]:
            raise ValueError("Paper material lacks a texture")
        material.setdefault("extensions", {})["KHR_materials_unlit"] = {}
        material.update(alphaMode="MASK", alphaCutoff=.42,
                        doubleSided=profile == "paper" and not material.get("name", "").startswith("face-"))
        if material.get("name","").startswith("relief-"):
            material.update(alphaMode="OPAQUE",doubleSided=False)
            material.pop("alphaCutoff",None)
            if shading == "mtoon":
                extensions = material["extensions"]
                extensions.pop("KHR_materials_unlit")
                extensions["VRMC_materials_mtoon"] = {
                    "specVersion":"1.0","transparentWithZWrite":False,"renderQueueOffsetNumber":0,
                    "shadeColorFactor":[.66,.64,.71],"shadingShiftFactor":-.12,
                    "shadingToonyFactor":.82,"giEqualizationFactor":.9,
                    "shadeMultiplyTexture":material["pbrMetallicRoughness"]["baseColorTexture"].copy(),
                    "outlineWidthMode":"worldCoordinates",
                    "outlineWidthFactor":.0008 if material["name"]=="relief-torso" else .00035,
                    "outlineColorFactor":[.16,.12,.15],"outlineLightingMixFactor":.2,
                }
                if "VRMC_materials_mtoon" not in gltf["extensionsUsed"]:
                    gltf["extensionsUsed"].append("VRMC_materials_mtoon")

    # Alpha tiles use their full UV rectangle. Repeat sampling can pull opaque
    # pixels from the opposite edge into a transparent row.
    for sampler in gltf["samplers"]:
        sampler.update(wrapS=33071, wrapT=33071)  # glTF CLAMP_TO_EDGE
    if "KHR_materials_unlit" not in gltf["extensionsUsed"]:
        gltf["extensionsUsed"].append("KHR_materials_unlit")
    payload = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode()
    payload += b" " * (-len(payload) % 4)
    remaining = buffer[20 + json_size:]
    final.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20 + len(payload) + len(remaining),
                                  len(payload), b"JSON") + payload + remaining)
    return len(gltf["meshes"]), sorted(bones)


def continuous_surfaces(renderer, reference, temp, rig, world, mapping, pivot, shoulders, hair_path,
                        relief_builder=None):
    def surface(name, ids, depth, topology, hidden_root=None):
        image, origin = joints.composite(renderer, ids, reference, hidden_root)
        path = temp / (name + ".png")
        image.save(path)
        mesh = topology(image, origin)
        plane(rig, name, path, origin, depth, None, world, topology=mesh)
        if relief_builder:
            head_limit = pivot["head"][1]-origin[1] if name == "torso" else None
            relief_builder(rig,name,image,origin,mesh,depth,world,temp,head_limit)

    surface("torso", ("torso","head"), DEPTH_STEP*40,
            lambda image, origin: joints.trunk_mesh(image, origin, pivot, shoulders, head_detail=relief_builder is not None))
    names = {"head":"torso", "torso":"torso"}
    for side in "lr":
        for family, parts, depth in (("arm", ("arm","forearm","hand"), 25),
                                     ("leg", ("thigh","shin","foot"), 10)):
            ids = tuple(part+"_"+side for part in parts)
            root = shoulders[side] if family == "arm" else pivot["torso"]
            path = (pivot[ids[0]], pivot[ids[1]], pivot[ids[2]])
            bones = tuple(mapping[name] for name in ids)
            name = family + "-skin-" + side
            surface(name, ids, DEPTH_STEP * depth,
                    lambda image, origin: joints.limb_mesh(image, origin, path, bones), root)
            names.update({id_: name for id_ in ids})
    tuft = next(part for part in renderer.parts if part["id"] == "hair_tuft")
    plane(rig, "hair_tuft", local_png(renderer.root, tuft["file"]), tuft["origin"],
          DEPTH_STEP*tuft["z"], "hair_tuft", world,
          skinning=(HAIR_GRID, lambda point: hair_influences(point, hair_path)))
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "addon_dir", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--profile",choices=("paper","hybrid"),default="paper")
    parser.add_argument("--shading",choices=("unlit","mtoon"),default="unlit")
    parser.add_argument("--metadata",type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.profile == "hybrid" and args.legacy:
        parser.error("The legacy generator is only available on the paper profile")
    if args.shading == "mtoon" and args.profile != "hybrid":
        parser.error("MToon backing requires the hybrid profile")
    output = args.output.resolve()
    renderer = Renderer(args.model.resolve())
    if args.legacy and renderer.rig["id"] != "blonde-red-eyes-4heads":
        raise ValueError("The legacy renderer is restricted to its original fixture")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(args.addon_dir.resolve()))
    addon = addon_utils.enable(ADDON, default_set=True)
    if bpy.app.version != (4, 3, 2) or not addon or tuple(addon.bl_info["version"]) != (4, 10, 5):
        raise RuntimeError("Expected Blender 4.3.2 and VRM Add-on 4.10.5")
    rig, mapping, world, pivot, shoulders, hair_path = skeleton(renderer, args.legacy)
    meta = rig.data.vrm_addon_extension.vrm1.meta
    if args.profile == "hybrid":
        meta.vrm_name = renderer.rig["id"]+" — Hybrid VRM"
    if args.metadata:
        entries = json.loads(args.metadata.read_text())
        allowed = {"avatar_permission","allow_redistribution","modification","other_license_url",
                   "commercial_usage","credit_notation","copyright_information"}
        if not isinstance(entries,dict) or entries.keys()-allowed:
            raise ValueError("Metadata fields must be chosen from: "+", ".join(sorted(allowed)))
        for key,value in entries.items():
            setattr(meta,key,value)
    relief = {}
    attach = None
    if args.profile == "hybrid":
        from hybrid_vrm import attach_relief

        def attach(rig,name,*parameters):
            relief[name] = attach_relief(rig,name,*parameters)

    reference, _ = renderer.render({})
    reference.save(output / "reference.png")
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        merged = None
        if not args.legacy:
            merged = continuous_surfaces(renderer, reference, temp, rig, world, mapping, pivot, shoulders, hair_path, attach)
        else:
            for part in renderer.parts:
                name = part["id"]
                cap = part.get("underpaint")
                if cap:
                    art = renderer.tiles[cap["file"]].copy()
                    x, y = cap["origin"]
                    mask = reference.getchannel("A").crop((x, y, x + art.width, y + art.height))
                    art.putalpha(ImageChops.multiply(art.getchannel("A"), mask))
                    path = temp / f"cap-{name}.png"
                    art.save(path)
                    # The sleeve and exposed arm now share the moved shoulder joint.
                    # The cuff bridge must move with them.
                    owner = name if name in ("arm_l", "arm_r") else part["parent"]
                    plane(rig, f"cap-{name}", path, cap["origin"], DEPTH_STEP * part["z"] / 8,
                          mapping[owner], world)
                skinning = None
                if name == "hair_tuft":
                    hair_path = (part["pivot"], *HAIR_POINTS)
                    skinning = (HAIR_GRID, lambda point: hair_influences(point, hair_path))
                elif name == "torso":
                    skinning = (SHIRT_GRID, lambda point: shirt_influences(point, renderer.rig["canvas"]))
                plane(rig, name, local_png(renderer.root, part["file"]), part["origin"],
                      DEPTH_STEP * part["z"], mapping[name], world, skinning=skinning)
        expression_art(renderer, reference, temp, rig, world)
        for obj in bpy.context.scene.objects:
            obj.select_set(obj == rig or obj.parent == rig)
        raw = temp / "raw.vrm"
        result = bpy.ops.export_scene.vrm("EXEC_DEFAULT", filepath=str(raw),
                                          armature_object_name=rig.name, export_only_selections=True)
        if result != {"FINISHED"} or not raw.is_file():
            raise RuntimeError(f"VRM export failed: {result}")
        meshes, bones = finish_glb(raw, output / "paper-avatar.vrm", args.shading, args.profile)
    reference_joints = {bone.name: [bone.head_local.x, bone.head_local.z, -bone.head_local.y]
                        for bone in rig.data.bones}
    def probe(point):
        x, y, z = world(point)
        return [x, z, -y]

    cuff_probes = ({side: probe(joints.mix(shoulders[screen], pivot["arm_"+screen], .85))
                    for screen, side in (("l","right"),("r","left"))} if merged else
                   {side: probe([value * size / guide for value,size,guide in zip(
                       point, renderer.rig["canvas"], GUIDE_SIZE, strict=True)])
                    for side,point in (("right",(152,289)),("left",(281,289)))})
    cuff_probes["chest"] = probe((pivot["head"][0], (pivot["head"][1]+pivot["torso"][1]) / 2))
    sample_sites = {name: probe(point) for name,point in pivot.items()}
    head_part = next(part for part in renderer.parts if part["id"] == "head")
    head_top = head_part["origin"][1]
    head_x, head_y = pivot["head"]
    sample_sites["head"] = probe((head_x, head_top + (head_y-head_top)*(.25 if relief else .4)))
    sample_sites["torso"] = cuff_probes["chest"]
    for side in "lr":
        sample_sites["hand_"+side] = probe(joints.mix(pivot["forearm_"+side],pivot["hand_"+side],1.35))
        x, y = pivot["foot_"+side]
        sample_sites["foot_"+side] = probe((x,y+abs(y-pivot["shin_"+side][1])*.25))

    write_json(output / "export.json", {
        "blender": bpy.app.version_string, "vrm_addon": "4.10.5", "vrm_version": "1.0",
        "source": renderer.rig["source"], "humanoid_bones": bones, "skinned_meshes": meshes,
        "height_of_source_canvas_m": HEIGHT, "depth_step_m": DEPTH_STEP,
        "rest_pose": "VRM Add-on normalized rest pose", "alpha_cutoff": .42,
        "reference_joints": reference_joints, "expression_presets": EXPRESSIONS,
        "hair_bones": HAIR_BONES, "hair_grid": HAIR_GRID,
        "texture_wrap": "CLAMP_TO_EDGE",
        "shirt_grid": SHIRT_GRID,
        "shirt_probes": cuff_probes,
        "merged_surfaces": merged, "sample_sites": sample_sites,
        "source_canvas_px": renderer.rig["canvas"],
        "profile":args.profile, "backing_shading":args.shading, "relief":relief,
    })


if __name__ == "__main__":
    main()

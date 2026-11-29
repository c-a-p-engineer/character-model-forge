"""Compare art-first variants and check the preserved face and rig from the modular base."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from forge import contact_sheet
from hybrid_review import read_glb, structure


def mesh_at(asset, name):
    node, = [node for node in asset["nodes"] if node.get("name") == name and "mesh" in node]
    return asset["meshes"][node["mesh"]]


def accessor_values(asset, binary, index):
    accessor = asset["accessors"][index]
    view = asset["bufferViews"][accessor["bufferView"]]
    elements = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[accessor["type"]]
    dtype = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[accessor["componentType"]])
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    return np.ndarray((accessor["count"], elements), dtype=dtype, buffer=binary, offset=offset,
                      strides=(view.get("byteStride", elements * dtype.itemsize), dtype.itemsize))


def surface_changes(a, a_data, b, b_data, name):
    """Compare indexed corners. Export may split coincident vertices."""
    changes = {key: 0. for key in ("POSITION", "TEXCOORD_0", "NORMAL")}
    a_parts, b_parts = (mesh_at(doc, name)["primitives"] for doc in (a, b))
    for first, second in zip(a_parts, b_parts, strict=True):
        if a["materials"][first["material"]]["name"] != b["materials"][second["material"]]["name"]:
            raise ValueError(f"Material order changed on {name}")
        a_index = accessor_values(a, a_data, first["indices"]).ravel()
        b_index = accessor_values(b, b_data, second["indices"]).ravel()
        for key in changes:
            previous = accessor_values(a, a_data, first["attributes"][key])[a_index]
            current = accessor_values(b, b_data, second["attributes"][key])[b_index]
            if previous.shape != current.shape:
                raise ValueError(f"Indexed geometry changed on {name}")
            changes[key] = max(changes[key], float(np.abs(previous - current).max()))
    return changes


def verify_candidate(base, candidate):
    a, before = read_glb(base)
    b, after = read_glb(candidate)

    def skeleton(doc):
        return {key: doc["nodes"][value["node"]]["name"] for key, value in
                doc["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].items()}

    def morphs(doc):
        return [len(p.get("targets", [])) for p in mesh_at(doc, "Face")["primitives"]]

    def active_bindings(doc):
        preset = doc["extensions"]["VRMC_vrm"]["expressions"]["preset"]
        return {key: [(doc["nodes"][bind["node"]]["name"], bind["index"], bind["weight"])
                      for bind in expression["morphTargetBinds"]]
                for key, expression in preset.items() if expression.get("morphTargetBinds")}

    result = {
        "same_humanoid_node_names": skeleton(a) == skeleton(b),
        "same_active_expression_bindings": active_bindings(a) == active_bindings(b),
        "same_face_morph_counts": morphs(a) == morphs(b),
        "face_corner_max_delta": surface_changes(a, before, b, after, "Face"),
        "hair_corner_max_delta": surface_changes(a, before, b, after, "Hair001"),
    }
    if not all(result[key] for key in ("same_humanoid_node_names", "same_active_expression_bindings",
                                      "same_face_morph_counts")):
        raise ValueError(f"Rig or expression regression: {result}")
    for key in ("face_corner_max_delta", "hair_corner_max_delta"):
        changes = result[key]
        if changes["POSITION"] > 1e-5 or changes["TEXCOORD_0"] > 1e-6:
            raise ValueError(f"Donor face or hair coordinates changed: {result}")
    return result


def counts(path):
    asset, _ = read_glb(path)
    data = {}
    for node in asset["nodes"]:
        if "mesh" in node:
            mesh = asset["meshes"][node["mesh"]]
            data[node["name"]] = sum(asset["accessors"][q["indices"]]["count"] // 3 for q in mesh["primitives"])
    return data


def image(path):
    with Image.open(path) as source:
        return source.convert("RGBA")


def main(args):
    args.out.mkdir(parents=True, exist_ok=True)
    root = args.root
    fixture = json.loads(args.views.read_text())
    originals = [(f"Original | {name}", image(args.views.parent / spec["image"]))
                 for name, spec in fixture.items()]
    contact_sheet(originals, args.out / "original-turnaround.png", columns=3, cell_size=(220, 385))
    names = ("Vivi", "G", "K", args.candidate)
    for photo, angles, size in (
        ("full-body", ("full", "wideQuarter", "side", "wideRearQuarter", "rear"), (218, 285)),
        ("head", ("head", "quarter", "profile", "rearHead"), (237, 254)),
        ("surface", ("wideClay", "wideUnlit", "wideQuarter", "wideWire"), (220, 272)),
    ):
        contact_sheet([(f"{name} | {frame}", image(root / name / f"{frame}.png"))
                       for name in names for frame in angles], args.out / f"{photo}.png",
                      columns=len(angles), cell_size=size)
    contact_sheet([("Original front", originals[0][1]), *[(name, image(root / name / "full.png"))
                                                          for name in names]],
                  args.out / "front-with-art.png", columns=5, cell_size=(226, 345))
    if args.candidate != "M":
        frames = ("full", "wideQuarter", "side", "rear")
        contact_sheet([(f"{name} | {frame}", image(root / name / f"{frame}.png"))
                       for name in ("M", args.candidate) for frame in frames],
                      args.out / "wardrobe-iteration.png", columns=4, cell_size=(235, 285))
    pose_folder = root / f"{args.candidate}-poses"
    poses = ("pose", "armsUp", "happy", "blink", "mouth", "blinkTalk")
    contact_sheet([(pose, image(pose_folder / f"{pose}.png")) for pose in poses],
                  args.out / "poses.png", columns=3, cell_size=(240, 280))

    base = root / "K/stylized-avatar.vrm"
    data = {}
    for name in ("G", "K", "M", args.candidate):
        folder = root / name
        path = folder / "stylized-avatar.vrm"
        data[name] = {**structure(path), "triangle_counts": counts(path)}
        build = folder / "build-report.json"
        if build.is_file():
            data[name]["build"] = json.loads(build.read_text())
        validator = folder / "gltf-validator.json"
        if validator.is_file():
            data[name]["validator"] = json.loads(validator.read_text())["issues"]
    data["verification"] = verify_candidate(base, root / args.candidate / "stylized-avatar.vrm")
    (args.out / "metrics.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "views", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--candidate", default="M3")
    main(cli.parse_args())

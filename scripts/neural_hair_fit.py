"""Fit an existing VRM hair shell to registered side art and a bounded 3D depth prior."""
import argparse
import json
from pathlib import Path
import struct

import numpy as np

from hybrid_review import read_glb


def vectors(asset, payload, index):
    accessor = asset["accessors"][index]
    view = asset["bufferViews"][accessor["bufferView"]]
    if (accessor["type"], accessor["componentType"], view["buffer"]) != ("VEC3", 5126, 0) or "sparse" in accessor:
        raise ValueError("Expected a non-sparse float VEC3 in the GLB buffer")
    step = view.get("byteStride", 12)
    offset = accessor.get("byteOffset", 0)
    count = accessor["count"]
    if step < 12 or count < 1 or offset + (count - 1) * step + 12 > view["byteLength"]:
        raise ValueError("Invalid accessor layout")
    return np.ndarray((count, 3), dtype="<f4", buffer=payload,
                      offset=view.get("byteOffset", 0) + offset, strides=(step, 4))


def falloff_fit(points, normals, anchor, displacement):
    rear = float(points[:, 2].min())
    span = anchor - rear
    if span <= 0 or abs(displacement) >= 2 * span / 3:
        raise ValueError("Depth displacement must preserve the orientation of the shell")
    fraction = np.clip((anchor - points[:, 2]) / span, 0, 1)
    points[:, 2] += displacement * fraction**2 * (3 - 2 * fraction)
    derivative = 1 - (displacement / span) * 6 * fraction * (1 - fraction)
    normals[:, 2] /= derivative
    normals /= np.linalg.norm(normals, axis=1)[:, None]


def write_glb(path, asset, payload):
    data = json.dumps(asset, separators=(",", ":"), ensure_ascii=False).encode()
    data += b" " * (-len(data) % 4)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, len(data) + len(payload) + 28,
                                 len(data), b"JSON") + data
                     + struct.pack("<I4s", len(payload), b"BIN\0") + payload)


def run(args):
    asset, original = read_glb(args.base)
    payload = bytearray(original)
    cap_index, = (i for i, mesh in enumerate(asset["meshes"]) if mesh["name"] == args.shell)
    mesh = asset["meshes"][cap_index]
    primitive, = mesh["primitives"]
    attributes = primitive["attributes"]
    if primitive.get("targets") or "TANGENT" in attributes:
        raise ValueError("The supported shell must have no morphs or tangent stream")
    node, = (node for node in asset["nodes"] if node.get("mesh") == cap_index)
    if {"translation", "rotation", "matrix", "scale"} & node.keys():
        raise ValueError("The supported shell must use the avatar rest coordinates")
    position, normal = (attributes[name] for name in ("POSITION", "NORMAL"))
    for index in (position, normal):
        view = asset["accessors"][index]["bufferView"]
        if sum(spec.get("bufferView") == view for spec in asset["accessors"]) != 1:
            raise ValueError("Selected shell accessor shares its buffer view")
        if sum(index in p["attributes"].values() for mesh in asset["meshes"]
               for p in mesh["primitives"]) != 1:
            raise ValueError("Selected shell accessor is shared")
    points = vectors(asset, payload, position)
    normals = vectors(asset, payload, normal)
    position_specs = [asset["accessors"][p["attributes"]["POSITION"]]
                      for mesh in asset["meshes"] for p in mesh["primitives"]]
    avatar_height = max(a["max"][1] for a in position_specs) - min(a["min"][1] for a in position_specs)
    hair_indices = {p["attributes"]["POSITION"] for mesh in asset["meshes"]
                    if any(token in mesh["name"].casefold() for token in args.hair_token)
                    for p in mesh["primitives"]}
    if position not in hair_indices:
        raise ValueError("Hair extent measurement must include the fitted shell")
    front_z = max(asset["accessors"][i]["max"][2] for i in hair_indices)
    rear_z = float(points[:, 2].min())

    refs = json.loads(args.parts.read_text())
    side_hair = refs["side"]["parts"][args.part]
    front_hair = refs["front"]["parts"][args.part]
    side_min, _, side_max, _ = side_hair["source_foreground_xyxy"]
    if refs["side"]["facing"] == "right":
        art_rear = (side_min - refs["side"]["depth_axis_x"]) / refs["side"]["height_px"] * avatar_height
    else:
        art_rear = (refs["side"]["depth_axis_x"] - side_max) / refs["side"]["height_px"] * avatar_height
    art_height = front_hair["foreground_ratio_to_body_height"][1] * avatar_height
    prior = json.loads(args.inference.read_text())["gltf_extents_xyz"]
    prior_rear = front_z - prior[2] / prior[1] * art_height
    # The drawing owns the alignment. The neural estimate can only nudge its target.
    allowed = 0.02 * avatar_height
    accepted = abs(prior_rear - art_rear) <= allowed
    target = art_rear if args.art_only or not accepted else 0.75 * art_rear + 0.25 * prior_rear
    displacement = float(np.clip(target - rear_z, -allowed, allowed))
    falloff_fit(points, normals, args.anchor_depth, displacement)
    position_spec = asset["accessors"][position]
    position_spec["min"] = points.min(axis=0).tolist()
    position_spec["max"] = points.max(axis=0).tolist()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_glb(args.out, asset, payload)
    report = {"mesh": args.shell, "anchor_z_m": args.anchor_depth, "avatar_height_m": avatar_height,
              "front_reference_hair_width_m": front_hair["foreground_ratio_to_body_height"][0] * avatar_height,
              "front_reference_hair_height_m": art_height, "baseline_rear_z_m": rear_z,
              "side_art_rear_z_m": art_rear, "neural_prior_rear_z_m": prior_rear,
              "neural_prior_accepted": bool(accepted and not args.art_only), "agreement_tolerance_m": allowed,
              "applied_depth_move_m": displacement, "fitted_rear_z_m": float(points[:, 2].min()),
              "changed_accessors": [position, normal], "vertices": len(points)}
    args.out.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "parts", "inference", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--shell", required=True)
    cli.add_argument("--part", default="hair")
    cli.add_argument("--hair-token", required=True, nargs="+", help="Lower-case names for measuring front extent")
    cli.add_argument("--anchor-depth", type=float, default=0.0)
    cli.add_argument("--art-only", action="store_true")
    run(cli.parse_args())

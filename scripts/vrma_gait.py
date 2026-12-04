"""Author a periodic, in-place VRM Animation using two-bone foot IK (metres, Y up, +Z forward).
A supplied VRM calibrates the source skeleton in its neutral pose. No source art is copied.
"""

import argparse
import json
import math
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

PARENTS = {
    "hips": None,
    "spine": "hips",
    "chest": "spine",
    "neck": "chest",
    "head": "neck",
}
for side in ("left", "right"):
    for end, start in [
        ("Shoulder", "chest"),
        ("UpperArm", "Shoulder"),
        ("LowerArm", "UpperArm"),
        ("Hand", "LowerArm"),
        ("UpperLeg", "hips"),
        ("LowerLeg", "UpperLeg"),
        ("Foot", "LowerLeg"),
    ]:
        PARENTS[side + end] = start if start in ("hips", "chest") else side + start


def skeleton(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])
    positions = {}

    def visit(index, parent):
        node = doc["nodes"][index]
        local = np.eye(4)
        local[:3, :3] = R.from_quat(
            node.get("rotation", [0, 0, 0, 1])
        ).as_matrix() @ np.diag(node.get("scale", [1] * 3))
        local[:3, 3] = node.get("translation", [0] * 3)
        world = parent @ np.array(node.get("matrix", local.T.ravel())).reshape(4, 4).T
        positions[index] = world[:3, 3]
        for child in node.get("children", []):
            visit(child, world)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(root, np.eye(4))
    bones = doc["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]
    rest = {k: positions[bones[k]["node"]] for k in PARENTS if k in bones}
    # Optional source torso nodes can be reconstructed from mandatory landmarks.
    for name, start, end, mix in [
        ("chest", "spine", "head", 0.45),
        ("neck", "chest", "head", 0.78),
        ("leftShoulder", "chest", "leftUpperArm", 0.4),
        ("rightShoulder", "chest", "rightUpperArm", 0.4),
    ]:
        if name not in rest:
            rest[name] = rest[start] * (1 - mix) + rest[end] * mix
    return rest


def unit(v):
    length = np.linalg.norm(v)
    if not np.isfinite(length) or length < 1e-10:
        raise ValueError("Cannot solve a zero-length or non-finite limb axis")
    return v / length


def align(a, b):
    a, b = unit(a), unit(b)
    q = np.r_[np.cross(a, b), 1 + np.dot(a, b)]
    if np.linalg.norm(q) < 1e-8:
        raise ValueError("Antiparallel limb axes")
    return R.from_quat(q)


def solve_leg(upper, lower, end):
    # Positive-Z knee pole; the distance is bounded to keep a solution near full extension.
    l1, l2 = np.linalg.norm(upper), np.linalg.norm(lower)
    length = np.clip(np.linalg.norm(end), abs(l1 - l2) + 1e-6, l1 + l2 - 1e-6)
    axis = unit(end)
    pole = unit(np.array([0, 0, 1]) - axis * axis[2])
    proj = (l1 * l1 - l2 * l2 + length * length) / (2 * length)
    knee = axis * proj + pole * math.sqrt(max(0, l1 * l1 - proj * proj))
    thigh = align(upper, knee)
    shin = align(lower, thigh.inv().apply(axis * length - knee))
    return thigh, shin


def build(rest, kind, output):
    run = kind == "run"
    period = 0.76 if run else 1.12
    stance = 0.38 if run else 0.60
    leg = sum(
        np.linalg.norm(rest["left" + e] - rest["left" + s])
        for s, e in [("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot")]
    )
    speed = leg * (2.45 if run else 1.12)
    times = np.linspace(0, period, 97)
    tracks = {}

    def record(bone, path, value):
        tracks.setdefault((bone, path), []).append(value)

    for time in times:
        phase = time / period
        a = phase * math.tau
        hip = rest["hips"] + leg * np.array(
            [
                0.022 * math.cos(a - math.pi * stance),
                (-0.115 if run else -0.082)
                - (0.036 if run else 0.021) * math.cos(2 * a - (1 if run else 1.6)),
                0,
            ]
        )
        pelvis = R.from_euler("yz", [0.052 * math.cos(a), 0.022 * math.sin(a)])
        record("hips", "translation", hip)
        record("hips", "rotation", pelvis.as_quat())
        for bone, axes, ang in [
            ("spine", "xy", [(0.16 if run else 0.055), -0.07 * math.cos(a)]),
            ("chest", "yz", [-0.095 * math.cos(a), -0.026 * math.sin(a)]),
            ("neck", "x", [-0.068 if run else -0.026]),
            ("head", "y", [0.035 * math.cos(a)]),
        ]:
            record(
                bone,
                "rotation",
                R.from_euler(axes, ang if len(axes) > 1 else ang[0]).as_quat(),
            )
        for side, sgn in [("left", 1), ("right", -1)]:
            p = (phase + (0 if sgn == 1 else 0.5)) % 1
            span = speed * period * stance
            foot_pitch = 0.0
            if p <= stance:
                dz = span * (0.5 - p / stance)
                lift = 0
            else:
                t = (p - stance) / (1 - stance)
                # Match the ground-relative velocity as the toe leaves and the heel lands.
                travel = t - math.sin(math.tau * t) / math.tau
                dz = (
                    -0.5 * span
                    - speed * period * (1 - stance) * t
                    + speed * period * travel
                )
                # Rotate the free shoe through toe-off and heel preparation.
                # The zero slope at both ends preserves the planted contact.
                foot_pitch = (
                    (0.62 if run else 0.40)
                    * math.sin(math.tau * t)
                    * math.sin(math.pi * t) ** 2
                )
                lift = leg * (0.31 if run else 0.115) * math.sin(math.pi * t) ** 2
            u, k, f = [rest[side + x] for x in ("UpperLeg", "LowerLeg", "Foot")]
            goal = f + np.array([0, lift, dz])
            origin = hip + pelvis.apply(u - rest["hips"])
            thigh, shin = solve_leg(k - u, f - k, pelvis.inv().apply(goal - origin))
            ankle = (pelvis * thigh * shin).inv() * R.from_euler("x", foot_pitch)
            swing = math.cos(math.tau * p) * (0.53 if run else 0.29)
            # X flexion after lowering the T-pose arms gives opposing sagittal swing.
            arm = R.from_euler("x", swing) * R.from_euler(
                "z", -sgn * (1.35 if run else 1.40)
            )
            elbow = R.from_euler(
                "y",
                -sgn * (0.96 if run else 0.25) - sgn * 0.12 * math.cos(math.tau * p),
            )
            for suffix, rot in [
                ("UpperLeg", thigh),
                ("LowerLeg", shin),
                ("Foot", ankle),
                ("UpperArm", arm),
                ("LowerArm", elbow),
            ]:
                record(side + suffix, "rotation", rot.as_quat())
    nodes = []
    bones = {}
    for name, parent in PARENTS.items():
        index = len(nodes)
        bones[name] = {"node": index}
        nodes.append(
            {
                "name": name,
                "translation": (rest[name] - (rest[parent] if parent else 0)).tolist(),
            }
        )
        if parent:
            nodes[bones[parent]["node"]].setdefault("children", []).append(index)
    buf = bytearray()
    views = []
    accessors = []

    def add(array, typ):
        a = np.asarray(array, dtype="<f4")
        idx = len(views)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": a.nbytes})
        buf.extend(a.tobytes())
        ac = {"bufferView": idx, "componentType": 5126, "count": len(a), "type": typ}
        if typ == "SCALAR":
            ac.update(min=[float(a.min())], max=[float(a.max())])
        accessors.append(ac)
        return idx

    clock = add(times, "SCALAR")
    samplers = []
    channels = []
    for (bone, path), arr in tracks.items():
        if path == "rotation":
            for i in range(1, len(arr)):
                if np.dot(arr[i], arr[i - 1]) < 0:
                    arr[i] = -arr[i]
        channels.append(
            {
                "sampler": len(samplers),
                "target": {"node": bones[bone]["node"], "path": path},
            }
        )
        samplers.append(
            {
                "input": clock,
                "output": add(arr, "VEC4" if path == "rotation" else "VEC3"),
                "interpolation": "LINEAR",
            }
        )
    meta = {
        "period": period,
        "stanceFraction": stance,
        "treadmillSpeedMps": float(speed),
        "samples": len(times),
        "mode": "in-place",
    }
    ext = "VRMC_vrm_animation"
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": nodes,
        "extensionsUsed": [ext],
        "extensions": {ext: {"specVersion": "1.0", "humanoid": {"humanBones": bones}}},
        "animations": [
            {"name": kind, "extras": meta, "samplers": samplers, "channels": channels}
        ],
        "buffers": [{"byteLength": len(buf)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    output.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(buf))
        + struct.pack("<I4s", len(js), b"JSON")
        + js
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )
    return meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("vrm", type=Path)
    p.add_argument("kind", choices=["walk", "run"])
    p.add_argument("out", type=Path)
    args = p.parse_args()
    print(json.dumps(build(skeleton(args.vrm), args.kind, args.out)))

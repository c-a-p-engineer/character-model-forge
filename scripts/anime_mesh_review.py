"""Prepare an apples-to-apples hair review and audit frozen VRM components."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw

from forge import contact_sheet
from hair_study_report import mesh_payloads, summarize
from npr_benchmark import rematerialize
from rear_hair_review import expression_bindings

DRAFTS = ("G", "H")
CANDIDATES = ("F", *DRAFTS)
REFERENCES = {"UnityChan": "SD Unity Chan © UTJ/UCL", "Toko": "SD Toko © UTJ/UCL"}


def prepare(root, baseline, surface, extrusion):
    for name, source in zip(CANDIDATES, (baseline, surface, extrusion), strict=True):
        destination = root / name
        destination.mkdir(parents=True, exist_ok=True)
        target = destination / "stylized-avatar.vrm"
        if name == "F":
            shutil.copyfile(source, target)
        else:
            rematerialize(source, target, "F")
        write_json(destination / "stylized-export.json",
                   {"reference_only": True, "npr_review": True, "anime_mesh_review": True})


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def rig_signature(asset, binary):
    nodes = asset["nodes"]
    vrm = asset["extensions"]["VRMC_vrm"]
    humanoid = {k: nodes[v["node"]]["name"] for k, v in vrm["humanoid"]["humanBones"].items()}
    skins = {}
    for skin in asset["skins"]:
        accessor = asset["accessors"][skin["inverseBindMatrices"]]
        view = asset["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        joints = tuple(nodes[i]["name"] for i in skin["joints"])
        skins[joints] = binary[start:start + accessor["count"] * 64]
    joint_names = {name for joints in skins for name in joints}
    bone_transforms = {node["name"]: {k: v for k, v in node.items()
                                     if k in ("matrix", "rotation", "scale", "translation")}
                       for node in nodes if node.get("name") in joint_names}
    return humanoid, skins, bone_transforms, expression_bindings(asset)


def audit(root):
    baseline, binary, _ = summarize(root / "F")
    original_mesh = dict(mesh_payloads(baseline, binary))
    original_rig = rig_signature(baseline, binary)
    records = {}
    for name in CANDIDATES:
        asset, payload, summary = summarize(root / name)
        summary["non_hair_mesh_payloads_equal"] = dict(mesh_payloads(asset, payload)) == original_mesh
        summary["rig_and_expression_bindings_equal"] = rig_signature(asset, payload) == original_rig
        if not (summary["non_hair_mesh_payloads_equal"] and summary["rig_and_expression_bindings_equal"]):
            raise ValueError(f"{name} regressed the frozen meshes or rig")
        issues = root / name / "gltf-validator.json"
        if issues.is_file():
            summary["validator"] = json.loads(issues.read_text())["issues"]
        records[name] = summary
    return records


def section_tile(slices):
    image = Image.new("RGBA", (288, 232), "#fcfcfe")
    draw = ImageDraw.Draw(image)
    center = (144, 115)
    scale = 170
    draw.line((19, center[1], 267, center[1]), "#d7dce3")
    draw.line((center[0], 18, center[0], 210), "#d7dce3")
    draw.text((10, 216), "Horizontal plane | normalized by hair width", fill="#344159")
    for index, segments in enumerate(slices.values()):
        ink = ("#292641", "#304684", "#29646c", "#966429", "#8e4080")[index % 5]
        for segment in segments:
            draw.line([(center[0] + x*scale, center[1] + y*scale) for x,y in segment], ink, width=2)
    return image


def sheets(root, destination, views):
    destination.mkdir(parents=True, exist_ok=True)
    def picture(path):
        with Image.open(path) as image:
            return image.convert("RGBA")

    art = [(name, picture(views.parent / spec["image"]))
           for name, spec in json.loads(views.read_text()).items()]
    contact_sheet(art, destination / "original-turnaround.png", cell_size=(238, 430))
    for filename, captures in {
        "head-angles": (("head", "front"), ("quarter", "front 45"), ("profile", "side"),
                        ("rearQuarter", "rear 45"), ("rearHead", "rear")),
        "surface-modes": (("clay", "Clay"), ("unlit", "Unlit"), ("quarter", "MToon"), ("wire", "wire")),
        "rear-modes": (("rearHead", "MToon rear"), ("rearClay", "Clay rear"), ("rearWire", "wire rear 45")),
        "full-body": (("full", "front"), ("side", "side"), ("rear", "rear")),
    }.items():
        contact_sheet([(f"{candidate} | {label}", picture(root / candidate / f"{frame}.png"))
                       for candidate in CANDIDATES for frame,label in captures],
                      destination / f"{filename}.png", columns=len(captures), cell_size=(247, 295))
    probes = {name: json.loads((root / name / "probe.json").read_text())
              for name in (*REFERENCES, *CANDIDATES)}
    labels = {**REFERENCES, **{name: f"Forge {name}" for name in CANDIDATES}}
    contact_sheet([(f"{labels[name]} | {level}", section_tile(data))
                   for name, probe in probes.items() for level,data in probe["sections"].items()],
                  destination / "mesh-sections.png", columns=2, cell_size=(330, 264))
    contact_sheet([(f"{label} | {mode}", picture(path))
                   for name,label in {**REFERENCES,"F":"Forge F"}.items()
                   for mode,path in (
                       ("Clay", root / name / "clay" / "quarter.png"),
                       ("wire", root / name / "wire" / "quarter.png"))
                   ], destination / "reference-structure.png", columns=2, cell_size=(320, 322))
    records = audit(root)
    for name,probe in probes.items():
        row = records.setdefault(name, {})
        row["imported_parts"] = probe["parts"]
        row["section_mesh_triangles"] = probe["hair_section_triangles"]
        row["imported_triangles"] = sum(part["triangles"] for part in probe["parts"].values())
        row["imported_faces"] = dict(sum((Counter(part["faces_by_corners"])
                                         for part in probe["parts"].values()), Counter()))
    write_json(destination / "structure.json", records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="task", required=True)
    prepare_cli = commands.add_parser("prepare")
    for name in ("root", "baseline", "surface", "extrusion"):
        prepare_cli.add_argument(name, type=Path)
    sheet_cli = commands.add_parser("sheets")
    for name in ("root", "destination", "views"):
        sheet_cli.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.task == "prepare":
        prepare(args.root, args.baseline, args.surface, args.extrusion)
    else:
        sheets(args.root, args.destination, args.views)


if __name__ == "__main__":
    main()

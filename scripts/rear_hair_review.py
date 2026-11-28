"""Render-reference annotations and compare the existing hair study captures."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from PIL import Image, ImageDraw

from forge import contact_sheet
from hair_study_report import mesh_payloads, summarize


def expression_bindings(asset):
    expressions = deepcopy(asset["extensions"]["VRMC_vrm"]["expressions"])
    for group in expressions.values():
        for expression in group.values():
            for bind in expression.get("morphTargetBinds", ()):
                bind["node"] = asset["nodes"][bind["node"]]["name"]
    return expressions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "guides", "baseline", "ribbon", "shell"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    marks = json.loads(args.guides.read_text())
    with Image.open(args.guides.parent / marks["source"]) as source:
        annotation = source.convert("RGBA")
    draw = ImageDraw.Draw(annotation)
    for i, path in enumerate(marks["pixel_paths"], 1):
        draw.line([tuple(point) for point in path], fill="#8e2245", width=4)
        for x, y in path:
            draw.ellipse((x-6, y-6, x+6, y+6), fill="#8e2245")
        x, y = path[-1]
        draw.text((x+10, y+4), str(i), fill="#8e2245")
    annotation.crop((0, 0, annotation.width, max(p[-1][1] for p in marks["pixel_paths"])+40)).save(
        args.output / "rear-annotations.png")

    candidates = {"D3": args.baseline, "C ribbons": args.ribbon, "S shell": args.shell}
    for filename, views in {
        "views": ("0", "45", "90", "135", "180"),
        "details": ("top", "close", "wire", "180-clay", "180-unlit"),
    }.items():
        images = []
        for name, folder in candidates.items():
            for view in views:
                with Image.open(folder / f"hair-{view}.png") as frame:
                    images.append((f"{name} | {view}", frame.convert("RGBA")))
        contact_sheet(images, args.output / f"{filename}.png", columns=len(views), cell_size=(230, 270))

    reference, binary, _ = summarize(args.baseline)
    baseline = dict(mesh_payloads(reference, binary))
    report = {}
    for name, folder in candidates.items():
        gltf, binary, metrics = summarize(folder)
        if dict(mesh_payloads(gltf, binary)) != baseline:
            raise ValueError(f"{name} altered a non-hair mesh")
        if gltf["extensions"]["VRMC_vrm"]["humanoid"] != reference["extensions"]["VRMC_vrm"]["humanoid"]:
            raise ValueError(f"{name} altered the humanoid mapping")
        if expression_bindings(gltf) != expression_bindings(reference):
            raise ValueError(f"{name} altered expression bindings")
        metrics["non_hair_meshes_unchanged"] = len(baseline)
        metrics["viewer"] = json.loads((folder / "hair-viewer.json").read_text())
        report[name] = metrics
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

"""Build still comparisons and verify that fitted VRMs only changed selected attributes."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

from forge import contact_sheet
from hybrid_review import read_glb
from neural_hair_fit import vectors

PARTS = ("hair", "shirt", "shoe")
DIRECTIONS = ("front", "quarter", "side", "back")


def load(path):
    with Image.open(path) as source:
        return source.convert("RGBA")


def audit_fit(base, fit, changed):
    source, original = read_glb(base)
    updated, output = read_glb(fit)
    allowed = set(changed)
    edits = []
    for index, accessor in enumerate(source["accessors"]):
        if index not in allowed:
            continue
        view = source["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset", 0)
        edits.append((start, start + view["byteLength"]))
        for key in ("min", "max"):
            if key in updated["accessors"][index]:
                updated["accessors"][index][key] = accessor[key]
    if source != updated or len(output) != len(original):
        raise ValueError("Unexpected avatar header changes")
    cursor = 0
    for start, end in sorted(edits):
        if original[cursor:start] != output[cursor:start]:
            raise ValueError("Unexpected changes outside the selected accessors")
        cursor = end
    if original[cursor:] != output[cursor:]:
        raise ValueError("Unexpected trailing data changes")
    original_points = vectors(source, original, changed[0])
    new_points = vectors(source, output, changed[0])
    normals = vectors(source, output, changed[1])
    if not np.array_equal(original_points[:, :2], new_points[:, :2]):
        raise ValueError("Depth-only deformation changed the other axes")
    return {
        "header_and_other_buffers_unchanged": True,
        "position_xy_unchanged": True,
        "max_normal_length_error": float(abs(np.linalg.norm(normals, axis=1) - 1).max()),
        "max_vertex_displacement_m": float(abs(original_points[:, 2] - new_points[:, 2]).max()),
    }


def rough_fullbody(path):
    asset, payload = read_glb(path)
    points = vectors(asset, payload, asset["meshes"][0]["primitives"][0]["attributes"]["POSITION"])
    height = float(np.ptp(points[:, 1]))
    y = (points[:, 1] - points[:, 1].min()) / height
    output = {"height_in_mesh_units": height}
    for label, (a, b) in {"head_band": (.65, 1.), "trunk_band": (.36, .63),
                          "foot_band": (0., .065)}.items():
        cloud = points[(a <= y) & (y <= b)]
        low, high = np.quantile(cloud, [.02, .98], axis=0)
        output[label] = {"height_band": [a, b],
                         "robust_width_height_depth_over_total_height": ((high - low) / height).tolist()}
    return output


def main(args):
    root = args.root
    args.out.mkdir(parents=True, exist_ok=True)
    inputs = root / "inputs"
    runs = root / "runs"
    records = {}
    for file in sorted(runs.glob("**/inference.json")):
        data = json.loads(file.read_text())
        x, y, z = data["gltf_extents_xyz"]
        data["depth_over_height"] = z / y
        data["depth_over_width"] = z / x
        records[str(file.parent.relative_to(runs))] = data
    contact_sheet([(f"{part} | {view} | {mode}", load(inputs / view / part / f"{mode}.png"))
                   for part in PARTS for view, mode in (("front", "crop"), ("front", "mask"),
                                                       ("side", "mask"), ("rear", "mask"))],
                  args.out / "input-parts.png", columns=4, cell_size=(238, 240))
    for part in PARTS:
        folders = (("crop 96", runs / f"front-{part}-crop"),
                   ("mask 96", runs / f"front-{part}-mask/96"),
                   ("mask 128", runs / f"front-{part}-mask/128"))
        pictures = [(f"{label} | {angle}", load(folder / "view" / f"clay-{angle}.png"))
                    for label, folder in folders for angle in DIRECTIONS]
        forge = root / f"forge-part-{part}"
        if (forge / "clay-back.png").is_file():
            pictures.extend((f"Forge G | {angle}", load(forge / f"clay-{angle}.png"))
                            for angle in DIRECTIONS)
        contact_sheet(pictures,
                      args.out / f"{part}-angles.png", columns=4, cell_size=(244, 257))
    contact_sheet([(f"{part} | {label}", load(runs / f"front-{part}-mask/96/view/{file}.png"))
                   for part in PARTS for label, file in (("Clay", "clay-quarter"),
                                                         ("vertex color flat", "vertex-quarter"),
                                                         ("wire", "wire-quarter"))],
                  args.out / "part-materials.png", columns=3, cell_size=(244, 257))
    extra = (("Rear art as input", "rear-hair-mask", "hair", "rear"),
             ("Side art as input", "side-shoe-mask", "shoe", "side"))
    contact_sheet([(f"{label} | {mode}", load(path))
                   for label, run, part, source in extra for mode, path in (
                       ("input", inputs / source / part / "mask.png"),
                       ("view toward input", runs / run / "view/clay-front.png"),
                       ("45 degrees", runs / run / "view/clay-quarter.png"),
                       ("90 degrees from input", runs / run / "view/clay-side.png"))],
                  args.out / "alternate-inputs.png", columns=4, cell_size=(244, 257))
    before, after = args.baseline.parent, root / "fit"
    frames = ("head", "quarter", "profile", "rearHead")
    contact_sheet([(f"{name} | {frame} | MToon", load(folder / f"{frame}.png"))
                   for name, folder in (("Forge G", before), ("Art-first fit", after)) for frame in frames],
                  args.out / "fit-mtoon.png", columns=4, cell_size=(244, 257))
    contact_sheet([(f"{name} | {style}", load(folder / f"{frame}.png"))
                   for name, folder in (("Forge G", before), ("Art-first fit", after))
                   for style, frame in (("Clay", "clay"), ("Unlit", "unlit"), ("wire", "rearWire"))],
                  args.out / "fit-materials.png", columns=3, cell_size=(244, 257))
    report = json.loads((after / "stylized-avatar.json").read_text())
    report["integrity"] = audit_fit(args.baseline, after / "stylized-avatar.vrm", report["changed_accessors"])
    report["pixel_difference_bbox"] = {
        label: ImageChops.difference(load(before / f"{label}.png").convert("RGB"),
                                     load(after / f"{label}.png").convert("RGB")).getbbox()
        for label in frames
    }
    output = {"parts": records, "fit": report, "fullbody_reference": rough_fullbody(args.fullbody)}
    (args.out / "metrics.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "baseline", "fullbody", "out"):
        cli.add_argument(name, type=Path)
    main(cli.parse_args())

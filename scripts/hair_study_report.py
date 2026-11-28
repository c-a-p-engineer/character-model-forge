"""Assemble the three-view hair study and check unchanged non-hair meshes."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from PIL import Image

from forge import contact_sheet
from hybrid_review import read_glb, structure

HAIR = re.compile(r"hair|bang|cowlick|flyaway|lock|strand", re.IGNORECASE)


def mesh_payloads(asset, binary):
    def accessor(index):
        spec = asset["accessors"][index]
        view = asset["bufferViews"][spec["bufferView"]]
        start = view.get("byteOffset", 0)
        metadata = {key: value for key, value in spec.items() if key != "bufferView"}
        return metadata, binary[start:start + view["byteLength"]]

    for mesh in asset["meshes"]:
        if HAIR.search(mesh["name"]):
            continue
        yield mesh["name"], [
            (accessor(p["indices"]), {k: accessor(v) for k, v in p["attributes"].items()},
             [{k: accessor(v) for k, v in target.items()} for target in p.get("targets", [])])
            for p in mesh["primitives"]
        ]


def summarize(directory):
    path = directory / "stylized-avatar.vrm"
    asset, binary = read_glb(path)
    counts = {m["name"]: sum(asset["accessors"][p["indices"]]["count"] // 3
                              for p in m["primitives"]) for m in asset["meshes"]}
    return asset, binary, {**structure(path), "triangle_counts": counts,
                           "hair_triangles": sum(n for name, n in counts.items() if HAIR.search(name))}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "destination", "views"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--reference", type=Path)
    cli.add_argument("--video", action="store_true")
    cli.add_argument("--candidate", default="D3", choices=("D", "D2", "D3"))
    args = cli.parse_args()
    destination = args.destination
    destination.mkdir(parents=True, exist_ok=True)
    labels = ("A", "B", args.candidate)
    builds = {key: args.root / f"hair-multiview-{key}" for key in labels}
    views = json.loads(args.views.read_text())
    reference_images = []
    for name, entry in views.items():
        image = Image.open(args.views.parent / entry["image"]).convert("RGBA")
        alpha = image.getchannel("A")
        mask = alpha.point(lambda p: 255 if p >= 200 else 0)
        mask.save(destination / f"alpha-{name}.png")
        reference_images.append((name, image.crop(mask.getbbox())))
    contact_sheet(reference_images, destination / "reference.png", cell_size=(248, 400))
    for sheet, frames in {
        "angles": ("0", "45", "90", "135", "180"),
        "details": ("top", "close", "wire"),
        "materials": ("0-clay", "0-unlit", "0", "180-clay", "180-unlit", "180"),
    }.items():
        images = [(f"{key} | {frame}", Image.open(builds[key] / f"hair-{frame}.png").convert("RGBA"))
                  for key in labels for frame in frames]
        if sheet == "angles" and args.reference:
            images.extend((f"Vivi | {view}", Image.open(args.reference / f"{view}.png").convert("RGBA"))
                          for view in ("front", "quarter", "side", "rear-quarter", "back"))
        contact_sheet(images, destination / f"{sheet}.png", columns=len(frames), cell_size=(202, 244))
    baseline_asset, baseline_binary, _ = summarize(builds["A"])
    baseline = dict(mesh_payloads(baseline_asset, baseline_binary))
    results = {}
    for key, build in builds.items():
        asset, binary, record = summarize(build)
        payloads = dict(mesh_payloads(asset, binary))
        record["non_hair_mesh_differences"] = sorted(
            name for name in payloads.keys() | baseline.keys() if payloads.get(name) != baseline.get(name))
        record["viewer"] = json.loads((build / "hair-viewer.json").read_text())
        report = json.loads((build / "stylized-export.json").read_text())
        record["view_alignment"] = report.get("reference_alignment", report.get("view_alignment", {}))
        results[key] = record
    for key, record in results.items():
        if record["non_hair_mesh_differences"]:
            raise ValueError(f"{key} changes non-hair mesh payloads: {record['non_hair_mesh_differences']}")
    (destination / "report.json").write_text(json.dumps(results, indent=2) + "\n")
    if args.video:
        if any(len(results[key]["viewer"]["timeline"]) != 72 for key in ("A", args.candidate)):
            raise ValueError("Video requires the complete 72-frame comparison for both candidates")
        def panel(index, title):
            return (f"[{index}:v]scale=720:960,format=rgba[f{index}];"
                    f"color=c=0xDDE3EE:s=1080x960:r=12[b{index}];"
                    f"[b{index}][f{index}]overlay=180:0:shortest=1,"
                    f"drawtext=text='{title}':x=40:y=36:fontsize=36:fontcolor=0x18233C[p{index}]")
        layout = ";".join((panel(0, "A  Baseline"), panel(1, args.candidate + "  Multiview"),
                           "[p0][p1]vstack,fps=30[out]"))
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-filter_complex_threads", "1",
            "-framerate", "12", "-i", str(builds["A"] / "hair-motion-%03d.png"),
            "-framerate", "12", "-i", str(builds[args.candidate] / "hair-motion-%03d.png"),
            "-filter_complex", layout, "-map", "[out]", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination / "motion.mp4"),
        ], check=True)


if __name__ == "__main__":
    main()

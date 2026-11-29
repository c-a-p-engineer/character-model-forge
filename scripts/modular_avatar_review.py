"""Create a matched review and audit the rendered modular VRMs."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw
from forge import background, contact_sheet
from hybrid_review import read_glb, structure


def image(path):
    with Image.open(path) as opened:
        return opened.convert("RGBA")


def video(candidates, destination):
    # The 12 fps viewer source is identical for all three candidates.
    # Letterbox and label via PIL so alpha is composited deterministically.
    width = 540*len(candidates)
    args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{width}x750", "-framerate", "12", "-i", "-", "-vf", "fps=30",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as process:
        for i in range(48):
            canvas = Image.new("RGB", (width, 750), "#dde3ee")
            draw = ImageDraw.Draw(canvas)
            for j, (name, folder) in enumerate(candidates.items()):
                tile = background(image(folder / f"frame-{i:03d}.png"))
                canvas.paste(tile, (j*540, 0))
                draw.text((j*540+25, 725), name, fill="#18233c")
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("FFmpeg encoding failed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "fixture", "baseline", "base_edit", "part_swap"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    candidates = {"A | D3": args.baseline, "B | Vivi": args.base_edit, "C | Bob swap": args.part_swap}
    fixture = args.fixture
    views = [("Front", "blonde-red-eyes-4heads.png"), ("Side", "blonde-red-eyes-4heads-side.png"),
             ("Back", "blonde-red-eyes-4heads-back.png")]
    contact_sheet([(label, image(fixture / name)) for label,name in views],
                  out / "references.png", columns=3, cell_size=(220, 300))
    front = image(fixture / views[0][1])
    head = front.crop((0, 0, front.width, round(front.height*.37)))
    contact_sheet([("Original", head), *((name, image(folder / "face.png")) for name,folder in candidates.items())],
                  out / "portrait.png", columns=4, cell_size=(265, 290))
    for name, subviews in {"body": ("front","quarter","side","back"),
                           "details": ("face","face-quarter","wire","blink","mouth","pose")}.items():
        contact_sheet([(f"{label} | {view}", image(folder / f"{view}.png"))
                       for label,folder in candidates.items() for view in subviews],
                      out / f"{name}.png", columns=len(subviews), cell_size=(190, 250))

    report = {}
    for name, folder in candidates.items():
        vrm = folder / "stylized-avatar.vrm"
        asset,_ = read_glb(vrm)
        viewer = json.loads((folder / "modular-viewer.json").read_text())
        if not all(viewer["probes"].values()) or viewer["frames"] != 48:
            raise ValueError(f"Incomplete viewer verification for {name}")
        details = structure(vrm)
        details["triangles_by_mesh"] = {
            mesh["name"]: sum(asset["accessors"][p["indices"]]["count"]//3 for p in mesh["primitives"])
            for mesh in asset["meshes"]
        }
        details["mtoon_materials"] = sum("VRMC_materials_mtoon" in item.get("extensions",{})
                                         for item in asset["materials"])
        details["viewer"] = viewer
        build = folder / "build-report.json"
        if build.is_file():
            details["build"] = json.loads(build.read_text())
        report[name] = details
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    video(candidates, out / "comparison.mp4")


if __name__ == "__main__":
    main()

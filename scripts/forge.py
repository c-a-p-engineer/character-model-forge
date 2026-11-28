#!/usr/bin/env python3
"""Headless build, render, and two-candidate evaluation for Character Model Forge."""
from __future__ import annotations

import argparse
import json
import math
import platform
import re
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import PIL
from PIL import Image, ImageChops, ImageDraw, ImageStat

from rig import Renderer, build, read_json, transform_point, write_json

FPS = 16
FRAME_SIZE = (480, 720)
BACKGROUND = "#edf0f6"
ALPHA = [0] * 128 + [255] * 128
MOTION_DELTA_LIMIT = .12
DETACHED_DELTA_LIMIT = 12


def background(frame, color=BACKGROUND):
    scene = Image.new("RGBA", frame.size, color)
    scene.alpha_composite(frame)
    return scene.convert("RGB")


def compare(reference, rendered):
    a, b = (img.getchannel("A").point(ALPHA) for img in (reference, rendered))
    union = ImageChops.lighter(a, b).histogram()[255]
    intersection = ImageChops.darker(a, b).histogram()[255]
    delta = ImageChops.difference(background(reference), background(rendered))
    alpha_delta = ImageChops.difference(reference.getchannel("A"), rendered.getchannel("A"))
    return {
        "silhouette_iou": intersection / union,
        "rgb_mae_on_background": sum(ImageStat.Stat(delta).mean) / 3,
        "changed_alpha_pixels": reference.width * reference.height - alpha_delta.histogram()[0],
    }


def detached_alpha(alpha):
    """Count foreground outside the largest 4-connected component at quarter scale."""
    width, height = (max(1, n // 4) for n in alpha.size)
    pixels = alpha.resize((width, height), Image.Resampling.BOX).point(ALPHA).tobytes()
    parents = []
    areas = []

    def root(label):
        while parents[label] != label:
            label = parents[label]
        return label

    previous = []
    for y in range(height):
        row = pixels[y * width:(y + 1) * width]
        current = []
        cursor = 0
        for run in re.finditer(b"\xff+", row):
            left, right = run.span()
            while cursor < len(previous) and previous[cursor][1] <= left:
                cursor += 1
            overlaps = []
            for prev_left, _, label in previous[cursor:]:
                if prev_left >= right:
                    break
                overlaps.append(root(label))
            if not overlaps:
                label = len(parents)
                parents.append(label)
                areas.append(0)
            else:
                label = min(overlaps)
                for other in set(overlaps) - {label}:
                    parents[other] = label
                    areas[label] += areas[other]
                    areas[other] = 0
            areas[label] += right - left
            current.append((left, right, label))
        previous = current
    sizes = sorted(areas, reverse=True)
    return sum(sizes[1:])


def joint_losses(reference, rendered, parts, transforms):
    ref, out = (frame.getchannel("A").load() for frame in (reference, rendered))
    failures = {}
    for part in parts:
        if "probe" not in part:
            continue
        radius = part["probe"]
        x, y = part["pivot"]
        parent = transforms[part["parent"]]
        points = [(x + dx, y + dy) for dx in range(-radius, radius + 1, 2)
                  for dy in range(-radius, radius + 1, 2)
                  if dx * dx + dy * dy <= radius * radius and ref[x + dx, y + dy] >= 128]
        targets = [tuple(map(round, transform_point(parent, p))) for p in points]
        missing = sum(not (0 <= tx < rendered.width and 0 <= ty < rendered.height)
                      or out[tx, ty] < 128 for tx, ty in targets)
        failures[part["id"]] = {"missing": missing, "samples": len(targets),
                               "fraction": missing / len(targets) if targets else 1}
    return failures


def measure(reference, frame, renderer, transforms, neutral_detached):
    losses = joint_losses(reference, frame, renderer.parts, transforms)
    alpha = frame.getchannel("A")
    bounds = alpha.point(ALPHA).getbbox()
    clipped = bounds is None or bounds[0] == 0 or bounds[1] == 0 or bounds[2] == frame.width or bounds[3] == frame.height
    return losses, clipped, max(0, detached_alpha(alpha) - neutral_detached)


def contact_sheet(images, path, columns=3, cell_size=(248, 392)):
    cell_w, cell_h = cell_size
    rows = math.ceil(len(images) / columns)
    sheet = Image.new("RGB", (columns * cell_w, rows * cell_h), "#dde3ee")
    draw = ImageDraw.Draw(sheet)
    for index, (label, frame) in enumerate(images):
        x, y = (index % columns) * cell_w, (index // columns) * cell_h
        tile = background(frame)
        tile.thumbnail((cell_w - 12, cell_h - 28), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x + (cell_w - tile.width) // 2, y + 5))
        draw.text((x + 10, y + cell_h - 19), label, fill="#18233c")
    sheet.save(path)


def evaluate(root, source):
    renderer = Renderer(root)
    stills = []
    cases = {}
    neutral_detached = detached_alpha(source.getchannel("A"))
    for pose in renderer.rig["poses"]:
        name = pose["id"]
        frame, transforms = renderer.render(pose)
        frame.save(root / f"{name}.png")
        losses, clipped, detached = measure(source, frame, renderer, transforms, neutral_detached)
        cases[name] = {"clipped": clipped, "extra_detached_quarter_pixels": detached, "joints": losses}
        stills.append((name, frame))
    reference_comparison = compare(source, stills[0][1])
    contact_sheet(stills, root / "poses.png")
    worst = max((record["fraction"], pose, part)
                for pose, case in cases.items() for part, record in case["joints"].items())
    neutral_ok = (reference_comparison["silhouette_iou"] >= .995
                  and reference_comparison["rgb_mae_on_background"] <= .1)
    detached = max(case["extra_detached_quarter_pixels"] for case in cases.values())
    return {"variant": renderer.rig["variant"], "neutral": reference_comparison, "poses": cases,
            "max_extra_detached_quarter_pixels": detached,
            "worst_joint": {"fraction": worst[0], "pose": worst[1], "part": worst[2]},
            "total_missing_samples": sum(joint["missing"] for case in cases.values()
                                         for joint in case["joints"].values()),
            "passed": neutral_ok and worst[0] <= MOTION_DELTA_LIMIT and detached <= DETACHED_DELTA_LIMIT
            and (not any(case["clipped"] for case in cases.values()))}


def video(root, source):
    renderer = Renderer(root)
    poses = renderer.rig["poses"]
    worst = 0
    peak = None
    worst_detached = 0
    neutral_detached = detached_alpha(source.getchannel("A"))
    count = 0
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for the MP4 demo")
    with tempfile.TemporaryDirectory(dir=root) as folder:
        frames = Path(folder)
        for base in poses[1:]:
            for step in range(FPS):
                t = step / (FPS - 1)
                strength = math.sin(math.pi * t) ** (8 if base.get("blink") else 2)
                pose = {state: base.get(state, 0) * strength for state in ("blink", "mouth")}
                pose["angles"] = {name: angle * strength for name, angle in base.get("angles", {}).items()}
                canvas, transforms = renderer.render(pose)
                losses, clipped, detached = measure(source, canvas, renderer, transforms, neutral_detached)
                worst_detached = max(worst_detached, detached)
                if clipped:
                    raise RuntimeError(f"Animated alpha bounds reach a canvas edge in {base['id']}")
                fraction, part = max((record["fraction"], name) for name, record in losses.items())
                if fraction > worst:
                    worst = fraction
                    peak = {"pose": base["id"], "part": part, "frame": count, "fraction": fraction}
                shot = background(canvas).resize(FRAME_SIZE, Image.Resampling.LANCZOS)
                draw = ImageDraw.Draw(shot)
                draw.rounded_rectangle((12, 12, 97, 36), radius=5, fill="#263951")
                draw.text((20, 18), base["id"], fill="white")
                shot.save(frames / f"{count:03}.png", compress_level=1)
                count += 1
        if worst_detached > DETACHED_DELTA_LIMIT:
            raise RuntimeError(f"Motion added {worst_detached} detached quarter-scale pixels")
        if worst > MOTION_DELTA_LIMIT:
            raise RuntimeError(f"Motion probe failed during interpolation: {peak}")
        path = root / "motion.mp4"
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-n", "-framerate", str(FPS),
                        "-i", str(frames / "%03d.png"), "-c:v", "libx264", "-crf", "19",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)], check=True)
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                        "-f", "null", "-"], check=True)
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                         "-show_entries", "stream=codec_name,width,height,nb_read_frames,avg_frame_rate",
                                         "-of", "json", str(path)], text=True)
        stream, = json.loads(probe)["streams"]
        if (int(stream["nb_read_frames"]), stream["width"], stream["height"], stream["avg_frame_rate"]) != (
            count, *FRAME_SIZE, f"{FPS}/1"
        ):
            raise RuntimeError(f"Unexpected encoded stream: {stream}")
    return {"stream": stream, "max_interpolated_joint_loss": worst,
            "max_extra_detached_quarter_pixels": worst_detached, "worst_probe": peak}


def mission(guide, output):
    for executable in ("ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            raise RuntimeError(f"Required CLI tool is missing: {executable}")
    start = time.monotonic()
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for variant in ("cutouts", "bridged"):
        root = output / variant
        _, source = build(guide, root, variant)
        result = evaluate(root, source)
        write_json(root / "evaluation.json", result)
        results.append(result)
    candidates = sorted((result for result in results if result["passed"]),
                        key=lambda result: (result["worst_joint"]["fraction"],
                                            result["max_extra_detached_quarter_pixels"],
                                            result["total_missing_samples"]))
    motion = None
    for result in candidates:
        root = output / result["variant"]
        try:
            motion = video(root, source)
            break
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            result["motion_failure"] = str(exc)
    report = {"schema_version": 1, "candidates": results,
              "selected": result["variant"] if motion else None, "motion": motion,
              "resources": {"os": platform.system(), "python": platform.python_version(),
                            "pillow": PIL.__version__, "seconds": round(time.monotonic() - start, 2),
                            "peak_python_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                            "peak_child_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}}
    write_json(output / "report.json", report)
    if not motion:
        raise SystemExit("No candidate passed the joint and motion gates. See report.json.")
    best = output / report["selected"]
    shutil.copyfile(best / "neutral.png", output / "billboard.png")
    rig = read_json(best / "rig.json")
    write_json(output / "billboard.json", {
        "schema_version": 1, "backend": "billboard", "image": "billboard.png",
        "canvas": rig["canvas"], "source": rig["source"],
    })
    with Image.open(best / "neutral.png") as neutral, Image.open(best / "wave.png") as wave:
        contact_sheet([("Original", source), ("Neutral render", neutral), ("Wave render", wave)],
                      output / "comparison.png")
    print(f"Selected {best} after {report['resources']['seconds']} seconds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "mission"):
        action = sub.add_parser(name)
        action.add_argument("guide", type=Path)
        action.add_argument("output", type=Path)
        if name == "build":
            action.add_argument("--variant", default="bridged", choices=("cutouts", "bridged"))
    action = sub.add_parser("render")
    action.add_argument("model", type=Path)
    action.add_argument("output", type=Path)
    action.add_argument("--pose", default="neutral")
    args = parser.parse_args()
    if args.command == "mission":
        mission(args.guide, args.output)
    elif args.command == "build":
        build(args.guide, args.output, args.variant)
    else:
        renderer = Renderer(args.model)
        selected = [pose for pose in renderer.rig["poses"] if pose["id"] == args.pose]
        if len(selected) != 1:
            parser.error(f"Unknown or ambiguous pose: {args.pose}")
        if args.output.exists():
            parser.error("Render output already exists")
        frame, _ = renderer.render(selected[0])
        frame.save(args.output)


if __name__ == "__main__":
    main()

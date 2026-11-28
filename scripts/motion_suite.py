"""Build a rig and render a full-body regression video with a final speech test."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import shutil
import subprocess
import wave

from PIL import Image, ImageChops, ImageDraw, ImageFont

from forge import (DETACHED_DELTA_LIMIT, MOTION_DELTA_LIMIT, background,
                   compare, contact_sheet, detached_alpha, measure)
from rig import Renderer, asset_id, build, read_json, write_json

SIZE = (480, 848)
CHARACTER_SIZE = (480, 720)
FONT = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
VOWELS = {"a", "i", "u", "e", "o"}


def key_pose(keys, t):
    index = min(bisect_right([key["at"] for key in keys], t), len(keys) - 1)
    left, right = keys[index - 1:index + 1]
    progress = (t - left["at"]) / (right["at"] - left["at"])
    weight = min(1, max(0, progress))
    weight = weight * weight * (3 - 2 * weight)
    angles_left, angles_right = (key.get("angles", {}) for key in (left, right))
    return {
        "angles": {
            name: (1 - weight) * angles_left.get(name, 0) + weight * angles_right.get(name, 0)
            for name in angles_left.keys() | angles_right.keys()
        },
        **{control: (1 - weight) * left.get(control, 0) + weight * right.get(control, 0)
           for control in ("blink", "mouth")},
    }


def speech_pose(t, timing):
    phone = next((phone["phoneme"] for phone in timing["phonemes"]
                  if phone["start"] <= t + .015 < phone["end"]), "")
    tilt = 1.5 * math.sin(2 * math.pi * t / 4) if t >= 0 else 0
    return {"angles": {"head": tilt}, "mouth": int(phone in VOWELS)}


def read_voice(wav_path, timing_path):
    timing = read_json(timing_path)
    with wave.open(str(wav_path)) as source:
        sample_rate = source.getframerate()
        duration = source.getnframes() / sample_rate
        silent = (b"\x80" if source.getsampwidth() == 1 else b"\x00")[0]
        samples = source.readframes(source.getnframes())
    if not 0 < duration <= 60 or all(value == silent for value in samples):
        raise ValueError("Supply a non-silent PCM WAV of at most 60 seconds")
    if abs(timing["duration_seconds"] - duration) > .002:
        raise ValueError("WAV and phoneme timing durations do not match")
    previous = 0
    for phone in timing["phonemes"]:
        if not previous <= phone["start"] < phone["end"] <= duration + .002:
            raise ValueError(f"Invalid phoneme timeline: {phone}")
        previous = phone["end"]
    if not any(phone["phoneme"] in VOWELS for phone in timing["phonemes"]):
        raise ValueError("The speech timing contains no audible vowels")
    return timing, duration, sample_rate


def scene_lengths(config, voice_duration, known):
    fps = config["fps"]
    scenes = config["scenes"]
    ids = [scene["id"] for scene in scenes]
    if type(fps) is not int or not 12 <= fps <= 60 or len(ids) != len(set(ids)) or ids[-1:] != ["speech"]:
        raise ValueError("Expected unique scenes ending in speech and 12–60 fps")
    counts = []
    for scene in scenes:
        name = scene["id"]
        if not asset_id(name):
            raise ValueError(f"Invalid scene ID: {name}")
        if name == "speech":
            if not .1 <= scene["lead"] <= 3 or not .1 <= scene["tail"] <= 3:
                raise ValueError("Speech lead and tail must be between .1 and 3 seconds")
            duration = voice_duration + scene["lead"] + scene["tail"]
        else:
            duration = scene["seconds"]
            keys = scene["keys"]
            times = [key["at"] for key in keys]
            if not .25 <= duration <= 30 or len(times) < 2 or times != sorted(set(times)) or times[0] != 0 or times[-1] != duration:
                raise ValueError(f"Keyframes must span the scene in ascending order: {name}")
            if any(set(key.get("angles", {})) - known for key in keys):
                raise ValueError(f"Unknown control in scene: {name}")
        counts.append(math.ceil(duration * fps))
    return counts


def controls(pose):
    return pose["angles"] | {name: pose.get(name, 0) for name in ("blink", "mouth")}


def rendered_controls(renderer, extrema):
    checks = {}
    for name, (value, pose) in sorted(extrema.items()):
        angles = pose["angles"].copy()
        angles.pop(name, None)
        isolated = pose | {"angles": angles}
        if name in ("blink", "mouth"):
            isolated[name] = 0
        full, _ = renderer.render(pose)
        without, _ = renderer.render(isolated)
        changes = ImageChops.difference(full, without).getbbox(alpha_only=False)
        checks[name] = {"peak": value, "changed_render": changes is not None}
    return checks


def canvas(art, label, credit, fonts):
    tile = background(art)
    tile.thumbnail(CHARACTER_SIZE, Image.Resampling.LANCZOS)
    frame = Image.new("RGB", SIZE, "#edf0f6")
    frame.paste(tile, ((SIZE[0] - tile.width) // 2, 62))
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, SIZE[0], 58), fill="#243247")
    draw.text((SIZE[0] // 2, 29), label, font=fonts[0], fill="white", anchor="mm")
    if credit:
        draw.text((SIZE[0] // 2, 813), credit, font=fonts[1], fill="#243247", anchor="mm")
    return frame


def ffmpeg_command(path, wav, fps, offset_samples):
    return [
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(fps), "-i", "pipe:0", "-i", str(wav),
        "-map", "0:v:0", "-map", "1:a:0", "-af", f"adelay={offset_samples}S:all=1,apad",
        "-c:v", "libx264", "-threads", "2", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(path),
    ]


def verify_mp4(path, frames):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                    "-map", "0:v", "-map", "0:a", "-f", "null", "-"], check=True)
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_entries",
        "stream=codec_type,codec_name,width,height,nb_read_frames", "-of", "json", str(path),
    ], text=True)
    video, audio = json.loads(probe)["streams"]
    if (video["codec_name"], video["width"], video["height"], int(video["nb_read_frames"])) != (
        "h264", *SIZE, frames
    ) or audio["codec_name"] != "aac" or int(audio["nb_read_frames"]) == 0:
        raise RuntimeError(f"Unexpected encoded streams: {probe}")


def run(guide, config_path, wav, timing_path, output, font):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing tool: {tool}")
    timing, duration, sample_rate = read_voice(wav, timing_path)
    config = read_json(config_path)
    fps = config["fps"]
    output.mkdir(parents=True, exist_ok=False)
    rig_path = output / "model"
    model, source = build(guide, rig_path, "bridged")
    renderer = Renderer(rig_path)
    neutral, _ = renderer.render({})
    fidelity = compare(source, neutral)
    if fidelity["silhouette_iou"] < .995 or fidelity["rgb_mae_on_background"] > .1:
        raise RuntimeError(f"Neutral pose failed fidelity checks: {fidelity}")
    original_detached = detached_alpha(source.getchannel("A"))
    counts = scene_lengths(config, duration, {part["id"] for part in model["parts"]})
    scenes = config["scenes"]
    offset = sum(counts[:-1]) / fps + scenes[-1]["lead"]
    fonts = [ImageFont.truetype(str(font), size) for size in (23, 18)]
    report = {"fps": fps, "neutral": fidelity, "audio_start_seconds": offset,
              "speech_text": timing["text"], "voice_credit": timing["credit"], "scenes": []}
    preview = []
    staged = output / "rendering.mp4"
    with subprocess.Popen(ffmpeg_command(staged, wav, fps, round(offset * sample_rate)),
                          stdin=subprocess.PIPE) as encoder:
        start_frame = 0
        for scene, count in zip(scenes, counts, strict=True):
            speech = scene["id"] == "speech"
            result = {"id": scene["id"], "label": scene["label"], "start_seconds": start_frame / fps,
                      "frames": count, "max_joint_loss": 0, "max_extra_detached_pixels": 0,
                      "clipped_frames": 0, "mouth_open_frames": 0, "blink_closed_frames": 0}
            best = -1
            extrema = {}
            for frame in range(count):
                t = frame / fps
                pose = speech_pose(t - scene["lead"], timing) if speech else key_pose(scene["keys"], t)
                for name, value in controls(pose).items():
                    if abs(value) > abs(extrema.get(name, (0,))[0]):
                        extrema[name] = (value, pose)
                art, transforms = renderer.render(pose)
                joint, clipped, detached = measure(source, art, renderer, transforms, original_detached)
                result["max_joint_loss"] = max(result["max_joint_loss"],
                                               max((j["fraction"] for j in joint.values()), default=0))
                result["max_extra_detached_pixels"] = max(result["max_extra_detached_pixels"], detached)
                result["clipped_frames"] += int(clipped)
                result["mouth_open_frames"] += int(pose.get("mouth", 0) >= .5)
                result["blink_closed_frames"] += int(pose.get("blink", 0) >= .9)
                score = sum(abs(angle) for angle in pose["angles"].values()) + 10 * (
                    pose.get("mouth", 0) + pose.get("blink", 0))
                if score > best:
                    representative, best = art, score
                encoder.stdin.write(canvas(art, scene["label"], timing["credit"] if speech else None,
                                           fonts).tobytes())
            expected = {"mouth"} if speech else {
                name for key in scene["keys"]
                for name, value in controls({"angles": {}} | key).items() if value
            }
            result["controls"] = rendered_controls(renderer, extrema)
            result["passed"] = (all(result["controls"].get(name, {}).get("changed_render") for name in expected)
                                and (scene["id"] != "blink" or result["blink_closed_frames"] > 0)
                                and not result["clipped_frames"]
                                and result["max_joint_loss"] <= MOTION_DELTA_LIMIT
                                and result["max_extra_detached_pixels"] <= DETACHED_DELTA_LIMIT
                                and (not speech or 0 < result["mouth_open_frames"] < count))
            report["scenes"].append(result)
            preview.append((scene["id"], representative))
            start_frame += count
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg encoding failed")
    verify_mp4(staged, sum(counts))
    report["frames"] = sum(counts)
    contact_sheet(preview, output / "poses.png", columns=4)
    write_json(output / "report.json", report)
    if not all(result["passed"] for result in report["scenes"]):
        raise RuntimeError(f"Motion gates failed. See {output / 'report.json'}")
    staged.rename(output / "motion-suite.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("guide", "suite", "wav", "timing", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--font", type=Path, default=FONT)
    args = parser.parse_args()
    run(args.guide, args.suite, args.wav, args.timing, args.output, args.font)

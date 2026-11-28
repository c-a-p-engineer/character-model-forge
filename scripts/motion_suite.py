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
FACE_CONTROLS = ("blink", "mouth", "gaze")
CUE_TAIL = .12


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
           for control in FACE_CONTROLS},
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
    return pose["angles"] | {name: pose.get(name, 0) for name in FACE_CONTROLS}


def rendered_controls(renderer, extrema):
    checks = {}
    for name, (value, pose) in sorted(extrema.items()):
        angles = pose["angles"].copy()
        angles.pop(name, None)
        isolated = pose | {"angles": angles}
        if name in FACE_CONTROLS:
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


def ffmpeg_command(path, wav, fps):
    return [
        "ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(fps), "-i", "pipe:0", "-i", str(wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-threads", "2", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(path),
    ]


def load_pcm(path):
    with wave.open(str(path)) as wav:
        encoding = (wav.getframerate(), wav.getnchannels(), wav.getsampwidth())
        return encoding, wav.readframes(wav.getnframes())


def plan_audio(wav, narration, scenes, counts, fps):
    encoding, speech = load_pcm(wav)
    rate, channels, width = encoding
    stride = channels * width
    prefixes = []
    segments = []
    start = 0
    for scene, count in zip(scenes, counts, strict=True):
        prefix = 0
        if narration:
            path = narration / f"{scene['id']}.wav"
            cue_encoding, cue = load_pcm(path)
            if cue_encoding != encoding or not cue:
                raise ValueError(f"Narration must match the speech WAV format: {path}")
            segments.append((round(start * rate / fps), cue))
            prefix = math.ceil((len(cue) / (rate * stride) + CUE_TAIL) * fps)
        prefixes.append(prefix)
        start += prefix + count
    offset = (start - counts[-1]) / fps + scenes[-1]["lead"]
    segments.append((round(offset * rate), speech))
    total_samples = math.ceil(start * rate / fps)
    silence = b"\x80" if width == 1 else bytes(width)
    data = bytearray(silence * total_samples * channels)
    end = 0
    for first, pcm in segments:
        destination = first * stride
        if destination < end or destination + len(pcm) > len(data):
            raise RuntimeError("Audio segments overlap or exceed the video timeline")
        end = destination + len(pcm)
        data[destination:end] = pcm
    return prefixes, offset, encoding, data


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


def run(guide, config_path, wav, timing_path, output, font, narration=None):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing tool: {tool}")
    timing, duration, _ = read_voice(wav, timing_path)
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
    prefixes, offset, encoding, pcm = plan_audio(wav, narration, scenes, counts, fps)
    mix = output / "audio-timeline.wav"
    with wave.open(str(mix), "wb") as timeline:
        rate, channels, width = encoding
        timeline.setparams((channels, width, rate, 0, "NONE", "not compressed"))
        timeline.writeframes(pcm)
    total_frames = sum(counts) + sum(prefixes)
    fonts = [ImageFont.truetype(str(font), size) for size in (23, 18)]
    report = {"fps": fps, "neutral": fidelity, "audio_start_seconds": offset,
              "speech_text": timing["text"], "voice_credit": timing["credit"], "scenes": []}
    preview = []
    staged = output / "rendering.mp4"
    with subprocess.Popen(ffmpeg_command(staged, mix, fps),
                          stdin=subprocess.PIPE) as encoder:
        start_frame = 0
        for number, (scene, count, prefix) in enumerate(zip(scenes, counts, prefixes, strict=True), 1):
            label = f"{number:02d} / {len(scenes):02d}　{scene['label']}"
            speech = scene["id"] == "speech"
            result = {"id": scene["id"], "label": scene["label"], "start_seconds": start_frame / fps,
                      "frames": count + prefix, "narration": scene.get("announce") if prefix else None,
                      "motion_start_seconds": (start_frame + prefix) / fps, "max_joint_loss": 0, "max_extra_detached_pixels": 0,
                      "clipped_frames": 0, "mouth_open_frames": 0, "blink_closed_frames": 0}
            best = -1
            extrema = {}
            if prefix:
                title_frame = canvas(neutral, label, timing["credit"], fonts).tobytes()
                for _ in range(prefix):
                    encoder.stdin.write(title_frame)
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
                    pose.get("mouth", 0) + pose.get("blink", 0) + abs(pose.get("gaze", 0)))
                if score > best:
                    representative, best = art, score
                encoder.stdin.write(canvas(art, label, timing["credit"] if speech or prefix else None,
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
            start_frame += count + prefix
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg encoding failed")
    verify_mp4(staged, total_frames)
    report["frames"] = total_frames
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
    parser.add_argument("--narration", type=Path, help="Directory with one scene-ID WAV per announcement")
    args = parser.parse_args()
    run(args.guide, args.suite, args.wav, args.timing, args.output, args.font, args.narration)

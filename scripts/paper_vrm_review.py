"""Compare the independent viewer's front shot and verify the motion MP4."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont

from forge import ALPHA, background, compare, contact_sheet
from rig import read_json, write_json


def face_samples(root):
    presets = ("blink", "happy", "surprised", "aa", "ih", "ou", "ee", "oh")
    sheet = Image.new("RGB", (800, 260), "#243247")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=18)
    for index, preset in enumerate(presets):
        with Image.open(root / f"face-{preset}.png") as image:
            face = background(image).crop((145, 151, 335, 250))
        x, y = (index % 4) * 200, (index // 4) * 130
        sheet.paste(face, (x + 5, y + 4))
        draw.text((x + 100, y + 116), preset, fill="white", font=font, anchor="mm")
    sheet.save(root / "expressions.png")


def hair_samples(root):
    entries = (("neutral", "Neutral"), ("hair_tuft", "Root"), ("hair_tuft_mid", "Middle"),
               ("hair_tuft_tip", "Tip"))
    sheet = Image.new("RGB", (800, 174), "#243247")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    for index, (id_, label) in enumerate(entries):
        with Image.open(root / f"hair-{id_}.png") as image:
            crop = background(image).crop((152, 22, 328, 138))
        sheet.paste(crop, (12 + index * 200, 8))
        draw.text((100 + index * 200, 150), label, font=font, fill="white", anchor="mm")
    sheet.save(root / "hair-comparison.png")


def check_turn(root, phase):
    def width(index):
        with Image.open(root / "frames" / f"{index:03d}.png") as image:
            box = image.getchannel("A").point(ALPHA).getbbox()
        return box[2] - box[0] if box else 0

    first, span = phase["start"], phase["count"] - 1
    widths = [width(first + round(fraction * span)) for fraction in (0, .25, .5, .75, 1)]
    if max(widths[1], widths[3]) >= widths[0] * .4 or widths[2] < widths[0] * .85:
        raise RuntimeError(f"Unexpected front/side/back silhouettes: {widths}")
    return widths


def ankle_gap(reference, front, exported):
    """Find stray alpha in the reference-empty space between the ankles."""
    left = exported["reference_joints"]["leftFoot"]
    right = exported["reference_joints"]["rightFoot"]
    meters_to_pixels = front.height / exported["height_of_source_canvas_m"]
    x = round(front.width / 2 + (left[0] + right[0]) * meters_to_pixels / 2)
    y = round(front.height - (left[1] + right[1]) * meters_to_pixels / 2)
    half_width = round(abs(left[0] - right[0]) * meters_to_pixels / 7)
    region = (x - half_width, y - 3, x + half_width, y + 27)
    if reference.getchannel("A").crop(region).getbbox():
        raise RuntimeError(f"Ankle regression region is occupied in the reference: {region}")
    alpha = front.getchannel("A").crop(region)
    stray = alpha.width * alpha.height - alpha.histogram()[0]
    return {"box": region, "nontransparent_pixels": stray}


def main(root, voice=None):
    viewer = read_json(root / "viewer.json")
    frames = viewer["frameCount"]
    fps = viewer["fps"]
    front = Image.open(root / "front.png").convert("RGBA")
    reference = Image.open(root / "reference.png").convert("RGBA").resize(
        front.size, Image.Resampling.LANCZOS)
    scores = compare(reference, front)
    exported = read_json(root / "export.json")
    gap = ankle_gap(reference, front, exported)
    if gap["nontransparent_pixels"]:
        raise RuntimeError(f"Unexpected rendered pixels between the ankles: {gap}")
    comparisons = [
        ("PNG rig, reference pose", reference), ("VRM, reference pose", front),
        ("VRM, default bind pose", Image.open(root / "bind-pose.png")),
        ("VRM, left 15 deg", Image.open(root / "left.png")),
        ("VRM, right 15 deg", Image.open(root / "right.png")),
        ("VRM, wave", Image.open(root / "wave.png")),
    ]
    contact_sheet(comparisons, root / "comparison.png")
    if scores["silhouette_iou"] < .94 or scores["rgb_mae_on_background"] > 3:
        raise RuntimeError(f"Front pose fell outside the comparison gates: {scores}")

    face_samples(root)
    hair_samples(root)
    phases = viewer.get("phases")
    turn_widths = check_turn(root, phases[-1]) if phases else None
    movie = root / "paper-motion.mp4"
    with tempfile.TemporaryDirectory() as temp:
        font = (ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 21)
                if phases else ImageFont.load_default(size=21))
        for index in range(frames):
            with Image.open(root / "frames" / f"{index:03d}.png") as image:
                shot = background(image)
                if phases:
                    bounds = image.getchannel("A").point(ALPHA).getbbox()
                    if bounds and (bounds[0] == 0 or bounds[1] == 0 or
                                   bounds[2] == shot.width or bounds[3] == shot.height):
                        raise RuntimeError(f"Model touches the frame edge at frame {index}")
            canvas = Image.new("RGB", (shot.width, shot.height + 48), "#243247")
            canvas.paste(shot, (0, 48))
            if phases:
                phase = next(p for p in phases if p["start"] <= index < p["start"] + p["count"])
                title = f"{phases.index(phase) + 1:02d} / {len(phases):02d}   {phase['label']}"
            else:
                title = ("Front and oblique views", "Head tilt", "Hand wave")[index * 3 // frames]
            draw = ImageDraw.Draw(canvas)
            draw.text((shot.width // 2, 24), title, font=font, fill="white", anchor="mm")
            if phases and phase["id"] == "speech":
                draw.text((shot.width // 2, canvas.height - 15), "VOICEVOX:ずんだもん",
                          fill="#243247", font=font, anchor="ms")
            canvas.save(Path(temp) / f"{index:03d}.png", compress_level=1)
        command = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-framerate", str(fps), "-i",
                   str(Path(temp) / "%03d.png")]
        if voice:
            path = voice / "zundamon.wav"
            with wave.open(str(path)) as wav:
                sample_rate = wav.getframerate()
                duration = wav.getnframes() / sample_rate
            if abs(duration - viewer["voiceSeconds"]) > .002:
                raise ValueError("Speech WAV and phoneme durations differ")
            delay = round(sample_rate * viewer["speechStartSeconds"])
            command += ["-i", str(path), "-af", f"adelay={delay}S:all=1,apad",
                        "-c:a", "aac", "-b:a", "128k", "-shortest"]
        subprocess.run(command + ["-c:v", "libx264", "-pix_fmt", "yuv420p",
                                  "-crf", "19", "-movflags", "+faststart", str(movie)], check=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(movie), "-f", "null", "-"],
                   check=True)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
         "stream=codec_name,codec_type,nb_read_frames,width,height,avg_frame_rate", "-of", "json", str(movie)],
        text=True))
    streams = {stream["codec_type"]: stream for stream in probe["streams"]}
    stream = streams["video"]
    if int(stream["nb_read_frames"]) != frames or stream["avg_frame_rate"] != f"{fps}/1":
        raise RuntimeError(f"Unexpected video: {stream}")
    if voice and (streams.get("audio", {}).get("codec_name") != "aac" or not int(streams["audio"]["nb_read_frames"])):
        raise RuntimeError("No decoded AAC speech stream")
    if phases:
        hair = next(phase for phase in phases if phase["id"] == "hair")
        detail = root / "hair-detail.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-framerate", str(fps),
                        "-start_number", str(hair["start"]), "-i", str(root / "frames/%03d.png"),
                        "-frames:v", str(hair["count"]),
                        "-filter_complex", f"color=c=0xedf0f6:s=176x116:r={fps}[bg];"
                        "[0:v]crop=176:116:152:22[fg];"
                        "[bg][fg]overlay=shortest=1,scale=704:464:flags=lanczos",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                        "-movflags", "+faststart", str(detail)], check=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(detail),
                        "-f", "null", "-"], check=True)
    write_json(root / "report.json", {"export": exported, "viewer": viewer, "ankle_gap": gap,
                                      "front_comparison": scores, "video": stream, "audio": streams.get("audio"),
                                      "turn_widths_px": turn_widths})


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)

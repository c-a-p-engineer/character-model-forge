"""Compare the independent viewer's front shot and verify the motion MP4."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

from forge import background, compare, contact_sheet
from rig import read_json, write_json


def main(root):
    viewer = read_json(root / "viewer.json")
    frames = viewer["frameCount"]
    fps = viewer["fps"]
    front = Image.open(root / "front.png").convert("RGBA")
    reference = Image.open(root / "reference.png").convert("RGBA").resize(
        front.size, Image.Resampling.LANCZOS)
    scores = compare(reference, front)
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

    movie = root / "paper-motion.mp4"
    with tempfile.TemporaryDirectory() as temp:
        font = ImageFont.load_default(size=21)
        for index in range(frames):
            shot = background(Image.open(root / "frames" / f"{index:03d}.png"))
            canvas = Image.new("RGB", (shot.width, shot.height + 48), "#243247")
            canvas.paste(shot, (0, 48))
            title = ("Front and oblique views", "Head tilt", "Hand wave")[index * 3 // frames]
            ImageDraw.Draw(canvas).text((shot.width // 2, 24), title, font=font, fill="white", anchor="mm")
            canvas.save(Path(temp) / f"{index:03d}.png", compress_level=1)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-framerate", str(fps), "-i",
                        str(Path(temp) / "%03d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "19", "-movflags", "+faststart", str(movie)], check=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(movie), "-f", "null", "-"],
                   check=True)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,nb_read_frames,width,height,avg_frame_rate", "-of", "json", str(movie)], text=True))
    stream, = probe["streams"]
    if int(stream["nb_read_frames"]) != frames or stream["avg_frame_rate"] != f"{fps}/1":
        raise RuntimeError(f"Unexpected video: {stream}")
    write_json(root / "report.json", {"export": read_json(root / "export.json"), "viewer": viewer,
                                      "front_comparison": scores, "video": stream})


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

"""Build review sheets from Keshin2D stills and native deformation grids."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

BG = "#f5f2f6"
INK = "#3b3044"
DEFAULT_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def sheet(images, captions, path, font, columns, cell=(300, 278)):
    rows = (len(images) + columns - 1) // columns
    width, height = cell
    page = Image.new("RGB", (width * columns, height * rows), BG)
    pen = ImageDraw.Draw(page)
    for index, (im, caption) in enumerate(zip(images, captions, strict=True)):
        x, y = index % columns * width, index // columns * height
        plate = Image.new("RGBA", im.size, "white")
        plate.alpha_composite(im.convert("RGBA"))
        thumb = ImageOps.contain(plate.convert("RGB"), (width - 14, height - 36))
        page.paste(thumb, (x + (width - thumb.width) // 2, y + 4))
        pen.text((x + 12, y + height - 25), caption, font=font, fill=INK)
    page.save(path)


def draw_mesh(neutral, payload, path):
    im = neutral.convert("RGBA")
    overlay = Image.new("RGBA", im.size)
    pen = ImageDraw.Draw(overlay)
    view = payload["view"]
    scale = im.height / (2 * view["half"])
    for part in payload["parts"]:
        it = iter(part["positions"])
        vertices = [(im.width / 2 + (x - view["cx"]) * scale,
                     im.height / 2 + (y - view["cy"]) * scale) for x, y in zip(it, it)]
        cols = part["cols"]
        for index, point in enumerate(vertices):
            horizontal = index % cols < cols - 1
            down = index + cols < len(vertices)
            if horizontal:
                pen.line((point, vertices[index + 1]), fill=(64, 31, 163, 86))
            if down:
                pen.line((point, vertices[index + cols]), fill=(64, 31, 163, 86))
            if horizontal and down:
                pen.line((vertices[index + 1], vertices[index + cols]), fill=(15, 127, 190, 60))
    im.alpha_composite(overlay)
    im.save(path)


def review(model, render, out, font=DEFAULT_FONT, video=None):
    out.mkdir(parents=True, exist_ok=True)
    label_font = ImageFont.truetype(font, 16)

    def open_shot(name):
        return Image.open(render / (name + ".png"))

    neutral = open_shot("neutral")
    plate = Image.open(model / "reference-plate.png")
    sheet([plate, neutral], ["添付を参照して生成した腰上素材", "Keshin2Dモデルの正面"],
          out / "reference-comparison.png", label_font, 2, (420, 430))
    directions = ("upper-left", "up", "upper-right", "left", "neutral", "right",
                  "lower-left", "down", "lower-right")
    sheet([open_shot(n) for n in directions],
          ("左上", "上", "右上", "左", "正面", "右", "左下", "下", "右下"),
          out / "directions.png", label_font, 3)
    expressions = ["expression-" + str(n) for n in range(1, 6)]
    vowels = ["vowel-" + n for n in "aiueo"]
    portraits = [open_shot(n).crop((105, 10, 495, 425)) for n in expressions + vowels]
    sheet(portraits, ("笑顔", "怒り", "困惑", "ジト目", "驚き", "あ", "い", "う", "え", "お"),
          out / "expressions-and-vowels.png", label_font, 5, (210, 248))
    sheet([open_shot(n) for n in ("detail", "blink", "gaze", "tilt")],
          ("目と髪の拡大", "まばたき", "視線", "首の傾き"),
          out / "face-detail.png", label_font, 2)
    draw_mesh(neutral, json.loads((render / "mesh.json").read_text()), out / "deformation-grid.png")
    layers = json.loads((model / "model.json").read_text())["layers"]
    sheet([Image.open(model / "parts" / layer["src"]) for layer in layers],
          [layer["name"] for layer in layers], out / "parts-atlas.png", label_font, 6, (152, 133))
    if video:
        times = (0.2, 1.5, 3.4, 4.3, 6.5, 8.2, 10.5, 11.7)
        with tempfile.TemporaryDirectory() as directory:
            frames = []
            for index, time in enumerate(times):
                frame = Path(directory) / f"{index}.png"
                subprocess.run(["ffmpeg", "-v", "error", "-ss", str(time), "-i", str(video),
                                "-frames:v", "1", str(frame)], check=True)
                with Image.open(frame) as image:
                    frames.append(image.copy())
        sheet(frames, [f"{time:.1f} 秒" for time in times], out / "decoded-video.png",
              label_font, 4, (220, 218))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("model", "render", "out"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--font", default=DEFAULT_FONT)
    cli.add_argument("--video", type=Path, help="decode review frames from the 12-second demo")
    review(**vars(cli.parse_args()))

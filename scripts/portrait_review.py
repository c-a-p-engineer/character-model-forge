"""Compare frontal portraits in the baseline viewport; measure visible pigment per eye."""
import argparse
from collections import deque
import json
from pathlib import Path

from PIL import Image, ImageDraw


def anchors(points, size):
    if len(points) != 2:
        raise ValueError("Supply two eye centres in screen-left to screen-right order")
    for x, y in points:
        if not (0 <= x < size[0] and 0 <= y < size[1]):
            raise ValueError("Eye centre outside its portrait")
    if points[1][0] <= points[0][0]:
        raise ValueError("Eye centres must have increasing x coordinates")
    return points


def register(art, viewport, guide):
    left, right = anchors(guide["art_eyes"], art.size)
    first, second = anchors(guide["baseline_eyes"], viewport)
    scale = (second[0] - first[0]) / (right[0] - left[0])
    dx, dy = [(first[i] + second[i] - scale * (left[i] + right[i])) / 2 for i in (0, 1)]
    registered = art.transform(viewport, Image.Transform.AFFINE,
                               (1 / scale, 0, -dx / scale, 0, 1 / scale, -dy / scale),
                               Image.Resampling.BICUBIC)
    return registered, {"scale": scale, "translation_px": [dx, dy]}


def pigment_mask(crop, pigment):
    start, end = pigment["hue_degrees"]
    sat, value = pigment["min_saturation"], pigment["min_value"]
    if not (0 <= start <= 360 and 0 <= end <= 360 and 0 <= sat <= 1 and 0 <= value <= 1):
        raise ValueError("Hue limits are degrees (0..360); saturation and value are 0..1")
    pixels = []
    hue_band, sat_band, value_band = crop.convert("RGB").convert("HSV").split()
    for h, s, v, a in zip(hue_band.tobytes(), sat_band.tobytes(), value_band.tobytes(),
                          crop.getchannel("A").tobytes()):
        hue = h * 360 / 255
        in_hue = start <= hue <= end if start <= end else hue >= start or hue <= end
        pixels.append(255 if a >= 128 and in_hue and s >= sat * 255 and v >= value * 255 else 0)
    mask = Image.new("L", crop.size)
    mask.putdata(pixels)
    return mask


def largest_region(mask):
    """Four-connected pigment; do not bridge lids, glints or surrounding hair."""
    width, height = mask.size
    remaining = bytearray(mask.tobytes())
    largest = []
    for index in range(len(remaining)):
        if not remaining[index]:
            continue
        group = []
        pending = deque([index])
        remaining[index] = 0
        while pending:
            p = pending.popleft()
            group.append(p)
            x, y = p % width, p // width
            for nx, ny in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if 0 <= nx < width and 0 <= ny < height:
                    q = ny * width + nx
                    if remaining[q]:
                        remaining[q] = 0
                        pending.append(q)
        if len(group) > len(largest):
            largest = group
    selected = bytearray(width * height)
    for p in largest:
        selected[p] = 255
    return Image.frombytes("L", mask.size, bytes(selected)), len(largest)


def measure(im, box, pigment):
    x, y, r, b = box
    if not all(type(n) is int for n in box) or not (0 <= x < r <= im.width and 0 <= y < b <= im.height):
        raise ValueError("Eye ROI must be a nonempty integer pixel box inside the viewport")
    mask, area = largest_region(pigment_mask(im.crop(box), pigment))
    bounds = mask.getbbox()
    result = {"area_px": area, "bounds_px": None, "width_px": 0, "height_px": 0, "touches_roi": False}
    if bounds:
        left, top, right, bottom = bounds
        result.update(bounds_px=[x+left, y+top, x+right, y+bottom],
                      width_px=right-left, height_px=bottom-top,
                      touches_roi=left == 0 or top == 0 or right == mask.width or bottom == mask.height)
    return result, mask


def review(art, baseline, candidate, guide):
    if candidate.size != baseline.size:
        raise ValueError("Baseline and candidate must have the same viewport dimensions")
    if set(guide["eye_boxes"]) != {"screen_left", "screen_right"}:
        raise ValueError("Specify a screen_left and a screen_right eye ROI")
    art, transform = register(art.convert("RGBA"), baseline.size, guide)
    width, height = baseline.size
    boxes = guide["eye_boxes"]
    report = {"art_to_viewport": transform, "viewport": list(baseline.size),
              "eye_boxes": boxes, "pigment": guide["pigment"], "images": {}}
    # Top row is unmarked to preserve the first impression. Below it, show the
    # measured pigment on the corresponding crop so occlusion and false hits are visible.
    tiles = []
    for label, im in (("Reference", art), ("Baseline", baseline), ("Candidate", candidate)):
        im = im.convert("RGBA")
        rgb = Image.new("RGBA", im.size, "#f6f4f4")
        rgb.alpha_composite(im)
        marked = rgb.convert("RGB")
        eyes = {}
        for eye, box in boxes.items():
            metric, mask = measure(im, box, guide["pigment"])
            eyes[eye] = metric
            marked.paste("#19aa93", box, mask)
            ImageDraw.Draw(marked).rectangle((box[0],box[1],box[2]-1,box[3]-1), outline="#85567b")
        report["images"][label.lower()] = eyes
        tiles.append((label, rgb, marked))
    crop = (min(b[0] for b in boxes.values()), min(b[1] for b in boxes.values()),
            max(b[2] for b in boxes.values()), max(b[3] for b in boxes.values()))
    sheet = Image.new("RGB", (3 * width, 26 + height + crop[3] - crop[1]), "#f6f4f4")
    for index, (label, rgb, marked) in enumerate(tiles):
        x = index * width
        ImageDraw.Draw(sheet).text((x+3, 5), label, fill="#322b36")
        sheet.paste(rgb.convert("RGB"), (x, 26))
        sheet.paste(marked.crop(crop), (x + (width - crop[2] + crop[0]) // 2, 26 + height))
    return report, sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("guide", "art", "baseline", "candidate", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    guide = json.loads(args.guide.read_text())
    with Image.open(args.art) as art, Image.open(args.baseline) as base, Image.open(args.candidate) as candidate:
        report, sheet = review(art, base, candidate, guide)
    args.output.mkdir(parents=True, exist_ok=False)
    sheet.save(args.output / "portrait.png")
    (args.output / "measurements.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

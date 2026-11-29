"""Extract annotated semantic parts and matched rectangular controls."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def extract(image, spec):
    mask = Image.new("L", image.size)
    draw = ImageDraw.Draw(mask)
    for area, fill in (("include", 255), ("exclude", 0)):
        for polygon in spec.get(area, []):
            draw.polygon([tuple(point) for point in polygon], fill=fill)
    alpha = image.getchannel("A")
    semantic = ImageChops.multiply(alpha, mask)
    bounds = semantic.point(lambda a: 255 if a >= 128 else 0).getbbox()
    if bounds is None:
        raise ValueError("Annotation did not select opaque artwork")
    margin = max(2, round(max(bounds[2] - bounds[0], bounds[3] - bounds[1]) * 0.06))
    x0, y0, x1, y1 = bounds
    crop = (max(0, x0 - margin), max(0, y0 - margin),
            min(image.width, x1 + margin), min(image.height, y1 + margin))
    rectangle = image.crop(crop)
    part = rectangle.copy()
    part.putalpha(semantic.crop(crop))
    return part, rectangle, crop, bounds


def build(views, annotations, output):
    spec = json.loads(annotations.read_text())
    references = json.loads(views.read_text())
    output.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, parts in spec.items():
        reference = references[name]
        source = views.parent / reference["image"]
        with Image.open(source) as original:
            image = original.convert("RGBA")
        crown = reference["landmarks"]["crown"]
        height = reference["landmarks"]["floor"][1] - crown[1]
        if height <= 0:
            raise ValueError("Invalid crown and floor landmarks")
        manifest[name] = {"source": source.name, "image_size": image.size, "height_px": height,
                          "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                          "registration": reference["landmarks"], "parts": {},
                          **{key: reference[key] for key in ("facing", "depth_axis_x") if key in reference}}
        for part, annotation in parts.items():
            single, rectangle, crop, bounds = extract(image, annotation)
            folder = output / name / part
            folder.mkdir(parents=True, exist_ok=True)
            single.save(folder / "mask.png")
            rectangle.save(folder / "crop.png")
            anchor = annotation["anchor"]
            manifest[name]["parts"][part] = {
                "source_crop_xyxy": crop, "source_foreground_xyxy": bounds,
                "anchor_source_xy": anchor, "anchor_crop_xy": [anchor[0] - crop[0], anchor[1] - crop[1]],
                "foreground_ratio_to_body_height": [(bounds[2] - bounds[0]) / height,
                                                     (bounds[3] - bounds[1]) / height],
            }
    (output / "parts.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("views", "annotations", "output"):
        cli.add_argument(name, type=Path)
    build(**vars(cli.parse_args()))

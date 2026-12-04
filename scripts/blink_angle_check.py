"""Compare matched RGBA open/blink renders, using eye boxes per camera angle."""
import argparse
import json
from pathlib import Path

from PIL import Image

from portrait_review import pigment_mask


def examine(baseline_open, candidate_open, candidate_closed, boxes, pigment):
    frames = [im.convert("RGBA") for im in
              (baseline_open, candidate_open, candidate_closed)]
    w, h = frames[0].size
    if any(im.size != (w, h) for im in frames) or not boxes:
        raise ValueError("Use three equal viewports and at least one visible-eye box")
    eyes = []
    for x0, y0, x1, y1 in boxes:
        if not 0 <= x0 < x1 <= w or not 0 <= y0 < y1 <= h:
            raise ValueError("Visible-eye box outside viewport")
        box = (x0, y0, x1, y1)
        base_px, open_px, residual_px = [
            pigment_mask(im.crop(box), pigment).histogram()[255] for im in frames
        ]
        eyes.append({"baseline_open_px": base_px, "candidate_open_px": open_px,
                     "closed_residual_px": residual_px,
                     "residual_fraction": residual_px / open_px if open_px else None})
    return {"open_rgba_identical": frames[0].tobytes() == frames[1].tobytes(),
            "eyes": eyes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    if not manifest["angles"]:
        raise ValueError("No camera angles supplied")
    results = {}
    for angle, view in manifest["angles"].items():
        images = []
        for key in ("baseline_open", "candidate_open", "candidate_closed"):
            with Image.open(args.manifest.parent / view[key]) as im:
                images.append(im.convert("RGBA"))
        results[angle] = examine(*images, view["eye_boxes"], manifest["pigment"])
    print(json.dumps({"scope": "Only supplied matching angles and eye boxes",
                      "angles": results}, indent=2))


if __name__ == "__main__":
    main()

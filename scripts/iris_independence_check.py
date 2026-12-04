"""Measure iris displacement and remaining pigment after disabling iris meshes."""
import argparse
import json
from pathlib import Path

from PIL import Image
from portrait_review import pigment_mask


def measure(images, boxes, pigment):
    if not boxes or len(images) != 4:
        raise ValueError("Use neutral, left, right and hidden renders plus visible-eye boxes")
    w,h = images[0].size
    if any(im.size != (w,h) for im in images):
        raise ValueError("Viewports must match")
    out = []
    for x0, y0, x1, y1 in boxes:
        if not 0 <= x0 < x1 <= w or not 0 <= y0 < y1 <= h:
            raise ValueError("Eye box outside viewport")
        result = {}
        for key, im in zip(("neutral","left","right","hidden"),images):
            m = pigment_mask(im.convert("RGBA").crop((x0,y0,x1,y1)),pigment)
            xs = [x0 + i % m.width for i,p in enumerate(m.tobytes()) if p]
            result[key] = {"pixels": len(xs), "mean_x": sum(xs)/len(xs) if xs else None}
        a,b = result["left"]["mean_x"],result["right"]["mean_x"]
        result["screen_right_minus_left_px"] = b-a if a is not None and b is not None else None
        out.append(result)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    args=ap.parse_args()
    source = json.loads(args.manifest.read_text())
    images = []
    for k in ("neutral","left","right","hidden"):
        with Image.open(args.manifest.parent / source[k]) as im:
            images.append(im.convert("RGBA"))
    print(json.dumps({"eyes":measure(images,source["eye_boxes"],source["pigment"])},indent=2))


if __name__=="__main__":
    main()

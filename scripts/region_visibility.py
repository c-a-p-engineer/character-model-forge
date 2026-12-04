"""Count visible tagged material pixels in matched depth-tested debug renders."""
import argparse
import json
from pathlib import Path

from PIL import Image


def report(before, after, crop=None):
    """Magenta must be unique to the tagged region; use opaque debug frames."""
    a, b = [im.convert("RGB") for im in (before, after)]
    if a.size != b.size:
        raise ValueError("Matched renders must have equal viewports")
    if crop:
        x, y, r, t = crop
        if not 0 <= x < r <= a.width or not 0 <= y < t <= a.height:
            raise ValueError("Crop must be inside the matched viewport")
        a, b = [im.crop(crop) for im in (a, b)]
    def count(im):
        return sum(r > 200 and b > 200 and g < 35 for r, g, b in (im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()))
    old, new = count(a), count(b)
    return {"baseline_px": old, "candidate_px": new, "delta_px": new - old,
            "relative_delta": (new - old) / old if old else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path, help="JSON array of matched frame pairs")
    args = p.parse_args()
    rows = json.loads(args.manifest.read_text())
    if not rows:
        raise ValueError("Supply at least one matched frame pair")
    result = []
    for row in rows:
        with (Image.open(args.manifest.parent / row["baseline"]) as a,
              Image.open(args.manifest.parent / row["candidate"]) as b):
            result.append({"frame": row["frame"], **report(a, b, row.get("crop"))})
    print(json.dumps({"scope": "Tagged screen-space coverage, not collision depth",
                      "frames": result}, indent=2))


if __name__ == "__main__":
    main()

"""Locked-view geometry and appearance metrics; no camera fitting or image warping."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def read_image(path, mask_path=None, threshold=127):
    with Image.open(path) as im:
        bands = im.getbands()
        rgb = np.asarray(im.convert("RGB"))
        if mask_path is None:
            if "A" not in bands:
                raise ValueError(f"{path}: explicit foreground mask or RGBA alpha required")
            mask = np.asarray(im.getchannel("A")) > threshold
        else:
            mask = read_mask(mask_path, im.size, threshold)
    if not mask.any():
        raise ValueError(f"{path}: empty foreground mask")
    return rgb, mask


def read_mask(path, size, threshold=127):
    with Image.open(path) as im:
        if im.size != size or im.mode not in ("L", "1"):
            raise ValueError(f"{path}: full-size grayscale mask required")
        return np.asarray(im.convert("L")) > threshold


def lab(rgb):
    return cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def boundaries(mask):
    u = mask.astype(np.uint8)
    return (u - cv2.erode(u, np.ones((3, 3), dtype=np.uint8),
                          borderType=cv2.BORDER_CONSTANT, borderValue=0)) > 0


def distances(a, b):
    """Symmetric boundary sample distance in pixels. Empty boundaries are unknown."""
    ea, eb = boundaries(a), boundaries(b)
    if not ea.any() or not eb.any():
        return None
    da = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    db = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    d = np.concatenate([da[eb], db[ea]])
    return {"symmetric_mean_px": float(d.mean()), "symmetric_p95_px": float(np.quantile(d, .95))}


def metric(a, b, delta):
    both, either = a & b, a | b
    nr, nc, overlap, union = map(lambda m: int(m.sum()), (a, b, both, either))
    return {
        "mask_iou": overlap / union if union else None,
        "reference_pixels": nr, "candidate_pixels": nc, "overlap_pixels": overlap,
        "reference_only_pixels": nr - overlap, "candidate_only_pixels": nc - overlap,
        "reference_overlap_fraction": overlap / nr if nr else None,
        "overlap_deltaE76_mean": float(delta[both].mean()) if overlap else None,
        "boundary_distance": distances(a, b),
    }


def _box(box, shape):
    h, w = shape
    if (not isinstance(box, list) or len(box) != 4
            or any(type(v) is not int for v in box)):
        raise ValueError("box_xyxy must have four integer half-open bounds")
    x, y, r, b = box
    if not (0 <= x < r <= w and 0 <= y < b <= h):
        raise ValueError("box_xyxy outside locked viewport")
    return slice(y, b), slice(x, r)


def _point(pt, shape):
    if not isinstance(pt, list) or len(pt) != 2 or any(type(v) not in (float, int) for v in pt):
        raise ValueError("landmark must be a numeric [x,y] pair")
    xy = np.asarray(pt, dtype=float)
    h, w = shape
    if not np.isfinite(xy).all() or not (0 <= xy[0] < w and 0 <= xy[1] < h):
        raise ValueError("landmark outside locked viewport")
    return xy


def compare(ref, cand, config=None, config_dir=Path("."), threshold=127):
    rgb_a, a = ref
    rgb_b, b = cand
    if a.shape != b.shape or rgb_a.shape != rgb_b.shape:
        raise ValueError("viewport mismatch: use locked matched dimensions, never auto-resize")
    delta = np.linalg.norm(lab(rgb_a) - lab(rgb_b), axis=2)
    h, w = a.shape
    out = {"viewport_px": [w, h], "opencv_version": cv2.__version__,
           "alpha_threshold": threshold, "geometry": metric(a, b, delta),
           "regions": {}, "landmarks": {}}
    c = {} if config is None else config
    if not isinstance(c, dict) or not isinstance(c.get("regions", []), list) or not isinstance(c.get("landmarks", {}), dict):
        raise ValueError("config must contain regions array and landmarks object")
    for r in c.get("regions", []):
        if not isinstance(r, dict):
            raise ValueError("region must be an object")
        name = r["name"]
        if not isinstance(name, str) or not name or name in out["regions"]:
            raise ValueError("duplicate or missing region name")
        sl = _box(r.get("box_xyxy", [0, 0, w, h]), a.shape)
        ra, rb = r.get("reference_mask"), r.get("candidate_mask")
        if bool(ra) != bool(rb):
            raise ValueError("semantic masks must be supplied as a pair")
        if ra:
            ma = read_mask(config_dir / ra, (w, h), threshold)
            mb = read_mask(config_dir / rb, (w, h), threshold)
            row = metric((ma & a)[sl], (mb & b)[sl], delta[sl])
            row["kind"] = "explicit_part_mask"
        else:
            row = metric(a[sl], b[sl], delta[sl])
            row["kind"] = "foreground_roi_not_part_mask"
        # ROI crop borders contribute boundary samples. This is diagnostic, not an
        # anatomical seam measurement, and should be compared with the same ROI.
        row["box_xyxy"] = r.get("box_xyxy", [0, 0, w, h])
        out["regions"][name] = row
    for name, p in c.get("landmarks", {}).items():
        if not isinstance(p, dict):
            raise ValueError("landmark entry must be an object")
        pa = _point(p["reference"], a.shape); pb = _point(p["candidate"], a.shape)
        d = pb - pa
        out["landmarks"][name] = {"distance_px": float(np.linalg.norm(d)), "dx_px": float(d[0]), "dy_px": float(d[1])}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference", type=Path)
    ap.add_argument("candidate", type=Path)
    ap.add_argument("--reference-mask", type=Path)
    ap.add_argument("--candidate-mask", type=Path)
    ap.add_argument("--regions", type=Path, help="Optional JSON; ROI bounds, paired part masks and landmark pairs")
    ap.add_argument("--alpha-threshold", type=int, choices=range(0, 255), default=127, metavar="0..254")
    ap.add_argument("--output", type=Path, help="JSON; stdout if omitted")
    args = ap.parse_args()
    try:
        ref = read_image(args.reference, args.reference_mask, args.alpha_threshold)
        cand = read_image(args.candidate, args.candidate_mask, args.alpha_threshold)
        cfg = json.loads(args.regions.read_text()) if args.regions else {}
        out = compare(ref, cand, cfg, args.regions.parent if args.regions else Path("."), args.alpha_threshold)
        result = json.dumps(out, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(result)
        else:
            print(result, end="")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()

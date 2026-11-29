"""Select licensed avatar parts from transparent stylized reference images."""
import argparse
import colorsys
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median

from PIL import Image

ALPHA = 200


def sample_view(path):
    with Image.open(path) as original:
        rgba = original.convert("RGBA")
    alpha = rgba.getchannel("A").point(lambda x: 255 if x >= ALPHA else 0)
    box = alpha.getbbox()
    if box is None or alpha.getextrema()[0] == 255:
        raise ValueError(f"An isolated transparent character is required: {path}")
    cropped = rgba.crop(box)
    cropped.thumbnail((384, 384), Image.Resampling.LANCZOS)
    return cropped, box


def head_boundary(image):
    """Find the first sustained narrowing below the crown."""
    width, height = image.size
    mask = image.getchannel("A").point(lambda x: 255 if x >= ALPHA else 0)
    spans = []
    for y in range(height):
        box = mask.crop((0, y, width, y + 1)).getbbox()
        spans.append(box[2] - box[0] if box else 0)
    # Median smoothing suppresses single-row holes and alpha fringes.
    profile = [median(spans[max(0, y-2):y+3]) for y in range(height)]
    peak = 0
    for y in range(round(height*.08), round(height*.56)):
        span = profile[y]
        peak = max(peak, span)
        if y < height*.15 or peak < width*.28 or span > .52*peak:
            continue
        short_window = profile[y:y+max(4,round(height*.033))]
        if median(short_window) < .65*peak:
            return y + short_window.index(min(short_window))
    return None


def rgb_samples(image, region):
    width, height = image.size
    left, top, right, bottom = region
    channels = iter(image.crop((round(left*width), round(top*height),
                                round(right*width), round(bottom*height))).tobytes())
    for r,g,b,a in zip(channels,channels,channels,channels,strict=True):
        if a >= ALPHA:
            yield r,g,b


def dominant(colors):
    if not colors:
        return None
    bins = Counter(tuple(channel//24 for channel in color) for color in colors)
    largest, _ = bins.most_common(1)[0]
    target = [color for color in colors if tuple(channel//24 for channel in color) == largest]
    return [round(median(channel)) for channel in zip(*target,strict=True)]


def iris_color(head):
    sides = []
    for left,right in ((.21,.49), (.51,.79)):
        samples = []
        for rgb in rgb_samples(head,(left,.57,right,.88)):
            hue,saturation,value = colorsys.rgb_to_hsv(*(v/255 for v in rgb))
            if saturation >= .48 and .26 <= value <= .94:
                samples.append((int(hue*12)%12,rgb))
        sides.append(samples)
    histograms = [Counter(h for h,_ in side) for side in sides]
    overlap = histograms[0] & histograms[1]
    if not overlap or overlap.most_common(1)[0][1] < 6:
        return None
    hue, _ = overlap.most_common(1)[0]
    matching = [rgb for side in sides for h,rgb in side if h == hue]
    # Eyelash ink can have the same hue. Sample the brighter iris pigment.
    brightness = sorted(max(rgb) for rgb in matching)
    cutoff = brightness[round(.67*(len(brightness)-1))]
    return dominant([rgb for rgb in matching if max(rgb) >= cutoff])


def hair_color(head):
    samples = list(rgb_samples(head,(.12,.24,.88,.52)))
    # Avoid specular whites. The region must still include dark hair.
    colors = [rgb for rgb in samples if max(rgb) < 250 or max(rgb)-min(rgb) > 32]
    return dominant(colors)


def silhouette_asymmetry(head):
    """Difference between the head mask and its horizontal reflection."""
    mask = head.getchannel("A").point(lambda x: 255 if x >= ALPHA else 0)
    box = mask.getbbox()
    left,top,right,bottom = box
    # The lower hair silhouette carries much of a cut's asymmetry.
    mask = mask.crop((left,round(top+(bottom-top)*.48),right,round(top+(bottom-top)*.88)))
    a = mask.tobytes()
    b = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
    union = sum(bool(x or y) for x,y in zip(a,b,strict=True))
    return sum(x != y for x,y in zip(a,b,strict=True))/union if union else None


def linear(rgb):
    if rgb is None:
        return None
    values = (value/255 for value in rgb)
    return [round(value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4,5)
            for value in values]


def evaluate_view(path):
    image,box = sample_view(path)
    hem = head_boundary(image)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    info = {"file": path.name, "sha256": digest, "alpha_bbox": box,
            "head_fraction": round(hem/image.height,5) if hem is not None else None}
    return image,hem,info


def select(front, catalog, side=None, rear=None):
    image,hem,front_info = evaluate_view(front)
    evidence = {"front": front_info}
    if hem is not None:
        region = image.crop((0, 0, image.width, hem))
        bounds = region.getchannel("A").point(lambda x: 255 if x >= ALPHA else 0).getbbox()
        head = region.crop(bounds)
        hair = hair_color(head)
        iris = iris_color(head)
        asymmetry = silhouette_asymmetry(head)
    else:
        hair = iris = asymmetry = None
    # Only front evidence may set the silhouette; assistants are checked as
    # supporting evidence since illustrations need not be orthographic.
    for role,path in (("side",side),("rear",rear)):
        if path is None:
            continue
        _,_,info = evaluate_view(path)
        measured = info["head_fraction"]
        front_size = front_info["head_fraction"]
        info["head_fraction_consistent"] = (
            measured is not None and front_size is not None and abs(measured-front_size) <= .08)
        evidence[role] = info

    base = catalog["base"]
    if base.get("license") != "CC0" or not base.get("license_source"):
        raise ValueError("Base needs reviewed per-asset CC0 evidence")
    eligible = [
        part for part in catalog["hair_options"]
        if part.get("license") == "CC0" and part.get("license_source")
        and part.get("compatible_base") == base["id"]
    ]
    native = next((part for part in eligible if part.get("native")), None)
    if native is None:
        raise ValueError("Catalog needs a licensed native hair fallback")
    # Swaps carry an integration penalty. Require actual asymmetry evidence
    # before preferring a profile whose directionality will alter the face.
    ranking = [{"id": part["id"],
                "cost": round(abs(part["silhouette_asymmetry"]-asymmetry) + (0 if part.get("native") else .065),5)}
               for part in eligible] if asymmetry is not None else []
    ranking.sort(key=lambda item: (item["cost"], item["id"]))
    chosen = next(part for part in eligible if part["id"] == ranking[0]["id"]) if ranking else native
    fraction = front_info["head_fraction"]
    config = {
        "reference": front.stem, "target_height_m": 1.60,
        "head_fraction": round(min(.44,max(.20,fraction)),4) if fraction is not None else .30,
        "head_width_scale": round(min(1.65,max(1.,1.+2.3*((fraction or .30)-.15))),4),
        "hair_tint_linear": linear(hair), "iris_tint_linear": linear(iris),
        "base": base["asset"], "normalize_mtoon": True, "build_mode": "B" if chosen.get("native") else "C",
        "selected_hair": chosen["id"], "references": evidence,
        "appearance_evidence": {"hair_srgb": hair, "iris_srgb": iris, "asymmetry": asymmetry},
        "hair_ranking": ranking,
        "unresolved": ["clothing", "shoes", "inner_hair_color", "cowlick"],
    }
    if not chosen.get("native"):
        config["hair_part"] = chosen["asset"]
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("front","catalog","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--side",type=Path)
    parser.add_argument("--rear",type=Path)
    args = parser.parse_args()
    result = select(args.front,json.loads(args.catalog.read_text()),args.side,args.rear)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2) + "\n")


if __name__ == "__main__":
    main()

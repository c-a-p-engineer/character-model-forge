"""Compare a neural mesh with a Forge avatar using matched Blender stills."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

from forge import contact_sheet
from hybrid_review import structure

VIEWS = ("front", "quarter", "side", "back")


def image(path):
    with Image.open(path) as source:
        return source.convert("RGBA")


def overlap(left, right):
    if left.size != right.size:
        raise ValueError("Silhouettes must use the same capture dimensions")
    first, second = left.getchannel("A"), right.getchannel("A")
    intersection = union = 0
    for a, b in zip(first.getdata(), second.getdata(), strict=True):
        intersection += a >= 128 and b >= 128
        union += a >= 128 or b >= 128
    return round(intersection / union, 4) if union else None


def normalize_silhouette(frame):
    alpha = frame.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
    bounds = alpha.getbbox()
    if bounds is None:
        raise ValueError("Silhouette is empty")
    cropped = alpha.crop(bounds)
    size = (round(cropped.width * 300 / cropped.height), 300)
    resized = cropped.resize(size, Image.Resampling.NEAREST)
    canvas = Image.new("L", (480, 320))
    canvas.paste(resized, ((canvas.width - resized.width) // 2, 10))
    return canvas


def compare_reference_envelopes(manifest, args):
    data = json.loads(manifest.read_text())
    scores = {}
    overlay = []
    for key, view in (("front", "front"), ("side", "side"), ("rear", "back")):
        reference = data[key]
        drawing = image(manifest.parent / reference["image"])
        if view == "side" and reference.get("facing") == "right":
            drawing = ImageOps.mirror(drawing)
        guide = normalize_silhouette(drawing)
        scores[key] = {}
        for label, folder in (("TripoSR", args.neural), ("Forge G", args.forge)):
            candidate = normalize_silhouette(image(folder / f"clay-{view}.png"))
            common = ImageChops.multiply(guide, candidate)
            union = ImageChops.lighter(guide, candidate)
            band = (0, 10, 480, 118)
            scores[key][label] = {
                "full_iou": round(common.histogram()[255] / union.histogram()[255], 4),
                "upper_36pct_iou": round(common.crop(band).histogram()[255] /
                                         union.crop(band).histogram()[255], 4),
            }
            layers = Image.new("RGBA", guide.size, "#eef0f3")
            layers.paste("#2aaea2", (0, 0), guide)
            layers.paste("#eb8864", (0, 0), candidate)
            layers.paste("#544389", (0, 0), common)
            overlay.append((f"{view} | {label}", layers))
    contact_sheet(overlay, args.out / "reference-envelopes.png", columns=2, cell_size=(380, 280))
    return scores


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("neural", "forge", "art", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--forge-npr", type=Path,
                     help="Optional existing three-vrm reference renders and VRM")
    cli.add_argument("--references", type=Path, help="Original front, side and rear view manifest")
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for mode, filename in (("clay", "geometry-angles.png"), ("head", "head-angles.png")):
        pictures = [(f"{label} | {view}", image(folder / f"{mode}-{view}.png"))
                    for label, folder in (("TripoSR", args.neural), ("Forge G", args.forge))
                    for view in VIEWS]
        contact_sheet(pictures, args.out / filename, columns=4, cell_size=(310, 340))

    art = image(args.art)
    bounds = art.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0).getbbox()
    comparison = [("Original", art.crop(bounds))]
    comparison.extend((f"TripoSR | vertex color | {view}",
                       image(args.neural / f"vertex-{view}.png")) for view in VIEWS)
    if args.forge_npr:
        comparison.extend((f"Forge G | MToon | {label}", image(args.forge_npr / f"{name}.png"))
                          for name, label in (("full", "front"), ("side", "side"), ("rear", "back")))
    contact_sheet(comparison, args.out / "design-and-color.png", columns=4, cell_size=(310, 365))
    styles = [("TripoSR | Clay", image(args.neural / "clay-quarter.png")),
              ("TripoSR | vertex color (flat)", image(args.neural / "vertex-quarter.png")),
              ("TripoSR | wire", image(args.neural / "wire-quarter.png")),
              ("Forge G | wire", image(args.forge / "wire-quarter.png"))]
    if args.forge_npr:
        styles.extend((f"Forge G | {label} (head)", image(args.forge_npr / f"{name}.png"))
                      for name, label in (("clay", "Clay"), ("unlit", "Unlit"), ("quarter", "MToon")))
    contact_sheet(styles, args.out / "materials-and-wire.png", columns=4, cell_size=(310, 335))

    report = json.loads((args.neural / "inference.json").read_text())
    report["silhouette_iou_with_forge"] = {
        mode: {view: overlap(image(args.neural / f"{mode}-{view}.png"),
                             image(args.forge / f"{mode}-{view}.png")) for view in VIEWS}
        for mode in ("clay", "head")
    }
    if args.references:
        report["held_out_reference_envelopes"] = compare_reference_envelopes(args.references, args)
    if args.forge_npr:
        report["forge_baseline"] = structure(args.forge_npr / "stylized-avatar.vrm")
    (args.out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

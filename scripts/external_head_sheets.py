"""Lay out rendered head-study previews at the same displayed scale."""

import argparse
from pathlib import Path

from PIL import Image

from forge import contact_sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("illustration", type=Path)
    parser.add_argument("--head-fraction", type=float, required=True,
                        help="Crop the foreground bounding box to this top fraction for the portrait")
    args = parser.parse_args()
    if not 0 < args.head_fraction <= 1:
        parser.error("--head-fraction must be in (0, 1]")

    labels = ("A-forge", "B-vivi-fit", "C-aniforge", "D-hybrid", "R-vivi")
    angles = ("front", "quarter", "side", "rear-quarter", "back")
    load = lambda label, view: Image.open(args.study / label / f"{view}.png").convert("RGBA")
    contact_sheet(
        [(f"{label} | {view}", load(label, view)) for label in labels for view in angles],
        args.study / "five-view-comparison.png", columns=len(angles), cell_size=(254, 272),
    )
    photo = Image.open(args.illustration).convert("RGBA")
    x0, y0, x1, y1 = photo.getbbox()
    portrait = photo.crop((x0, y0, x1, y0 + round((y1 - y0) * args.head_fraction)))
    contact_sheet(
        [("Original | head crop", portrait), *((label, load(label, "front")) for label in labels)],
        args.study / "original-and-fronts.png", columns=3, cell_size=(310, 325),
    )
    diagnostics = ("clay-front", "clay-quarter", "clay-side", "wire-quarter")
    contact_sheet(
        [(f"{label} | {view}", load(label, view)) for label in labels[:3] for view in diagnostics],
        args.study / "geometry-comparison.png", columns=len(diagnostics), cell_size=(254, 272),
    )
    contact_sheet(
        [("D | neutral", load("D-hybrid", "front")),
         ("D | blink", load("D-expressions", "blink")),
         ("D | vowel A", load("D-expressions", "a"))],
        args.study / "expression-comparison.png", columns=3, cell_size=(320, 340),
    )


if __name__ == "__main__":
    main()

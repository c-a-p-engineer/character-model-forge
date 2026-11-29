"""Package comparable scans of the four-head likeness checkpoint."""
import argparse
import json
from pathlib import Path

from PIL import Image

from forge import compare, contact_sheet
from hybrid_review import structure
from modular_avatar_review import image, video
from stylized_reference_finish import shirt_sample


def crop(frame):
    mask = frame.getchannel("A").point(lambda n: 255 if n >= 200 else 0)
    return frame.crop(mask.getbbox())


def aligned(frame):
    frame = crop(frame)
    frame = frame.resize((round(frame.width/frame.height*400),400),Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA",(470,400))
    canvas.paste(frame,((canvas.width-frame.width)//2,0))
    return canvas


def shirt_delta(art, render):
    pixels = []
    known = 0
    for y in range(round(.37*art.height),round(.60*art.height)):
        for x in range(art.width//2-52,art.width//2+52):
            a,b = art.getpixel((x,y)),render.getpixel((x,y))
            if shirt_sample(a):
                known += 1
                if b[3] >= 200:
                    pixels.append(sum(abs(x-y) for x,y in zip(a[:3],b[:3],strict=True))/3.)
    if not pixels:
        raise ValueError("Failed to align shirt foreground")
    return {"mae": round(sum(pixels)/len(pixels),3), "covered_pixels": len(pixels),
            "art_pixels": known}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("out","views","baseline","fit"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--video",action="store_true")
    cli.add_argument("--head",action="store_true",help="Include the close-up head comparison")
    cli.add_argument("--labels",nargs=2,default=("D3","Reference fit"))
    args=cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    refs = json.loads(args.views.read_text())
    captures = (("front","front"),("side","side-right"),("rear","back"))
    references = {name: image(args.views.parent/refs[name]["image"]) for name,_ in captures}
    if args.labels[0] == args.labels[1]:
        cli.error("Baseline and fit labels must be distinct")
    candidates = dict(zip(args.labels,(args.baseline,args.fit),strict=True))
    tiles = [(f"Original {name}",crop(references[name])) for name,_ in captures]
    report = {}
    for label,folder in candidates.items():
        metrics = {}
        for name,shot in captures:
            render = image(folder/f"{shot}.png")
            tiles.append((f"{label} | {name}",crop(render)))
            art, model = aligned(references[name]),aligned(render)
            metrics[name] = {**compare(art,model), "shirt_color":shirt_delta(art,model)}
        vrm = folder/"stylized-avatar.vrm"
        report[label] = {"views":metrics, "structure":structure(vrm)}
    contact_sheet(tiles,args.out/"reference-comparison.png",columns=3,cell_size=(240,330))
    contact_sheet([(f"{label} | {shot}",image(folder/f"{shot}.png"))
                   for label,folder in candidates.items()
                   for shot in ("three-quarter","face-open","face-quarter","blink","viseme-aa","knee")],
                  args.out/"model-and-motion.png",columns=6,cell_size=(185,242))
    if args.head:
        angles = ("face-open","face-quarter","face-profile","hair-rear-quarter","hair-rear")
        contact_sheet([(f"{label} | {shot}",image(folder/f"{shot}.png"))
                       for label,folder in candidates.items() for shot in angles],
                      args.out/"head-comparison.png",columns=5,cell_size=(240,275))
    (args.out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    if args.video:
        video(candidates,args.out/"motion.mp4")


if __name__ == "__main__":
    main()

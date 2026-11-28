"""Measure the rendered motion suite and create review sheets and a decoded MP4."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from forge import ALPHA, background, compare, contact_sheet, detached_alpha
from rig import read_json, write_json


def local_alpha(image, center, radius):
    alpha = image.getchannel("A")
    gray = image.convert("L")
    x, y = map(round, center)
    inside = edges = uninked = valid = 0
    for dy in range(-radius, radius+1):
        for dx in range(-radius, radius+1):
            u,v=x+dx,y+dy
            if dx*dx+dy*dy>radius*radius or not (1<=u<image.width-1 and 1<=v<image.height-1):
                continue
            valid += 1
            if alpha.getpixel((u,v)) < 108:
                continue
            inside += 1
            neighbors = [(u-1,v),(u+1,v),(u,v-1),(u,v+1)]
            if any(alpha.getpixel(p)<108 for p in neighbors):
                edges += 1
                uninked += gray.getpixel((u,v))>145 and all(
                    gray.getpixel(p)>145 for p in neighbors if alpha.getpixel(p)>=108)
    return inside/max(1,valid), uninked/max(1,edges)


def quality(root):
    viewer=read_json(root/"joint-viewer.json")
    front=Image.open(root/"front.png").convert("RGBA")
    source=Image.open(root/"reference.png").convert("RGBA").resize(front.size,Image.Resampling.LANCZOS)
    fidelity=compare(source,front)
    frames=root/"joint-frames"
    rest=viewer["checks"][0]
    rest_frame=Image.open(frames/rest["filename"]).convert("RGBA")
    # Disk radii follow visible body height, so the same test fits each canvas.
    box=rest_frame.getchannel("A").point(ALPHA).getbbox()
    radius=max(5,round((box[3]-box[1])*.018))
    baseline={name:local_alpha(rest_frame,point,radius) for name,point in rest["metrics"]["probes"].items() if point}
    detach=detached_alpha(rest_frame.getchannel("A"))
    checks=[]
    tiles=[]
    for check in viewer["checks"]:
        with Image.open(frames/check["filename"]) as file:
            image=file.convert("RGBA")
        geometry={key:value for key,value in check["metrics"].items() if key!="probes"}
        joints={}
        if check["id"]!="turn":
            for name,point in check["metrics"]["probes"].items():
                if not point or baseline.get(name,(0,0))[0]<.45:
                    continue
                occupancy,uninked=local_alpha(image,point,radius)
                old_alpha,old_uninked=baseline[name]
                joints[name]={"coverage_loss":max(0,old_alpha-occupancy),
                              "uninked_edge_increase":max(0,uninked-old_uninked)}
        checks.append({k:check[k] for k in ("id","label","frame","filename")} | {
            "geometry":geometry,"joint_pixels":joints,
            "extra_detached_quarter_pixels":max(0,detached_alpha(image.getchannel("A"))-detach),
        })
        if check["frame"]==(3 if check["id"]=="walk" else 6):
            tiles.append((check["id"],image))
    if fidelity["silhouette_iou"]<.94 or fidelity["rgb_mae_on_background"]>3.5:
        raise RuntimeError(f"Neutral art changed beyond the review gate: {fidelity}")
    if max(c["geometry"]["maxWeightError"] for c in checks)>1e-4:
        raise RuntimeError("The viewer measured unnormalized skin weights")
    clipped = []
    for path in sorted(frames.glob("*.png")):
        with Image.open(path) as image:
            bounds = image.getchannel("A").point(ALPHA).getbbox()
            if bounds and (bounds[0] == 0 or bounds[1] == 0 or
                           bounds[2] == image.width or bounds[3] == image.height):
                clipped.append(path.name)
    if clipped and read_json(root/"export.json").get("profile") == "hybrid":
        raise RuntimeError(f"Hybrid test frame clipping: {clipped}")
    contact_sheet(tiles,root/"joint-poses.png",columns=4)
    return {"neutral":fidelity,"fps":viewer["fps"],"frames":viewer["frameCount"],
            "cases":list(dict.fromkeys(c["id"] for c in checks)), "probe_radius_px":radius,
            "clipped_frames":clipped, "checks":checks}


def media(root, report):
    lookup={}
    for check in report["checks"]:
        lookup.setdefault(check["id"],check["label"])
    frame_paths=sorted((root/"joint-frames").glob("*.png"))
    if len(frame_paths)!=report["frames"]:
        raise RuntimeError("Captured frame count differs from report")
    movie=root/"joint-motion.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",22)
        frames_per_case=len(frame_paths)//len(lookup)
        for index,path in enumerate(frame_paths):
            with Image.open(path) as im:
                pose=background(im)
            image=Image.new("RGB",(pose.width,pose.height+48),"#243247")
            image.paste(pose,(0,48))
            group=index//frames_per_case
            label=list(lookup.values())[group]
            ImageDraw.Draw(image).text((image.width//2,24),f"{group+1:02d} / {len(lookup):02d}   {label}",
                                      fill="white",font=font,anchor="mm")
            image.save(Path(tmp)/path.name,compress_level=1)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-framerate",str(report["fps"]),"-i",
                        str(Path(tmp)/"%03d.png"),"-c:v","libx264","-threads","2","-crf","18",
                        "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],check=True)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(movie),"-f","null","-"],check=True)
    count=int(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
        "-show_entries","stream=nb_read_frames","-of","default=nw=1:nk=1",str(movie)],text=True))
    if count!=report["frames"]:
        raise RuntimeError(f"Expected {report['frames']} frames, decoded {count}")
    report["decoded_frames"]=count


def comparison(before, after, out):
    sheets = []
    details = []
    for label, root in (("Before", before), ("After", after)):
        viewer = read_json(root / "joint-viewer.json")
        picks = {check["id"]: check for check in viewer["checks"] if check["frame"] == 6}
        for pose in ("arms-up", "elbow-90", "elbow-135", "knee", "neck", "squat"):
            frame = picks[pose]
            with Image.open(root / "joint-frames" / frame["filename"]) as image:
                sheets.append((f"{label} / {pose}", image.copy()))
                if pose in ("elbow-90", "elbow-135", "neck"):
                    name = "neck" if pose == "neck" else "rightLowerArm"
                    x, y = map(round, frame["metrics"]["probes"][name])
                    half = round(image.height * .095)
                    crop = image.crop((x-half, y-half, x+half, y+half))
                    details.append((f"{label} / {pose}", crop))
    contact_sheet([item for pair in zip(sheets[:6], sheets[6:], strict=True) for item in pair],
                  out, columns=4)
    contact_sheet([item for pair in zip(details[:3], details[3:], strict=True) for item in pair],
                  out.with_name("joint-detail-before-after.png"), columns=2, cell_size=(160, 164))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--before",type=Path)
    args=parser.parse_args()
    report=quality(args.output)
    media(args.output,report)
    write_json(args.output/"joint-report.json",report)
    if args.before:
        comparison(args.before,args.output,args.output/"joint-before-after.png")


if __name__=="__main__":
    main()

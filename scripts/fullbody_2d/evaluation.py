"""Check source fidelity and publish visual diagnostics for the generated rig."""
import argparse
import io
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from forge import contact_sheet
from rig import read_json, write_json
from rigging import load_rig

from image2live2d.backends.nijilive.inp import InpFile


def rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def mask_iou(a,b):
    return float((a&b).sum()/max(1,(a|b).sum()))


def skeleton(assets, front, guide):
    image = front.copy()
    draw = ImageDraw.Draw(image)
    by_id = {layer["id"]:layer for layer in guide["layers"]}
    sx,sy = image.width/assets.width,image.height/assets.height
    def scaled(point):
        return point[0]*sx,point[1]*sy
    for p in by_id.values():
        if p["parent"] in by_id:
            draw.line((scaled(p["pivot_px"]),scaled(by_id[p["parent"]]["pivot_px"])),fill="#17a28b",width=3)
    for p in by_id.values():
        x,y=scaled(p["pivot_px"])
        draw.ellipse((x-3,y-3,x+3,y+3),fill="white",outline="#210856",width=2)
    return image


def mesh_plots(model, front, out):
    edges = Image.new("RGBA",front.size)
    mesh_draw = ImageDraw.Draw(edges)
    intensity = front.copy()
    tint = Image.new("RGBA",front.size)
    point_draw = ImageDraw.Draw(tint)
    active = {"ParamArmLB","ParamArmRB","ParamLegLB","ParamLegRB"}
    signals = {}
    for p in model.parameters:
        if p.id in active:
            for k in p.keyforms:
                for name, offsets in k.mesh_offsets.items():
                    delta = np.linalg.norm(np.array(offsets), axis=1)
                    signals[name] = np.maximum(signals.get(name,0),delta)
    for mesh in model.meshes:
        coords = [(round(x*front.width),round((1-y)*front.height)) for x,y in mesh.vertices]
        for tri in mesh.triangles:
            a,b,c = (coords[k] for k in tri)
            mesh_draw.line((a,b,c,a),fill=(83,45,145,89))
        for (x,y),weight in zip(coords,signals.get(mesh.part_id,[0]*len(coords)),strict=True):
            if weight>.001:
                point_draw.ellipse((x-2,y-2,x+2,y+2),fill=(240,31,122,int(min(210,45+2000*weight))))
    Image.alpha_composite(front,edges).save(out/"mesh.png")
    Image.alpha_composite(intensity,tint).save(out/"joint-keyform-influence.png")


def evaluate(assets_dir, rig_dir, rendered, out, archive_keshin=None, archive_vrm=None, regression=None):
    out.mkdir(parents=True,exist_ok=True)
    source=rgba(assets_dir/"source.png")
    neutral=rgba(rendered/"face-0-0.png")
    guide=read_json(assets_dir/"character.json")
    model,_=load_rig(rig_dir)
    inp = InpFile.read(rig_dir/"avatar.inp")
    puppet = json.loads(inp.payload)
    if not puppet.get("nodes") or not puppet.get("param") or len(inp.textures)!=len(model.parts):
        raise RuntimeError("INP container differs from the exported rig")
    for tex in inp.textures:
        with Image.open(io.BytesIO(tex.data)) as image:
            image.verify()
    original = np.asarray(source.resize(neutral.size,Image.Resampling.LANCZOS),dtype=float)
    generated = np.asarray(neutral,dtype=float)
    real,estimated = original[:,:,3]>=127,generated[:,:,3]>=127
    intersection=real&estimated
    rgb_mae=float(np.abs(generated[:,:,:3]-original[:,:,:3])[intersection].mean())
    summary={"visible_asset_recomposition":guide["recomposite"],
             "neutral_alpha_iou_at_127": mask_iou(real,estimated),"neutral_rgb_mae_intersection_0_255":rgb_mae,
             "inp_textures_decoded":len(inp.textures),
             "distinct_vowel_renders":len({read_json(rendered/"stills.json")[k] for k in "aiueo"})}
    write_json(out/"evaluation.json",summary)
    completion=rgba(assets_dir/"completion.png")
    marked=source.copy()
    marked.alpha_composite(completion)
    shots=[("Repository fixture",source),("Visible layers recomposite",rgba(assets_dir/"composite.png")),
           ("Mesh rig neutral",neutral),("Pixel ownership",rgba(assets_dir/"ownership.png")),
           ("Inferred behind visible parts",marked),("Visible-pixel difference (zero)",rgba(assets_dir/"difference.png"))]
    contact_sheet(shots,out/"source-and-layers.png",columns=3,cell_size=(235,347))
    atlas=[(p["id"],rgba(assets_dir/"visible"/p["visible"]["file"])) for p in guide["layers"] if p["visible"]]
    contact_sheet(atlas,out/"parts.png",columns=6,cell_size=(135,143))
    mesh_plots(model,neutral,out)
    skeleton(source,neutral,guide).save(out/"guide-joints.png")
    related=[("Repository fixture",source),("Full-body mesh rig",neutral)]
    if archive_keshin:
        related.append(("Archived Keshin2D / other artwork",rgba(archive_keshin)))
    if archive_vrm:
        related.append(("Archived Paper VRM / separate renderer",rgba(archive_vrm)))
    if regression:
        related.append(("Six-head regression",rgba(regression)))
    contact_sheet(related,out/"backend-context.png",columns=len(related),cell_size=(183,292))
    faces=[]
    for y in (1,0,-1):
        for x in (-1,0,1):
            frame=rgba(rendered/f"face-{x}-{y}.png")
            faces.append((f"yaw {x:+d}  pitch {y:+d}",frame.crop((54,0,266,183))))
    contact_sheet(faces,out/"face-closeups.png",columns=3,cell_size=(214,187))
    if (rendered/"demo.mp4").exists():
        frames=[]
        for t in (0.8,5.8,10.8,15.8,20.8,24.3,27,29):
            data=subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",str(rendered/"demo.mp4"),
                                          "-frames:v","1","-f","image2pipe","-c:v","png","-"])
            with Image.open(io.BytesIO(data)) as frame:
                frames.append((f"{t:.1f} s",frame.convert("RGBA")))
        contact_sheet(frames,out/"decoded-video.png",columns=4,cell_size=(192,242))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("assets_dir","rig_dir","rendered","out"):
        cli.add_argument(name,type=Path)
    for name in ("archive-keshin","archive-vrm","regression"):
        cli.add_argument("--"+name,type=Path)
    evaluate(**vars(cli.parse_args()))

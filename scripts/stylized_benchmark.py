"""Matched render sheets and density measurements for stylized VRM experiments."""
import argparse
from io import BytesIO
from pathlib import Path
import struct
import subprocess

from PIL import Image, ImageDraw

from forge import compare, contact_sheet
from hybrid_review import read_glb
from rig import read_json, write_json
from stylized_review import aligned, load


ANGLES=("front","three-quarter","side","rear-quarter","back","face-open","face-quarter")
BUDGETS=(10000,30000,66000,156000)


def mesh_info(path):
    asset,_=read_glb(path)
    accessors=asset["accessors"]
    surfaces={mesh.get("name",str(i)):sum(accessors[part["indices"]]["count"]//3 for part in mesh["primitives"])
              for i,mesh in enumerate(asset["meshes"])}
    return {"triangles":sum(surfaces.values()),"bytes":path.stat().st_size,
            "uv_primitives":sum("TEXCOORD_0" in p["attributes"] for m in asset["meshes"] for p in m["primitives"]),
            "mtoon_materials":sum("VRMC_materials_mtoon" in m.get("extensions",{}) for m in asset["materials"]),
            "triangles_by_mesh":surfaces}


def uv_sheet(path, output):
    asset,binary=read_glb(path)
    accessors=asset["accessors"]
    views=asset["bufferViews"]
    by_name={mesh.get("name"):mesh for mesh in asset["meshes"]}

    def read(index,fmt):
        accessor=accessors[index]
        view=views[accessor["bufferView"]]
        offset=view.get("byteOffset",0)+accessor.get("byteOffset",0)
        stride=view.get("byteStride",struct.calcsize(fmt))
        return [struct.unpack_from(fmt,binary,offset+i*stride) for i in range(accessor["count"])]

    tiles=[]
    for name in ("Center bangs","T-shirt torso","Illustrated eye right"):
        primitive=by_name[name]["primitives"][0]
        material=asset["materials"][primitive["material"]]["pbrMetallicRoughness"]
        texture=asset["textures"][material["baseColorTexture"]["index"]]
        image=asset["images"][texture["source"]]
        view=views[image["bufferView"]]
        offset=view.get("byteOffset",0)
        with Image.open(BytesIO(binary[offset:offset+view["byteLength"]])) as src:
            clean=src.convert("RGBA").resize((300,300),Image.Resampling.LANCZOS)
        mesh=clean.copy()
        pen=ImageDraw.Draw(mesh)
        uv=read(primitive["attributes"]["TEXCOORD_0"],"<2f")
        index_id=primitive["indices"]
        fmt={5121:"<B",5123:"<H",5125:"<I"}[accessors[index_id]["componentType"]]
        indices=[i for (i,) in read(index_id,fmt)]
        for i in range(0,len(indices),3):
            polygon=[(uv[j][0]*299,uv[j][1]*299) for j in indices[i:i+3]]
            pen.line([*polygon,polygon[0]],fill=(77,51,75,118),width=1)
        tiles.extend([(f"{name} atlas",clean),(f"{name} UV",mesh)])
    contact_sheet(tiles,output,columns=2,cell_size=(320,330))


def video(previous, selected, destination):
    command=["ffmpeg","-nostdin","-v","error","-n","-i",str(previous),"-i",str(selected),
             "-filter_complex",
             "[0:v]fps=30,scale=1020:830:force_original_aspect_ratio=decrease,pad=1080:960:(ow-iw)/2:108:color=0xdfe5ef,"
             "drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:text=Before:x=44:y=24:fontsize=48[top];"
             "[1:v]fps=30,scale=1020:830:force_original_aspect_ratio=decrease,pad=1080:960:(ow-iw)/2:108:color=0xdfe5ef,"
             "drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc:text=Current:x=44:y=24:fontsize=48[bottom];"
             "[top][bottom]vstack=inputs=2:shortest=1[out]",
             "-map","[out]","-map","1:a:0?","-c:v","libx264","-threads","2","-crf","19","-pix_fmt","yuv420p",
             "-c:a","aac","-shortest","-movflags","+faststart",str(destination)]
    subprocess.run(command,check=True)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(destination),"-f","null","-"],check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("selected",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("--runs",type=Path,default=Path("output"))
    parser.add_argument("--before-video",type=Path)
    args=parser.parse_args()
    root=args.runs
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    before=root/"anime-study-baseline"
    reference=root/"anime-study-reference"
    dense=root/"anime-156000-toon"
    model=args.selected/"stylized-avatar.vrm"
    original=aligned(load(args.source))
    result={"baseline":mesh_info(before/"stylized-avatar.vrm"),"selected":mesh_info(model),
            "density":{},"reference":mesh_info(reference/"stylized-avatar.vrm")}
    result["neutral_source_scores"]={key:compare(original,aligned(load(path/"front.png")))
                                     for key,path in (("baseline",before),("selected",args.selected))}
    tiles=[]
    for view in ANGLES:
        for label,folder in (("Previous",before),("Selected",args.selected),("pixiv sample",reference)):
            tiles.append((f"{label} {view}",load(folder/(view+".png"))))
    contact_sheet(tiles,out/"multi-angle.png",columns=3)
    tiles=[]
    for target in BUDGETS:
        candidate=root/f"anime-{target}-toon"
        stats=mesh_info(candidate/"stylized-avatar.vrm")
        result["density"][str(target)]={"geometry":stats,
            "render_difference_from_dense":{name:compare(load(dense/(name+".png")),load(candidate/(name+".png"))) for name in ANGLES},
            "viewer_stills":read_json(candidate/"stylized-viewer.json")["renderedStills"]}
        tiles.extend((f"{stats['triangles']:,} {view}",load(candidate/(view+".png")))
                     for view in ("front","face-quarter","wire"))
    contact_sheet(tiles,out/"density.png",columns=3)
    contact_sheet([(f"{style} {view}",load(folder/(view+".png")))
                   for view in ("face-open","face-quarter","rear-quarter")
                   for style,folder in (("Unlit",root/"anime-66000-unlit"),("MToon",root/"anime-66000-toon"))],
                  out/"materials.png",columns=2)
    elliptic=root/"anime-30000-elliptic"
    if (elliptic/"stylized-viewer.json").is_file():
        lens=root/"anime-30000-toon"
        contact_sheet([(f"{shape} {view}",load(folder/(view+".png")))
                       for view in ("face-open","face-quarter","rear-quarter")
                       for shape,folder in (("Ellipse",elliptic),("Lens",lens))],
                      out/"hair-shape.png",columns=2)
        result["section_control"]={view:compare(load(elliptic/(view+".png")),load(lens/(view+".png")))
                                   for view in ANGLES}
    uv_sheet(model,out/"uv.png")
    if args.before_video:
        video(args.before_video,args.selected/"stylized-motion.mp4",out/"comparison-portrait.mp4")
    write_json(out/"benchmark.json",result)


if __name__=="__main__":
    main()

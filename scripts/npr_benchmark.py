"""Build material-only VRM candidates and collect matched NPR evidence."""
import argparse
from collections import Counter
import copy
from io import BytesIO
import json
from pathlib import Path
import shutil
import struct

from PIL import Image, ImageEnhance, ImageFilter
from forge import contact_sheet
from hybrid_review import read_glb

MTOON = "VRMC_materials_mtoon"
UNLIT = "KHR_materials_unlit"


def role(name):
    lower = name.lower()
    if "hair" in lower or "bang" in lower or "atlas gold" in lower:
        return "hair"
    if lower.startswith("skin"):
        return "skin"
    return "clothing"


def make_unlit(material):
    extensions = material.setdefault("extensions", {})
    extensions.pop(MTOON,None)
    extensions.pop("KHR_materials_specular",None)
    extensions.pop("KHR_materials_emissive_strength",None)
    extensions[UNLIT] = {}


def profiles(material, candidate):
    toon = material.get("extensions", {}).get(MTOON)
    if candidate == "B":
        make_unlit(material)
        return
    if not toon:
        return
    name = material.get("name","")
    group = role(name)
    if candidate in ("C","F"):
        shift, shade = {
            "skin":(.31,[.94,.89,.91]), "hair":(.12,[.83,.76,.82]),
            "clothing":(.16,[.88,.86,.94]),
        }[group]
        if "shadeMultiplyTexture" not in toon:
            base = material["pbrMetallicRoughness"].get("baseColorFactor",[1.,1.,1.])[:3]
            shade = [a*b for a,b in zip(shade,base,strict=True)]
        toon.update(shadingShiftFactor=shift,shadingToonyFactor=.96,
                    shadeColorFactor=shade,giEqualizationFactor=.98)
    if candidate in ("D","F") and toon["outlineWidthMode"] != "none":
        factor,color = {
            "skin":(1.49,[.125,.069,.081]), "hair":(1.38,[.115,.073,.055]),
            "clothing":(1.31,[.092,.070,.105]),
        }[group]
        toon.update(outlineWidthFactor=toon["outlineWidthFactor"]*factor,
                    outlineColorFactor=color,outlineLightingMixFactor=.12)


def polish_textures(asset, binary):
    """Tone down abrupt stripe contrast in the existing hair atlases."""
    images = set()
    for material in asset["materials"]:
        if not material.get("name","").startswith(("Atlas hair","Atlas gold")):
            continue
        slot = material["pbrMetallicRoughness"].get("baseColorTexture")
        if slot:
            images.add(asset["textures"][slot["index"]]["source"])
    for index in sorted(images):
        entry = asset["images"][index]
        view = asset["bufferViews"][entry["bufferView"]]
        start = view.get("byteOffset",0)
        with Image.open(BytesIO(binary[start:start+view["byteLength"]])) as original:
            alpha = original.convert("RGBA").getchannel("A") if "A" in original.getbands() or "transparency" in original.info else None
            rgb = original.convert("RGB")
            filtered = Image.blend(rgb,rgb.filter(ImageFilter.GaussianBlur(1.2)),.59)
            polished = ImageEnhance.Contrast(filtered).enhance(.84)
            if alpha is not None:
                polished.putalpha(alpha)
        stream = BytesIO()
        polished.save(stream,format="PNG")
        payload = stream.getvalue()
        binary += b"\0" * (-len(binary) % 4)
        entry["bufferView"] = len(asset["bufferViews"])
        entry["mimeType"] = "image/png"
        asset["bufferViews"].append({"buffer":0,"byteOffset":len(binary),"byteLength":len(payload)})
        binary += payload
    return len(images)


def rematerialize(source, target, candidate):
    asset,original = read_glb(source)
    changed = copy.deepcopy(asset)
    buffer = bytearray(original)
    for material in changed["materials"]:
        profiles(material,candidate)
    if candidate in ("E","F"):
        polish_textures(changed,buffer)
    used = {key for material in changed["materials"] for key in material.get("extensions",{})}
    changed["extensionsUsed"] = [name for name in changed["extensionsUsed"]
                                 if name not in (MTOON,UNLIT,"KHR_materials_specular","KHR_materials_emissive_strength")
                                 or name in used]
    if candidate == "B" and UNLIT not in changed["extensionsUsed"]:
        changed["extensionsUsed"].append(UNLIT)
    for key in ("accessors","meshes","nodes","skins"):
        if changed[key] != asset[key]:
            raise ValueError(f"Material experiment changed {key}")
    if changed["extensions"] != asset["extensions"] or buffer[:len(original)] != original:
        raise ValueError("Material experiment changed the baseline rig, expressions or binary")
    buffer += b"\0" * (-len(buffer)%4)
    changed["buffers"][0]["byteLength"] = len(buffer)
    payload = json.dumps(changed,separators=(",",":"),ensure_ascii=False).encode()
    payload += b" "*(-len(payload)%4)
    target.write_bytes(struct.pack("<4sIII4s",b"glTF",2,len(payload)+len(buffer)+28,len(payload),b"JSON")
                       +payload+struct.pack("<I4s",len(buffer),b"BIN\0")+buffer)


def prepare(root, baseline, refs):
    for name,source in {"A":baseline,**{key:value for key,value in refs}}.items():
        out=root/name
        out.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,out/"stylized-avatar.vrm")
        (out/"stylized-export.json").write_text('{"reference_only":true,"npr_review":true}\n')
    for name in "BCDEF":
        out=root/name
        out.mkdir(parents=True,exist_ok=True)
        rematerialize(baseline,out/"stylized-avatar.vrm",name)
        (out/"stylized-export.json").write_text('{"reference_only":true,"npr_review":true}\n')


def inventory(path):
    asset,_ = read_glb(path)
    counts = {}
    all_positions = set()
    for mesh in asset["meshes"]:
        slots = Counter()
        position_ids = set()
        for p in mesh["primitives"]:
            slots["triangles"] += asset["accessors"][p["indices"]]["count"]//3
            position_ids.add(p["attributes"]["POSITION"])
            slots["with_uv"] += int("TEXCOORD_0" in p["attributes"])
            slots["with_normal"] += int("NORMAL" in p["attributes"])
        all_positions.update(position_ids)
        slots["positions"] = sum(asset["accessors"][i]["count"] for i in position_ids)
        counts[mesh["name"]] = dict(slots)
    return {"meshes":counts, "triangles":sum(x["triangles"] for x in counts.values()),
            "positions":sum(asset["accessors"][i]["count"] for i in all_positions),
            "materials":len(asset["materials"]), "textures":len(asset.get("textures",[])),
            "mtoon":sum(MTOON in mat.get("extensions",{}) for mat in asset["materials"]),
            "bytes":path.stat().st_size}


def sheets(root, out, art, refs, finalist):
    out.mkdir(parents=True,exist_ok=True)
    img=lambda name,shot: Image.open(root/name/f"{shot}.png").convert("RGBA")
    portrait = Image.open(art).convert("RGBA")
    portrait = portrait.crop((0,0,portrait.width,round(portrait.height*.37)))
    portrait = portrait.crop(portrait.getchannel("A").point(lambda a:255 if a>=200 else 0).getbbox())
    contact_sheet([("Original",portrait)]+[(n,img(n,"head")) for n in "ABCDEF"],
                  out/"head-front.png",columns=4,cell_size=(252,280))
    contact_sheet([(f"{n} | {view}",img(n,view)) for n in "ABCDEF" for view in ("head","quarter","profile")],
                  out/"head-angles.png",columns=3,cell_size=(245,272))
    contact_sheet([(f"{n} | {view}",img(n,view)) for n in ["A",*refs]
                   for view in ("head","clay","unlit","wire")],
                  out/"reference-modes.png",columns=4,cell_size=(240,267))
    contact_sheet([(f"{n} | {view}",img(n,view)) for n in ("A",finalist,*refs)
                   for view in ("full","side","rear")],
                  out/"full-body.png",columns=3,cell_size=(235,302))
    data = {n:inventory(root/n/"stylized-avatar.vrm") for n in [*list("ABCDEF"),*refs]}
    if all((root/n/"blender/quarter.png").is_file() for n in ("A","Pixiv")):
        contact_sheet([(f"{n} | {label}",img(n,shot)) for n in ("A","Pixiv")
                       for label,shot in (("Forge", "quarter"),("Neutral light", "neutral"),("Blender", "blender/quarter"))],
                      out/"renderer-comparison.png",columns=3,cell_size=(270,296))
    unity = ("UnityChan","Toko")
    if all((root/n/"blender-structure.json").is_file() for n in unity):
        contact_sheet([(f"{n} | {shot} | © UTJ/UCL",img(n,f"blender/{shot}"))
                       for n in unity for shot in ("front","quarter","other")],
                      out/"ucl-fbx-clay.png",columns=3,cell_size=(295,320))
        for n in unity:
            data[n] = json.loads((root/n/"blender-structure.json").read_text())
    (out/"report.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="mode",required=True)
    stage=sub.add_parser("prepare")
    stage.add_argument("root",type=Path)
    stage.add_argument("baseline",type=Path)
    stage.add_argument("--ref",action="append",nargs=2,default=[])
    report=sub.add_parser("sheets")
    for n in ("root","out","art"):
        report.add_argument(n,type=Path)
    report.add_argument("--ref",action="append",default=[])
    report.add_argument("--finalist",default="F",choices="BCDEF")
    opt=cli.parse_args()
    if opt.mode=="prepare":
        prepare(opt.root,opt.baseline,[(name,Path(path)) for name,path in opt.ref])
    else:
        sheets(opt.root,opt.out,opt.art,opt.ref,opt.finalist)

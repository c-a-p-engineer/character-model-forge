"""Create a lossless visible layer bundle and separate inferred paint for rigging."""
import argparse
import hashlib
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image, ImageDraw

from rig import asset_id, color_at, git_blob, local_png, polygon_mask, read_json, rgba, write_json


def measure_alpha(image):
    a = np.asarray(image.getchannel("A"))
    return {"mode": image.mode, "resolution": list(image.size), "has_alpha": True,
            "transparent_pixels": int((a == 0).sum()), "opaque_pixels": int((a == 255).sum()),
            "partial_alpha_pixels": int(((a > 0) & (a < 255)).sum()),
            "alpha_bounds": image.getchannel("A").getbbox(),
            "low_alpha_pixels_1_to_7": int(((a>0)&(a<8)).sum()),
            "alpha_bounds_at_8": image.getchannel("A").point(lambda x: 255 if x>=8 else 0).getbbox()}


def tile(image, path):
    box = image.getbbox()
    if box is None:
        return None
    image.crop(box).save(path)
    return {"file": path.name, "origin": list(box[:2]), "size": [box[2]-box[0], box[3]-box[1]]}


def ownership(image, layers):
    """Lock each nonzero-alpha pixel to exactly one active layer, front to back."""
    alpha = np.asarray(image.getchannel("A"))
    owner = np.full(alpha.shape, -1, dtype=np.int16)
    priority = sorted(range(len(layers)), key=lambda i: (not layers[i].get("base",False), i), reverse=True)
    for index in priority:
        mask = np.asarray(layers[index]["mask"]) > 0
        owner[(alpha != 0) & (owner < 0) & mask] = index
    if np.any((owner == -1) & (alpha != 0)):
        raise ValueError("Input guide or PSD leaves visible pixels unassigned; check layer registration")
    return owner


def guide_layers(image, guide, semantic=None):
    width, height = image.size
    sw, sh = guide["coordinates"]
    def point(position):
        return [round(position[0]*width/sw), round(position[1]*height/sh)]
    layers = []
    guide_parts = {part["id"]:part for part in guide["parts"]}
    for piece in guide["parts"]:
        name = piece["id"]
        role = {"torso": "clothing", "head": "face_base", "hair_tuft": "hair_front"}.get(name, name)
        if role.startswith("forearm"):
            role = "arm_"+role[-1]
        if role.startswith(("thigh", "shin", "foot")):
            role = "leg_"+role[-1]
        layers.append(dict(id=name, role=role, z=piece["z"], parent=piece["parent"], base=name==guide["base"],
                           pivot=point(piece["pivot"]), mask=polygon_mask(image.size, [point(p) for p in piece["polygon"]])
                           if "polygon" in piece else Image.new("L", image.size, 255)))
    by_id = {part["id"]: part for part in layers}
    for leg in ("l", "r"):
        # The existing guide names sides from the viewer. Record that convention in the bundle.
        for distal, proximal in (("forearm", "arm"), ("hand", "forearm"), ("shin", "thigh"), ("foot", "shin")):
            by_id[distal+"_"+leg]["z"] += 0.1
        x, y = by_id["arm_"+leg]["pivot"]
        r = max(4, round(width*.025))
        alpha = Image.new("L", image.size)
        ImageDraw.Draw(alpha).ellipse((x-r,y-r,x+r,y+r), fill=255)
        source_part = guide_parts["arm_"+leg]
        by_id["arm_"+leg]["fill"] = (alpha, color_at(image, tuple(point(source_part["joint"]["sample"]))))
    if semantic:
        for spec in semantic:
            x, y = point(spec["pivot"])
            layers.append(dict(id=spec["id"], role=spec["role"], z=spec["z"], parent=spec["parent"],
                               pivot=[x,y], mask=polygon_mask(image.size,[point(p) for p in spec["polygon"]])))
    face = guide["face"]
    for index, spec in enumerate(face["blink"]):
        side = "lr"[index]
        points = [point(p) for p in spec["mask"]]
        mask = polygon_mask(image.size, points)
        bounds = mask.getbbox()
        layers.append(dict(id="eye_"+side, role="eye_"+side, z=79, parent=face["part"],
                           pivot=[(bounds[0]+bounds[2])//2,(bounds[1]+bounds[3])//2], mask=mask, under="inpaint"))
        if "gaze" in face:
            aperture = polygon_mask(image.size, [point(p) for p in face["gaze"]["apertures"][index]])
            red, green, blue = np.asarray(image,dtype=np.int16)[:,:,:3].transpose(2,0,1)
            signal = ((red-green)>38)&((red-blue)>16)&(np.asarray(aperture)>0)
            if signal.sum() >= 20:
                iris = Image.fromarray(cv2.morphologyEx(np.uint8(signal)*255, cv2.MORPH_CLOSE,
                                                       cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))))
                layers.append(dict(id="pupil_"+side, role="pupil_"+side, z=80, parent="eye_"+side,
                                   pivot=layers[-1]["pivot"], mask=iris, under="iris"))
    x0,y0,x1,y1 = face["mouth"]["oval"]
    p0,p1 = point((x0,y0)),point((x1,y1))
    # Mouth ownership uses the existing guide's opening region. Bound padding by its own width.
    pad = max(2, round((p1[0]-p0[0])*.16))
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).rectangle((p0[0]-pad,p0[1]-pad,p1[0]+pad,p1[1]+pad), fill=255)
    layers.append(dict(id="mouth", role="mouth", z=82, parent=face["part"],
                       pivot=[(p0[0]+p1[0])//2,(p0[1]+p1[1])//2], mask=mask, under="inpaint"))
    return sorted(layers, key=lambda part: part["z"])


def psd_layers(image, psd_path, mapping):
    from psd_tools import PSDImage

    psd = PSDImage.open(psd_path)
    if (psd.width, psd.height) != image.size:
        raise ValueError("PSD canvas must match the source image exactly; register it first")
    layers = []
    accepted = set()
    for layer in psd.descendants():
        if layer.is_group() or not layer.is_visible():
            continue
        if layer.name not in mapping:
            raise ValueError(f"Unmapped visible PSD layer: {layer.name}")
        role = mapping[layer.name]
        if role is None:
            continue
        if layer.name in accepted or not asset_id(role):
            raise ValueError(f"Duplicate layer name or unsafe role: {layer.name}")
        accepted.add(layer.name)
        png = layer.topil()
        if png is None:
            raise ValueError(f"Expected a PSD pixel layer: {layer.name}")
        aligned = Image.new("RGBA", image.size)
        aligned.paste(png.convert("RGBA"), (layer.left, layer.top))
        mask = aligned.getchannel("A")
        bounds = mask.getbbox()
        if bounds:
            layers.append(dict(id=f"layer_{len(layers):02d}", role=role,
                               mask=mask, z=len(layers), parent=None, external=aligned,
                               pivot=[(bounds[0]+bounds[2])//2,(bounds[1]+bounds[3])//2]))
    return layers


def export_psd(root, path):
    """Editable PSD of observed pixels. Completed patches remain separate in the asset bundle."""
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer

    definition = read_json(root/"character.json")
    canvas = PSDImage.new("RGBA",tuple(definition["source"]["resolution"]),color=0)
    mapping = {}
    for item in definition["layers"]:
        visible = item["visible"]
        if not visible:
            continue
        x,y = visible["origin"]
        with Image.open(root/"visible"/visible["file"]) as image:
            layer = PixelLayer.frompil(image,canvas,layer_name=item["id"],top=y,left=x)
            canvas.append(layer)
        mapping[item["id"]] = item["semantic"]
    canvas.save(path)
    write_json(path.with_suffix(".mapping.json"),mapping)


def build(source_path, layers, out, provenance, terms, imprint=None):
    source = rgba(source_path)
    source_pixels = np.asarray(source)
    if not 0 < len(layers) < 100:
        raise ValueError("Expected 1–99 registered RGBA layers")
    owner = ownership(source, layers)
    out.mkdir(parents=True, exist_ok=False)
    for name in ("visible", "masks", "inferred", "rig_inputs"):
        (out/name).mkdir()
    shutil.copyfile(source_path, out/"source.png")
    iris = np.zeros(owner.shape, dtype=np.uint8)
    for index, layer in enumerate(layers):
        if layer.get("under") == "inpaint":
            iris[owner == index] = 255
    iris_only = np.zeros(owner.shape, dtype=np.uint8)
    for index, layer in enumerate(layers):
        if layer.get("under") == "iris":
            iris_only[owner == index] = 255
    aperture_underpaint = cv2.inpaint(source_pixels[:,:,:3].copy(), iris_only, 4, cv2.INPAINT_TELEA) if iris_only.any() else None
    iris |= iris_only
    repaired = cv2.inpaint(source_pixels[:, :, :3].copy(), iris, 6, cv2.INPAINT_TELEA) if iris.any() else None
    recomposed = Image.new("RGBA", source.size)
    paint_preview = Image.new("RGBA", source.size)
    records = []
    grouped = {}
    for index, layer in enumerate(layers):
        name, role = layer["id"], layer["role"]
        actual = np.where(owner == index, source_pixels[:,:,3], 0).astype(np.uint8)
        alpha = Image.fromarray(actual)
        visible = source.copy()
        visible.putalpha(alpha)
        # Outside ownership, zero RGBA so hidden pixels are not silently present in exported tiles.
        visible = Image.composite(visible, Image.new("RGBA", source.size), alpha.point(lambda a: 255 if a else 0))
        visible_rec = tile(visible, out/"visible"/f"{name}.png")
        if visible_rec:
            alpha.save(out/"masks"/f"{name}.png")
            recomposed.alpha_composite(visible)
        inferred = Image.new("RGBA", source.size)
        if name == imprint and repaired is not None:
            inferred = Image.fromarray(repaired).convert("RGBA")
            inferred.putalpha(Image.fromarray(np.where(iris != 0, source_pixels[:,:,3], 0).astype(np.uint8)))
        if name.startswith("eye_") and aperture_underpaint is not None:
            inferred = Image.fromarray(aperture_underpaint).convert("RGBA")
            region = (iris_only!=0)&(np.asarray(layer["mask"])>0)
            inferred.putalpha(Image.fromarray(np.where(region, source_pixels[:,:,3], 0).astype(np.uint8)))
        if "fill" in layer:
            fill, color = layer["fill"]
            a = np.where((np.asarray(fill)>0)&(owner!=index), source_pixels[:,:,3],0).astype(np.uint8)
            inferred = Image.new("RGBA", source.size, color)
            inferred.putalpha(Image.fromarray(a))
        if "external" in layer:
            inferred = layer["external"].copy()
            external_alpha = np.asarray(inferred.getchannel("A"))
            # Third-party completion is allowed only behind another visible source layer.
            inferred.putalpha(Image.fromarray(np.where((owner>=0)&(owner!=index), external_alpha,0).astype(np.uint8)))
        hidden = tile(inferred, out/"inferred"/f"{name}.png")
        if hidden:
            preview = Image.new("RGBA", source.size, "#da3289")
            preview.putalpha(inferred.getchannel("A"))
            paint_preview.alpha_composite(preview)
        if visible_rec or hidden:
            inferred.alpha_composite(visible)
            group = role if role in ("arm_l","arm_r","leg_l","leg_r") else name
            if group not in grouped:
                grouped[group] = (f"{index:02d}_{role}.png",Image.new("RGBA", source.size))
            path, texture = grouped[group]
            texture.alpha_composite(inferred)
            records.append({"id":name,"semantic":role,"side":name[-1] if name.endswith(("_l","_r")) else None,
                            "parent":layer["parent"],"pivot_px":layer["pivot"],"order":index,
                            "visible":visible_rec,"mask":f"masks/{name}.png" if visible_rec else None,
                            "completion":hidden,"rig_input":f"rig_inputs/{path}"})
    for path, texture in grouped.values():
        texture.putalpha(texture.getchannel("A").point(lambda a: a if a>=8 else 0))
        texture.save(out/"rig_inputs"/path)
    actual = np.asarray(recomposed)
    nonzero = source_pixels[:,:,3]>0
    diff = np.max(np.abs(actual.astype(np.int16)-source_pixels.astype(np.int16)), axis=2)
    different = (diff>0)&nonzero
    if np.any(different) or not np.array_equal(actual[:,:,3],source_pixels[:,:,3]):
        raise RuntimeError("Lossless ownership invariant failed")
    recomposed.save(out/"composite.png")
    paint_preview.save(out/"completion.png")
    Image.fromarray(np.where(nonzero,diff,0).astype(np.uint8)).save(out/"difference.png")
    palette = np.array([[(i*73+81)%256,(i*113+107)%256,(i*179+149)%256] for i in range(len(layers))],dtype=np.uint8)
    masks = Image.fromarray(palette[owner]).convert("RGBA")
    masks.putalpha(source.getchannel("A"))
    masks.save(out/"ownership.png")
    data = {"schema":"forge-layer-assets/1","source":{"file":"source.png","input":source_path.name,
               "sha256":hashlib.sha256(source_path.read_bytes()).hexdigest(),**measure_alpha(source)},
            "provenance":provenance,"terms":terms,"side_convention":"source guide or explicit PSD mapping",
            "versions":{"opencv":cv2.__version__,"numpy":np.__version__,"pillow":Image.__version__},
            "rig_alpha_minimum":8,
            "recomposite":{"visible_pixels":int(nonzero.sum()),"changed_visible_pixels":int(different.sum()),
                           "max_visible_delta":int(diff[nonzero].max(initial=0))},"layers":records}
    write_json(out/"character.json",data)
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("output",type=Path)
    route = cli.add_mutually_exclusive_group(required=True)
    route.add_argument("--guide",type=Path)
    route.add_argument("--psd",type=Path)
    cli.add_argument("--semantic",type=Path,help="extra polygon ownership rules for guide input")
    cli.add_argument("--mapping",type=Path,help="required JSON of PSD layer-name -> semantic role or null")
    cli.add_argument("--terms",required=True)
    cli.add_argument("--write-psd",action="store_true")
    args=cli.parse_args()
    image=rgba(args.source)
    if args.guide:
        guide=read_json(args.guide)
        if git_blob(args.source.read_bytes()) != guide["git_blob_sha1"]:
            raise ValueError("Guide registration hash does not match the supplied image")
        layers=guide_layers(image,guide,read_json(args.semantic) if args.semantic else None)
        build(args.source,layers,args.output,{"method":"guided pixel ownership","guide":args.guide.name},
              args.terms,imprint=guide["face"]["part"])
    else:
        if args.mapping is None:
            cli.error("--psd requires --mapping")
        layers=psd_layers(image,args.psd,read_json(args.mapping))
        build(args.source,layers,args.output,{"method":"registered PSD ownership","psd":args.psd.name},args.terms)
    if args.write_psd:
        export_psd(args.output,args.output/"visible.psd")

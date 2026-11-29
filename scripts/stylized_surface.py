"""Parametric surface tools for density and standard VRM material comparisons."""
import json
from math import cos, sin
import struct

from stylized_reference_finish import finish_mtoon


# Multipliers affect the control-span sampling, while preserving the control curves.
DENSITIES = {
    10000: (.26,.26), 30000: (.44,.44), 66000: (.65,.65), 156000: (1.,1.),
}


def counts(samples, steps, target, feature):
    angular, axial = DENSITIES[target]
    # Keep eyes, finger silhouettes and small facial features readable first.
    if feature in ("face","finger"):
        angular = min(1.,angular*1.20)
        axial = min(1.,axial*1.12)
    return max(6,round(samples*angular)),max(1,round(steps*axial))


def lock_section(angle, width, depth):
    """Lens-like front with a compact underside and a subtle off-center ridge."""
    lateral = cos(angle)
    height = sin(angle)
    if height >= 0:
        ridge = height**1.27 * (1+.15*lateral)
        return width*lateral,depth*ridge
    return width*lateral,depth*.57*height


def material_style(source, destination, style, *, reference_finish=False):
    """Use only standard glTF/VRM material extensions on the Blender GLB."""
    if style == "pbr":
        source.replace(destination)
        return
    raw=source.read_bytes()
    length=struct.unpack_from("<I",raw,12)[0]
    asset=json.loads(raw[20:20+length])
    used=asset.setdefault("extensionsUsed",[])
    def add(name):
        if name not in used:
            used.append(name)

    for material in asset["materials"]:
        name=material.get("name","")
        properties=material["pbrMetallicRoughness"]
        extensions=material.setdefault("extensions",{})
        is_face_ink=(name.startswith("Illustrated eye") or name in ("ink","brow","iris","tongue","white"))
        if style=="unlit" or is_face_ink:
            # Blender emits this extension when specular IOR is zero on the
            # textured eyes. Unlit has no compatible specular implementation.
            extensions.pop("KHR_materials_specular",None)
            extensions["KHR_materials_unlit"]={}
            add("KHR_materials_unlit")
            continue
        base=properties.get("baseColorFactor",[1,1,1,1])[:3]
        textured="baseColorTexture" in properties
        is_skin=name.startswith("skin")
        is_hair=any(label in name.lower() for label in ("hair","gold","bang"))
        outline=.00085 if is_hair else .00052 if name.startswith(("Atlas shirt","Atlas shorts","shoe")) else 0.
        mtoon={
            "specVersion":"1.0","transparentWithZWrite":False,"renderQueueOffsetNumber":0,
            "shadeColorFactor":[min(1,c*f) for c,f in zip(base,(.83,.77,.79),strict=True)],
            "shadingShiftFactor":.18 if is_skin else .04,
            "shadingToonyFactor":.74 if is_skin else .81,"giEqualizationFactor":.90,
            "outlineWidthMode":"worldCoordinates" if outline else "none",
        }
        if textured:
            mtoon["shadeMultiplyTexture"]=properties["baseColorTexture"].copy()
        if outline:
            mtoon.update(outlineWidthFactor=outline,outlineColorFactor=[.20,.105,.085],
                         outlineLightingMixFactor=.40)
        if reference_finish:
            finish_mtoon(material,mtoon,properties,name,is_hair)
        extensions["VRMC_materials_mtoon"]=mtoon
        add("VRMC_materials_mtoon")
    if "KHR_materials_specular" in used and not any("KHR_materials_specular" in m.get("extensions",{})
                                               for m in asset["materials"]):
        used.remove("KHR_materials_specular")
    payload=json.dumps(asset,separators=(",",":"),ensure_ascii=False).encode()
    payload+=b" "*(-len(payload)%4)
    tail=raw[20+length:]
    destination.write_bytes(struct.pack("<4sIII4s",b"glTF",2,len(tail)+len(payload)+20,len(payload),b"JSON")
                            +payload+tail)

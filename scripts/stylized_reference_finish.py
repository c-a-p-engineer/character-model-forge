"""Small, reference-driven corrections for an existing stylized character."""
from math import ceil

from PIL import Image


def shirt_sample(pixel):
    r,g,b,a = pixel
    return a >= 200 and min(r,g,b) >= 200 and b >= r-6 and max(r,g,b)-min(r,g,b) <= 37


def fit_shirt_rows(controls, source: Image.Image, guide_size):
    """Fit lower torso widths to the contiguous light fabric at the center.

    Keep shoulders, cuffs and the collar at their authored positions. Use a
    median of several rows and bound the change when folds interrupt sampling.
    """
    guide_width,guide_height = guide_size
    lo,hi = controls[0][1],controls[-1][1]
    scale_x,scale_y = source.width/guide_width,source.height/guide_height
    records = []
    fitted = []
    for x,y,depth,width,thickness in controls:
        fraction = (y-lo)/(hi-lo)
        if not .37 <= fraction <= .94:
            fitted.append((x,y,depth,width,thickness))
            continue
        center, row = round(x*scale_x),round(y*scale_y)
        readings = []
        for delta in (-4,-2,0,2,4):
            if not 0 <= row+delta < source.height or not 0 <= center < source.width:
                continue
            # Fill small shadow interruptions while preventing an arm or
            # separate white garment from becoming part of the torso width.
            limits = []
            nominal = ceil(width*scale_x*1.3)
            for sign in (-1,1):
                pause = 0
                distance = 0
                for start in range(nominal+1):
                    px = center+sign*start
                    if 0 <= px < source.width and shirt_sample(source.getpixel((px,row+delta))):
                        distance = start
                        pause = 0
                    else:
                        pause += 1
                        if pause > max(2,round(scale_x*4.)):
                            break
                limits.append(distance)
            if min(limits) > width*scale_x*.55:
                readings.append(sum(limits)/(2*scale_x))
        if len(readings) < 3:
            fitted.append((x,y,depth,width,thickness))
            continue
        observed = sorted(readings)[len(readings)//2]
        ratio = min(1.14,max(.92,observed/width))
        new_width = width * (.28+.72*ratio)
        records.append({"row": y, "observed_half_width": round(observed,3),
                        "original": width, "fitted": round(new_width,3)})
        fitted.append((x,y,depth,new_width,thickness))
    return fitted, records


def finish_mtoon(gltf_material, material, properties, name, is_hair):
    """Use neutral cloth lighting and role-specific line weights in MToon."""
    light_shirt = name.startswith(("Atlas shirt","Atlas rib")) or name == "rib"
    if is_hair or light_shirt:
        material["shadeColorFactor"] = [.90,.87,.86] if is_hair else [.91,.89,.95]
        material["giEqualizationFactor"] = .94
    if light_shirt and "baseColorTexture" in properties:
        # A soft fill in the source palette keeps white textile cool across
        # the warm viewer lights. Reuse its UVs and preserve the baked folds.
        gltf_material["emissiveTexture"] = properties["baseColorTexture"].copy()
        gltf_material["emissiveFactor"] = [.04,.12,.19]
    if name.startswith("Atlas shorts") or name == "shorts":
        material["shadeColorFactor"] = [.80,.79,.85]
    # Linear RGB for the small set of plain-color materials. Keep their texture
    # slots and topology as authored.
    neutral = {
        "trim": ([.86,.83,.89], [.71,.67,.76]),
        "shoe": ([.100,.103,.134], [.056,.055,.075]),
        "sole": ([.062,.062,.083], [.033,.033,.045]),
    }
    if name in neutral:
        base,shade = neutral[name]
        properties["baseColorFactor"] = [*base,1.]
        material["shadeColorFactor"] = shade
    emphasis = (.00124 if is_hair else .00113 if name == "skin — Face shell" else
                .00097 if name.startswith(("Atlas shirt","Atlas shorts","shoe","sole")) else 0.)
    if emphasis:
        material.update(outlineWidthMode="worldCoordinates", outlineWidthFactor=emphasis,
                        outlineColorFactor=[.104,.056,.061] if is_hair else [.13,.083,.11],
                        outlineLightingMixFactor=.20)

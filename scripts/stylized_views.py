"""Optional orthographic view alignment and posterior head constraints."""
import json
from pathlib import Path

from PIL import Image


VIEWS = ("front","side","rear","parts","bones")


def load_views(manifest):
    manifest=Path(manifest)
    entries=json.loads(manifest.read_text())
    if "front" not in entries or set(entries)-set(VIEWS):
        raise ValueError("Use named front, side, rear, parts and bones entries")
    opened={}
    for name,entry in entries.items():
        path=manifest.parent/entry["image"]
        with Image.open(path) as raw:
            image=raw.convert("RGBA")
        alpha=image.getchannel("A")
        if alpha.getextrema()[0]==255:
            raise ValueError(f"{name} needs an alpha silhouette")
        landmarks=entry["landmarks"]
        if any(not (0<=x<image.width and 0<=y<image.height) for x,y in landmarks.values()):
            raise ValueError(f"{name} has a landmark outside the canvas")
        _,top=landmarks["crown"]
        _,bottom=landmarks["floor"]
        if bottom-top<image.height*.25:
            raise ValueError(f"{name} landmarks have insufficient height")
        opened[name]=(entry,alpha,top,bottom-top)
    _,front,top,length=opened["front"]
    report={}
    for name,(entry,alpha,y,height) in opened.items():
        scale=length/height
        translate=top-y*scale
        front_landmarks=opened["front"][0]["landmarks"]
        shared=front_landmarks.keys() & entry["landmarks"].keys()
        residuals={key:round((entry["landmarks"][key][1]*scale+translate-front_landmarks[key][1])/length,5)
                   for key in sorted(shared)}
        if max(map(abs,residuals.values()),default=0)>.028:
            raise ValueError(f"{name} landmarks disagree with the front pose: {residuals}")
        report[name]={"vertical_scale":scale,"vertical_translation_px":translate,
                      "relative_landmark_residuals":residuals,
                      "status":"depth constraint" if name=="side" else
                               "reference" if name=="front" else "alignment check"}
    return opened,report


def fit_rear_hair(controls, view_data, report, guide_height):
    if "side" not in view_data:
        return controls
    entry,side,*_=view_data["side"]
    front_height=view_data["front"][1].height
    direction=entry["facing"]
    axis=entry["depth_axis_x"]
    if direction not in ("left","right") or not 0<=axis<side.width:
        raise ValueError("Side view requires facing left/right and a valid depth_axis_x")
    side_fit=report["side"]
    scale=side_fit["vertical_scale"]
    translate=side_fit["vertical_translation_px"]
    rows=[]
    for x,y,d,rx,rd in controls:
        source_y=y/guide_height*front_height
        j=round((source_y-translate)/scale)
        if not 0<=j<side.height:
            rows.append((x,y,d,rx,rd))
            continue
        interval=side.crop((0,j,side.width,j+1)).point(lambda v:255 if v>=128 else 0).getbbox()
        if interval is None:
            rows.append((x,y,d,rx,rd))
            continue
        rear=interval[2]-axis if direction=="left" else axis-interval[0]
        observed=-rear*scale*guide_height/front_height
        anterior=d+rd
        # Guard against assigning a foreground strand or an empty slice to the cap.
        prior=d-rd
        bounded=max(prior-25,min(prior+25,observed,anterior-2))
        posterior=.25*prior+.75*bounded
        rows.append((x,y,(anterior+posterior)/2,rx,(anterior-posterior)/2))
    return rows


def fit_visible_cheeks(controls, source, coordinate_size, skin_anchor, mouth_mask):
    """Fit mildly exposed lower-face widths, retaining a prior through occlusion."""
    width,height=coordinate_size
    image=source.resize((width,height),Image.Resampling.LANCZOS)
    rx,ry=skin_anchor
    anchor=image.getpixel((rx,ry))
    mouth_top=min(y for _,y in mouth_mask)
    pixels=image.load()
    fitted=[]
    measurements=[]
    for x,y,d,half,depth in controls:
        if not mouth_top-14<=y<=mouth_top+24 or half<20:
            fitted.append((x,y,d,half,depth))
            continue
        hit=[]
        for j in range(max(0,round(y)-2),min(height,round(y)+3)):
            def skin(i):
                rgba=pixels[i,j]
                return rgba[3]>=200 and sum(abs(a-b) for a,b in zip(rgba[:3],anchor[:3],strict=True))<=50

            mid=round(x)
            if not any(skin(i) for i in range(max(0,mid-3),min(width,mid+4))):
                continue
            widths=[]
            for direction in (-1,1):
                last=0
                for offset in range(1,round(half+17)):
                    i=mid+direction*offset
                    if not 0<=i<width:
                        break
                    if skin(i):
                        last=offset
                    elif offset-last>(6 if last<8 else 4):
                        break
                widths.append(last)
            if min(widths)>12 and max(widths)<half+16:
                hit.append(min(widths))
        if len(hit)<3:
            fitted.append((x,y,d,half,depth))
            continue
        observed=sorted(hit)[len(hit)//2]
        # A front image conflates the jaw outline and hair in front of it.
        # Use a weak, bounded width update and leave depth to side evidence.
        weight=.68 if y>=mouth_top else .40
        shift=weight*max(-12.,min(12.,observed-half))
        fitted.append((x,y,d,half+shift,depth))
        measurements.append({"row":y,"visible_half_width_px":observed,"template_px":half,
                             "fitted_px":round(half+shift,2)})
    return fitted,measurements


def fit_rear_width(alpha, registration, front_alpha, source_y):
    """Bound a posterior-width correction using matched head silhouette rows."""
    def width(mask, row):
        if not 0 <= row < mask.height:
            return 0
        box = mask.crop((0, row, mask.width, row + 1)).point(
            lambda value: 255 if value >= 200 else 0
        ).getbbox()
        return box[2] - box[0] if box else 0

    scale = registration["vertical_scale"]
    rear_y = (source_y - registration["vertical_translation_px"]) / scale
    front_width = width(front_alpha, round(source_y))
    rear_width = width(alpha, round(rear_y))
    if min(front_width, rear_width) < front_alpha.width * .15:
        return 1.
    return max(.82, min(1., rear_width * scale / front_width))

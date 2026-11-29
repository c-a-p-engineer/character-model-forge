"""Generate Keshin2D layers from a registered RGBA plate and editable part annotations."""
import argparse
import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
import cv2
import numpy as np


def sha(data):
    return hashlib.sha256(data).hexdigest()


def polygons(size, shapes):
    mask = Image.new("L", size)
    pen = ImageDraw.Draw(mask)
    for shape in shapes:
        pen.polygon([tuple(p) for p in shape], fill=255)
    return mask


def layer_from(art, spec):
    alpha = polygons(art.size, spec["include"])
    if spec.get("exclude"):
        alpha = ImageChops.subtract(alpha, polygons(art.size, spec["exclude"]))
    if "color" in spec:
        image = Image.new("RGBA", art.size, spec["color"])
    else:
        image = art.copy()
        alpha = ImageChops.multiply(art.getchannel("A"), alpha)
    if spec.get("ink"):
        red = np.asarray(image.getchannel("R"), dtype=float)
        opacity = np.uint8(np.clip((132-red)*7,0,255))
        alpha = ImageChops.multiply(alpha, Image.fromarray(opacity))
    if spec.get("pink"):
        color = np.asarray(image).copy()
        red, green, blue = (color[..., t].astype(float) for t in range(3))
        region = np.clip((red-125)/45,0,1)*np.clip((195-green)/58,0,1)*np.clip((red-blue)/42,0,1)
        color[...,:3] = np.clip(color[...,:3].astype(float)+region[...,None]*[18,-12,48],0,255)
        image = Image.fromarray(color)
    image.putalpha(alpha.point(lambda v: v if v>=12 else 0))
    return image


def span(mask, axis):
    samples = np.flatnonzero(mask.any(axis=axis))
    if len(samples)<2:
        raise ValueError("Part curves require a visible span of at least two pixels")
    return int(samples[0]),int(samples[-1])


def curve(mask, upper, lower):
    x0,x1=span(mask,0)
    axis=np.arange(x0,x1+1)
    cols = [np.flatnonzero(mask[:,x]) for x in axis]
    used = np.array([x for x,a in zip(axis,cols,strict=True) if len(a)])
    points = [a for a in cols if len(a)]
    u = np.interp(axis,used,[a.min()+upper for a in points])
    l = np.interp(axis,used,[a.max()+lower for a in points])
    return x0,x1,u,l


def mouth_shape(cx,cy,width,opening,bend,ink):
    u=np.linspace(-1,1,65)
    envelope=np.sqrt(np.maximum(0,1-u*u))
    xs=cx+width*u
    mid=cy+bend*envelope
    top=mid-opening*.38*envelope
    bottom=mid+opening*.62*envelope
    shape={"xa":float(xs[0]),"xb":float(xs[-1]),"U":top.tolist(),"Lo":bottom.tolist(),"open":opening>0}
    outline=[(float(x),float(y)) for x,y in zip(xs,top,strict=True)]
    base=[(float(x),float(y)) for x,y in zip(xs,bottom,strict=True)]
    box=(int(cx-width-6),int(min(top)-6),int(cx+width+7),int(max(bottom)+7))
    image=Image.new("RGBA",(box[2]-box[0],box[3]-box[1]))
    draw=ImageDraw.Draw(image)
    def local(line):
        return [(x-box[0],y-box[1]) for x,y in line]
    if opening>0:
        draw.polygon(local(outline+list(reversed(base))),fill="#71323d")
        tongue=[(float(x),float(y-opening*.21*e)) for x,y,e in zip(xs,bottom,envelope,strict=True)]
        if opening>20:
            draw.polygon(local(tongue+list(reversed(base))),fill="#eb777d")
        draw.line(local(base), fill=ink,width=5)
    draw.line(local(outline),fill=ink,width=6)
    return shape,image,box


def build(source, annotation, out, imports=None):
    config=json.loads(annotation.read_text())
    original=source.read_bytes()
    art=Image.open(io.BytesIO(original)).convert("RGBA")
    dims=tuple(config["canvas"])
    if abs(art.width/art.height-dims[0]/dims[1])>.02:
        raise ValueError("Source aspect ratio differs from annotation canvas")
    art=art.resize(dims,Image.Resampling.LANCZOS)
    out.mkdir(parents=True,exist_ok=False)
    (out/"parts").mkdir()
    center, scalp, chin=config["registration"]
    scale=1056/(chin-scalp)
    ox,oy=1500-scale*center,111-scale*scalp
    ymax=round(oy+scale*dims[1])
    model={"view":{"cx":1500,"cy":855,"zoom":1.02},"size":[3000,6000],"yMax":ymax,
      "fit":{"s":scale,"ox":ox,"oy":oy},"neck":{"complete":True},"tune":config["tune"],
      "params":{"mouthForm":0,"browShow":0},"layers":[],"curves":{}}
    masks={}
    boxes={}
    incoming={}
    def append(name,path,layer,x,y):
        number=len(model["layers"])
        file=f"L{number:03}.png"
        layer.save(out/"parts"/file)
        model["layers"].append({"id":number,"name":name,"path":path,"src":file,"x":x,"y":y,
          "w":layer.width,"h":layer.height,"opacity":1,"blend":"normal","clip":False,"hidden":False})

    specs=config["layers"]
    for spec in specs:
        name,path=spec["name"],spec["path"]
        if imports and "import" in spec and (imports/spec["import"]).is_file():
            file=imports/spec["import"]
            image=Image.open(file).convert("RGBA")
            if image.size!=dims:
                raise ValueError(f"{file} must use the registered canvas {dims}")
            incoming[name]=sha(file.read_bytes())
        else:
            image=layer_from(art,spec)
        if spec.get("inpaint"):
            hole=np.asarray(polygons(dims,spec["inpaint"]))
            rgb=cv2.inpaint(np.asarray(image.convert("RGB")).copy(),hole,4,cv2.INPAINT_TELEA)
            clean=Image.fromarray(rgb);clean.putalpha(image.getchannel("A"));image=clean
        box=image.getchannel("A").getbbox()
        if box is None:
            raise ValueError(f"Layer {name} is empty")
        x0,y0,x1,y1=box
        x,y=round(x0*scale+ox),round(y0*scale+oy)
        w,h=round(x1*scale+ox)-x,round(y1*scale+oy)-y
        layer=image.crop(box).resize((w,h),Image.Resampling.LANCZOS)
        append(name,path,layer,x,y)
        boxes[name]=(x,y,w,h)
        if name in config["measure"]:
            canvas=np.zeros((ymax,3000),dtype=bool)
            canvas[y:y+h,x:x+w]=np.asarray(layer.getchannel("A"))>=127
            masks[name]=canvas

    face=masks["輪郭ベース"]
    y0,y1=span(face,1)
    left=np.argmax(face[y0:y1+1],axis=1)
    right=face.shape[1]-1-np.argmax(face[y0:y1+1,::-1],axis=1)
    curves=model["curves"]
    curves["face"]={"y0":y0,"R":((right-left+1)*.5).tolist(),"cx":1500}
    for side in "RL":
        xa,xb,upper,lower=curve(masks["白目"+side],0,1)
        la,lb,_,lash_lower=curve(masks["アイライン線"+side],0,1)
        iy,ix=np.where(masks["瞳ベース"+side])
        by,bx=np.where(masks["眉毛"+side])
        curves["eye"+side]={"xa":xa,"xb":xb,"U":upper.tolist(),"L":lower.tolist(),
          "iris":[float(ix.mean()),float(iy.mean())],
          "lash":{"xa":la,"xb":lb,"Y":lash_lower.tolist()}}
        curves["brow"+side]=[float(bx.mean()),float(by.mean())]

    mx,my=config["mouth_center"]
    cx,cy=round(mx*scale+ox),round(my*scale+oy)
    curves["mouth"]={"xa":cx-28,"xb":cx+28,"Y":[cy]*57}
    for name in ("下唇線","リップ","口内","舌"):
        append(name,"頭/顔/口",Image.new("RGBA",(4,4)),cx,cy)
    keys=model["keyMouth"]={"keys":{}}
    for name,width,height,bend in (
      ("closed",27,0,0),("a",37,46,0),("i",35,11,1),("u",16,17,0),
      ("e",40,27,1),("o",21,39,0),("laugh",47,44,9),
      ("round",24,51,0),("he",30,0,-4),("wavy",27,0,-5),("pout",21,0,-2)):
        shape,img,box=mouth_shape(cx,cy,width,height,bend,config["ink"])
        keys["keys"][name]=shape
        append("口キー_"+name,"頭/顔/口",img,box[0],box[1])
    model["physics"]=[]
    for phys in config["physics"]:
        px,py=(round(phys["anchor"][0]*scale+ox),round(phys["anchor"][1]*scale+oy))
        x,y,w,h=boxes[phys["layer"]]
        model["physics"].append({"id":phys["id"],"label":phys["label"],"type":"sprout","layers":[phys["layer"]],
          "pivot":[(px-x)/w,(py-y)/h],"frame":{"surf":"hair","anchor":[px,py]},
          "gain":.8,"k":112,"c":8,"max":.21})
    (out/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n")
    (out/"build.json").write_text(json.dumps({"source_sha256":sha(original),"canvas":dims,
      "annotation_sha256":sha(annotation.read_bytes()),"registered_imports":incoming,
      "layers":len(model["layers"]),"source":str(source.name)},indent=2)+"\n")
    art.save(out/"reference-plate.png")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","annotation","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--imports",type=Path)
    build(**vars(p.parse_args()))

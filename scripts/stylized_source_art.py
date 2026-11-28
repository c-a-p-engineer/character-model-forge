"""Transfer front illustration detail onto selected, skinned volumetric surfaces."""
from math import ceil

import bpy
from PIL import Image, ImageDraw, ImageFilter


HAIR_COLORS = {"hair", "gold", "hairShade", "hairLight"}
FABRIC_COLORS = {"shirt", "rib", "shorts"}


def eye_tile(source, polygon):
    """Use the annotated eye area and separate the eye ink from skin and hair."""
    mask = Image.new("L",source.size)
    ImageDraw.Draw(mask).polygon(polygon,fill=255)
    box = mask.getbbox()
    selected = source.crop(box)
    alpha = []
    matte = mask.crop(box)
    for (r,g,b,a), region in zip(selected.getdata(),matte.getdata(),strict=True):
        ink = min(1.,max(0.,(170-max(r,g,b))/40))
        white = min(1.,max(0.,(21-(max(r,g,b)-min(r,g,b)))/13)) if min(r,g,b)>150 else 0.
        iris = min(1.,max(0.,(r-g-43)/24)) if r-b>21 else 0.
        alpha.append(round(max(ink,white,iris)*min(a,region)))
    matte.putdata(alpha)
    selected.putalpha(matte)
    return selected,box


def eye_surface(model, source, polygon, label, output):
    image,box = eye_tile(source,polygon)
    path=output/f"original-eye-{label}.png"
    image.save(path)
    ink = bpy.data.images.load(str(path))
    ink.pack()
    ink.filepath=f"//{path.name}"
    x0,y0,x1,y1 = box
    sx,sy = model.guide_width/source.width,model.guide_height/source.height
    columns,rows=ceil((x1-x0)*sx/2),ceil((y1-y0)*sy/2)
    points=[]
    for row in range(rows+1):
        for col in range(columns+1):
            x = (x0+(x1-x0)*col/columns)*sx
            y = (y0+(y1-y0)*row/rows)*sy
            points.append((x,y,model.face_depth(x,y)+.8))
    stride=columns+1
    faces=[(a,a+stride,a+stride+1,a+1) for r in range(rows) for c in range(columns)
           for a in (r*stride+c,)]
    def hide(point):
        x,y,_ = point
        return x,y,model.face_depth(x,y)-3.8
    obj=model.mesh(f"Illustrated eye {label}",points,faces,"ink",lambda p:(("head",1.),),
                   targets={"blink":hide},closed=False)
    uv=obj.data.uv_layers.new()
    for loop in obj.data.loops:
        row,col=divmod(loop.vertex_index,stride)
        uv.data[loop.index].uv=(col/columns,1-row/rows)
    material=bpy.data.materials.new(f"Illustrated eye {label}")
    material.use_nodes=True
    material.surface_render_method="BLENDED"
    nodes=material.node_tree.nodes
    shader=nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=.95
    shader.inputs["Specular IOR Level"].default_value=0
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=ink
    texture.extension="EXTEND"
    material.node_tree.links.new(texture.outputs["Color"],shader.inputs["Base Color"])
    material.node_tree.links.new(texture.outputs["Alpha"],shader.inputs["Alpha"])
    obj.data.materials[0]=material


def projection_masks(source):
    """Accept colors characteristic of each surface, with a narrow fringe for ink."""
    hair,fabric,shorts=Image.new("L",source.size),Image.new("L",source.size),Image.new("L",source.size)
    hair_values,fabric_values,shorts_values=[],[],[]
    for r,g,b,a in source.getdata():
        hair_values.append(255 if a>190 and r>=g-6 and g-b>13 and g>135 else 0)
        cloth= a>160 and b>=r-6 and abs(r-g)<32 and b-g<43
        fabric_values.append(255 if cloth and min(g,b)>152 else 0)
        shorts_values.append(255 if cloth and 45<min(g,b)<145 else 0)
    for mask,values in ((hair,hair_values),(fabric,fabric_values),(shorts,shorts_values)):
        mask.putdata(values)
    return {
        "hair":hair.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.4)),
        "shirt":fabric.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.1)),
        "shorts":shorts.filter(ImageFilter.GaussianBlur(2.0)),
    }


def paint_volumes(model, source, to_linear):
    """Bake per-vertex front colors. The angular mask fades into inferred sides."""
    source=source.resize((768,1152),Image.Resampling.LANCZOS)
    masks=projection_masks(source)
    masks={name:mask.load() for name,mask in masks.items()}
    rgb=source.filter(ImageFilter.GaussianBlur(1.2)).load()
    paint={}
    count=0
    for obj in model.rig.children:
        if obj.type!="MESH" or not obj.data.materials:
            continue
        base=obj.data.materials[0]
        if base.name not in HAIR_COLORS | FABRIC_COLORS:
            continue
        role="hair" if base.name in HAIR_COLORS else "shorts" if base.name=="shorts" else "shirt"
        if obj.name.startswith(("Rear","Back","Nape","Heel")):
            continue
        palette=base.diffuse_color[:3]
        color=obj.data.color_attributes.new("SourceColor","FLOAT_COLOR","POINT")
        obj.data.color_attributes.active_color=color
        obj.data.color_attributes.render_color_index=list(obj.data.color_attributes).index(color)
        for vert in obj.data.vertices:
            gx,gy,_=model.guide(vert.co)
            x,y=int(gx*source.width/model.guide_width),int(gy*source.height/model.guide_height)
            if 0<=x<source.width and 0<=y<source.height:
                r,g,b,a=rgb[x,y]
                angular=min(1.,max(0.,(-vert.normal.y-.15)/.57))
                if role=="hair":
                    support=min(1.,max(0.,(g-120)/36))
                elif role=="shirt":
                    support=min(1.,max(0.,(min(g,b)-134)/52)) if b>=r-9 else 0.
                else:
                    support=.65 if 45<min(g,b)<151 and abs(r-g)<25 else 0.
                strength=.92*angular*masks[role][x,y]/255*a/255*support
                sampled=tuple(to_linear(v/255) for v in (r,g,b))
                result=tuple(old+(new-old)*strength for old,new in zip(palette,sampled,strict=True))
            else:
                result=palette
            color.data[vert.index].color=(*result,1.)
        if base.name not in paint:
            mat=base.copy()
            mat.name="Projected "+base.name
            node=mat.node_tree.nodes.new("ShaderNodeVertexColor")
            node.layer_name=color.name
            shader=mat.node_tree.nodes.get("Principled BSDF")
            mat.node_tree.links.new(node.outputs["Color"],shader.inputs["Base Color"])
            shader.inputs["Specular IOR Level"].default_value=.16
            paint[base.name]=mat
        obj.data.materials[0]=paint[base.name]
        count+=1
    return count

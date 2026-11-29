"""Bake front evidence into ring-surface UVs that standard MToon can consume."""
import bpy
import numpy as np
from PIL import Image, ImageFilter

from stylized_face_flow import ramp, rear_flow
from stylized_source_art import FABRIC_COLORS, HAIR_COLORS, projection_masks


def bake_grid(positions, normals, width, height):
    """Sample the UV grid in its original parameter domain with a periodic seam."""
    row_fraction=np.linspace(0,positions.shape[0]-1,height)
    col_fraction=np.linspace(0,positions.shape[1],width)
    row_index=np.floor(row_fraction).astype(int)
    col_index=np.floor(col_fraction).astype(int)%positions.shape[1]
    next_row=np.minimum(row_index+1,positions.shape[0]-1)
    next_col=(col_index+1)%positions.shape[1]
    ry=(row_fraction-row_index)[:,None,None]
    cx=(col_fraction-np.floor(col_fraction))[None,:,None]

    def sample(grid):
        upper=grid[row_index[:,None],col_index]*(1-cx)+grid[row_index[:,None],next_col]*cx
        lower=grid[next_row[:,None],col_index]*(1-cx)+grid[next_row[:,None],next_col]*cx
        return upper*(1-ry)+lower*ry

    return sample(positions),sample(normals)


def view_texels(additional_views):
    """Precompute color and garment support for each registered view."""
    result = []
    for name,path,entry,alignment in additional_views:
        with Image.open(path) as original:
            full = original.convert("RGBA")
        factor = min(1.,768/full.width)
        rect = full.resize((round(full.width*factor),round(full.height*factor)),Image.Resampling.LANCZOS)
        masks = {role:np.asarray(mask)/255. for role,mask in projection_masks(rect).items()}
        rgb = np.asarray(rect.filter(ImageFilter.GaussianBlur(.8)),dtype=float)
        result.append((name,entry,alignment,factor,rgb,masks))
    return result


def add_view_color(baked, role, xyz, normals, source, guide_width, guide_height, views):
    """Blend only opaque, color-supported textile texels visible from the view."""
    for name,entry,alignment,resize,rgb,masks in views:
        height,width = rgb.shape[:2]
        scale = alignment["vertical_scale"]
        offset = alignment["vertical_translation_px"]
        if name == "rear":
            x = (1. - xyz[:,:,0]/guide_width) * width
            facing = normals[:,:,1]
        else:
            right = entry["facing"] == "right"
            direction = 1. if right else -1.
            x = resize*(entry["depth_axis_x"] + direction*xyz[:,:,2]*source.height/guide_height/scale)
            facing = normals[:,:,0] * -direction
        y = resize * (xyz[:,:,1]*source.height/guide_height-offset)/scale
        col = np.clip(np.rint(x).astype(int),0,width-1)
        row = np.clip(np.rint(y).astype(int),0,height-1)
        observed = rgb[row,col]
        alpha = np.clip((observed[:,:,3]-196)/54,0,1)
        angular = np.clip((facing-.28)/.63,0,1)
        support = masks[role][row,col]
        blend = .82*angular*alpha*support*((x>=0)&(x<width)&(y>=0)&(y<height))
        baked += (observed[:,:,:3]-baked)*blend[:,:,None]


def paint_atlases(model, source, palette, output, rear_reference=None, additional_views=()):
    rear_pixels = None
    if rear_reference:
        rear_path, rear_registration = rear_reference
        with Image.open(rear_path) as rear_image:
            rear_pixels = np.asarray(rear_image.convert("RGBA"), dtype=float)
    views = view_texels(additional_views)
    swatch_dir=output/"atlases"
    swatch_dir.mkdir(exist_ok=True)
    image=source.resize((768,1152),Image.Resampling.LANCZOS)
    masks={role:np.asarray(mask)/255 for role,mask in projection_masks(image).items()}
    pixels=np.asarray(image.filter(ImageFilter.GaussianBlur(1.1)),dtype=float)
    count=0
    for obj,rows,columns in model.atlas_surfaces:
        base=obj.data.materials[0]
        name=base.name
        if name not in HAIR_COLORS | FABRIC_COLORS:
            continue
        if obj.name.startswith(("Rear","Back","Nape","Heel")) and not obj.name.startswith("Rear ribbon lock"):
            continue
        role="hair" if name in HAIR_COLORS else "shorts" if name=="shorts" else "shirt"
        positions=np.asarray([tuple(model.guide(v.co)) for v in obj.data.vertices]).reshape(rows,columns,3)
        normals=np.asarray([tuple(v.normal) for v in obj.data.vertices]).reshape(rows,columns,3)
        xyz,normal=bake_grid(positions,normals,256,256)
        x=np.clip(np.rint(xyz[:,:,0]*image.width/model.guide_width).astype(int),0,image.width-1)
        y=np.clip(np.rint(xyz[:,:,1]*image.height/model.guide_height).astype(int),0,image.height-1)
        paint=pixels[y,x]
        r,g,b,a=np.moveaxis(paint,-1,0)
        angular=np.clip((-normal[:,:,1]-.15)/.57,0,1)
        if role=="hair":
            support=np.clip((g-120)/36,0,1)
        elif role=="shirt":
            support=np.clip((np.minimum(g,b)-134)/52,0,1)*(b>=r-9)
        else:
            support=.65*((np.minimum(g,b)>45)&(np.minimum(g,b)<151)&(abs(r-g)<25))
        weight=.88*angular*masks[role][y,x]*a/255*support
        if role=="hair":
            weight*=.77
        fallback=np.array([int(palette[name][i:i+2],16) for i in (0,2,4)])
        if model.reference_finish:
            if role == "shirt":
                fallback = np.clip(fallback+[5,5,5],0,255)
                weight = np.clip(weight*1.14,0,1)
            if role == "hair":
                fallback = np.clip(fallback+[4,9,9],0,255)
                weight = np.clip(weight*1.16,0,1)
        if model.anime_head and role == "hair" and obj.name.startswith(
            ("Center bangs","Outer bang","Layered bang","Pointed front lock","Side hair","Temple strand")
        ):
            # Overlapping locks receive less of the same projected highlight.
            # Preserve texture contrast mainly where the surface faces forward.
            weight *= .85
        baked=fallback+(paint[:,:,:3]-fallback)*weight[:,:,None]
        if views and role in ("shirt","shorts"):
            add_view_color(baked,role,xyz,normal,source,model.guide_width,model.guide_height,views)
        if getattr(model, "hair_guides", ()) and obj.name.startswith(("Side hair","Side strand","Temple strand")):
            # Use the inward face of the existing locks as the lining.
            inward = normal[:,:,0] * -np.sign(xyz[:,:,0] - model.guide_width / 2)
            tint = np.clip((inward-.03)/.62,0,1)*np.clip((xyz[:,:,1]/model.guide_height-.23)/.095,0,1)
            pink = np.array([int(palette["underHair"][i:i+2],16) for i in (0,2,4)])
            baked += (pink-baked)*tint[:,:,None]*.9
        if obj.name.startswith("Rear ribbon lock"):
            # UV runs root to tip. Add a narrow cross-strand pigment band and
            # keep the lateral edges darker to separate overlapping forms.
            across = np.linspace(0,2*np.pi,256)[None,:]
            along = np.linspace(0,1,256)[:,None]
            bands = 11*np.exp(-((along-.32)/.055)**2) - 15*np.abs(np.cos(across))**5
            baked += bands[:,:,None]*np.array([.8,1.,.85])
            np.clip(baked,0,255,out=baked)
        if obj.name=="Flowed hair cap":
            for j,column in enumerate(np.linspace(0,2,256)):
                if column<1:
                    continue
                u=column-1
                mask=ramp(0.,.17,u)*(1.-ramp(.83,1.,u))
                for i,(_,height,_) in enumerate(xyz[:,j]):
                    valley,_=rear_flow(height,u)
                    fade=ramp(65.,113.,height)*(1.-ramp(222.,232.,height))
                    # An inferred low-contrast pigment line shares the mesh groove.
                    baked[i,j]-=np.array([15.,19.,20.])*valley*mask*fade
            if rear_pixels is not None:
                h, w = rear_pixels.shape[:2]
                tx = np.clip(np.rint((1 - xyz[:,:,0] / model.guide_width) * w).astype(int),0,w-1)
                mapped_y = xyz[:,:,1] * source.height / model.guide_height
                ty = np.rint((mapped_y - rear_registration["vertical_translation_px"]) /
                             rear_registration["vertical_scale"]).astype(int)
                observed = rear_pixels[np.clip(ty,0,h-1),tx]
                red,green,blue,alpha = np.moveaxis(observed,-1,0)
                # Copy pigment only on back-facing, opaque, warm-colored texels.
                # Hair texture contributes detail but retains the Forge palette.
                opaque = np.clip((alpha-198)/42,0,1)
                inside = ((ty>=0)&(ty<h))*opaque
                warm = np.clip((red-green-2)/22,0,1)*np.clip((green-blue-6)/24,0,1)
                facing = np.clip((normal[:,:,1]-.30)/.55,0,1)
                tone = np.clip((green-207)/72,-.90,.48)
                pigment = inside*warm*facing*tone
                # Soften the mask boundaries in UV space to avoid broken ink
                # segments, aliasing and cutout seams at the temples.
                field = Image.fromarray(np.rint((pigment+1)*127.5).astype("uint8"))
                smooth_pigment = np.asarray(field.filter(ImageFilter.GaussianBlur(1.25)))/127.5-1
                baked += smooth_pigment[:,:,None]*np.array([13.,17.,16.])
            np.clip(baked,0,255,out=baked)
        # Pad the texture seam with the same periodic column from either side.
        baked[:,-1]=baked[:,0]
        path=swatch_dir/(obj.name.replace(" ","-")+".png")
        Image.fromarray(np.rint(baked).astype("uint8")).save(path)
        uv=obj.data.uv_layers.new(name="Ring atlas")
        for polygon in obj.data.polygons:
            ids=[divmod(obj.data.loops[loop].vertex_index,columns) for loop in polygon.loop_indices]
            seam=any(col==0 for _,col in ids) and any(col==columns-1 for _,col in ids)
            for loop,(row,col) in zip(polygon.loop_indices,ids,strict=True):
                uv.data[loop].uv=(1. if seam and col==0 else col/columns,1-row/(rows-1))
        material=base.copy()
        material.name=f"Atlas {name} — {obj.name}"
        texture=material.node_tree.nodes.new("ShaderNodeTexImage")
        texture.image=bpy.data.images.load(str(path))
        texture.image.pack()
        texture.image.filepath=f"//atlases/{path.name}"
        shader=material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Specular IOR Level"].default_value=.16
        material.node_tree.links.new(texture.outputs["Color"],shader.inputs["Base Color"])
        obj.data.materials[0]=material
        count+=1
    return count

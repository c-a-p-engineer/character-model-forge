"""Attach skinned, inferred relief behind the source-painted Paper surfaces."""

import bmesh
import bpy
from PIL import Image, ImageFilter

from hybrid_geometry import relief_mesh


def representative(image, box):
    tile = image.crop(box)
    # Quantization of only opaque pixels excludes transparent RGB and suppresses ink outliers.
    colors = [rgba[:3] for rgba in tile.getdata() if rgba[3]>=180]
    if not colors:
        return None
    swatches = Image.new("RGB",(len(colors),1))
    swatches.putdata(colors)
    reduced = swatches.quantize(colors=8)
    _,index = max(reduced.getcolors(),key=lambda pair:pair[0])
    return tuple(reduced.getpalette()[3*index:3*index+3])


def rear_texture(image, head_limit=None):
    width,height = image.size
    step = max(4,height//24)
    crown = representative(image,(0,0,width,max(step,(head_limit or 0)//3))) if head_limit else None
    previous = representative(image,(0,0,width,height))
    atlas = Image.new("RGB",(width,height))
    for y in range(0,height,step):
        color = crown if crown and y<head_limit else representative(image,(0,y,width,min(y+step,height)))
        if color is not None:
            previous = color
        atlas.paste(previous,(0,y,width,min(y+step,height)))
    return atlas.filter(ImageFilter.GaussianBlur(step/3))


def attach_relief(rig, name, image, origin, topology, layer_depth, world, directory, head_limit=None):
    points,faces = relief_mesh(image,origin,topology)
    if not faces:
        raise ValueError(f"Relief silhouette is under-resolved for {name}")
    # A shallow front cap stays behind the source ink, while inward distance
    # shapes the inferred back. Depth is proportional to the model's pixel scale.
    pixel_scale = world((0,0))[2]-world((0,1))[2]
    near = min(-.007,layer_depth-.012)
    front = [world(xy,near) for xy,_,_ in points]
    back = [world(xy,near-.002-depth*pixel_scale*2.05) for xy,_,depth in points]
    data = bpy.data.meshes.new("relief-"+name)
    data.from_pydata(front+back,[],faces)
    mesh = bmesh.new()
    mesh.from_mesh(data)
    try:
        bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
        invalid_edges = sum(not edge.is_manifold or not edge.is_contiguous for edge in mesh.edges)
        zero_faces = sum(face.calc_area()<1e-13 for face in mesh.faces)
        duplicate_vertices = len(mesh.verts)-len({tuple(round(value,8) for value in vertex.co)
                                                 for vertex in mesh.verts})
        if invalid_edges or zero_faces or duplicate_vertices:
            raise ValueError(f"Invalid relief {name}: {invalid_edges} edges, {zero_faces} faces, {duplicate_vertices} duplicate vertices")
        mesh.to_mesh(data)
    finally:
        mesh.free()
    data.update()
    obj = bpy.data.objects.new(data.name,data)
    bpy.context.collection.objects.link(obj)
    obj.parent = rig
    width,height = image.size
    uv = data.uv_layers.new()
    for loop in data.loops:
        x,y = points[loop.vertex_index%len(points)][0]
        uv.data[loop.index].uv = ((x-origin[0])/width,1-(y-origin[1])/height)
    for face in data.polygons:
        face.use_smooth = True
    tile = directory/(data.name+".png")
    rear_texture(image,head_limit).save(tile)
    mat = bpy.data.materials.new(data.name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(tile))
    mat.node_tree.links.new(node.outputs["Color"],mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    data.materials.append(mat)
    groups = {}
    for i,(_,skin,_) in enumerate(points):
        for bone,weight in skin:
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([i,i+len(points)],weight,"REPLACE")
    obj.modifiers.new("Relief skin","ARMATURE").object = rig
    return {"vertices":len(data.vertices),"faces":len(data.polygons),"boundary_or_nonmanifold_edges":invalid_edges,
            "zero_area_faces":zero_faces,"duplicate_vertices":duplicate_vertices}

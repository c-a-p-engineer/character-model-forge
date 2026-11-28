"""Silhouette-derived relief geometry in source pixels, independent of Blender."""
from collections import Counter

from PIL import Image, ImageFilter


def interpolate(points, weights, index, factors):
    xy = tuple(sum(points[i][axis]*f for i,f in zip(index,factors,strict=True)) for axis in range(2))
    skin = {}
    for i,factor in zip(index,factors,strict=True):
        for bone,weight in weights[i]:
            skin[bone] = skin.get(bone,0)+factor*weight
    strongest = sorted(skin.items(),key=lambda pair:-pair[1])[:4]
    total = sum(weight for _,weight in strongest)
    return xy,tuple((bone,weight/total) for bone,weight in strongest if weight > 0)


def relief_field(image):
    """Approximate inward distance using square erosions on a bounded raster."""
    width,height = image.size
    scale = 256/max(width,height)
    size = (max(1,round(width*scale)),max(1,round(height*scale)))
    alpha = image.getchannel("A").resize(size,Image.Resampling.BOX)
    mask = alpha.point(lambda a:255 if a>=108 else 0)
    # The backing ends slightly inside the visible front's line/art edge.
    inner = mask.filter(ImageFilter.MinFilter(3))
    depth = [0]*(size[0]*size[1])
    layer = inner
    for _ in range(18):
        for i,value in enumerate(layer.tobytes()):
            if value:
                depth[i] += 1
        layer = layer.filter(ImageFilter.MinFilter(3))
        if layer.getbbox() is None:
            break
    alpha_bytes = inner.tobytes()

    def sample(x,y):
        u = max(0,min(size[0]-1,x*scale-.5))
        v = max(0,min(size[1]-1,y*scale-.5))
        i,j = int(u),int(v)
        dx,dy = u-i,v-j
        ids = (j*size[0]+i,j*size[0]+min(i+1,size[0]-1),
               min(j+1,size[1]-1)*size[0]+i,min(j+1,size[1]-1)*size[0]+min(i+1,size[0]-1))
        factors = ((1-dx)*(1-dy),dx*(1-dy),(1-dx)*dy,dx*dy)
        value = sum(alpha_bytes[k]*f for k,f in zip(ids,factors,strict=True))/255
        distance = sum(depth[k]*f for k,f in zip(ids,factors,strict=True))/scale
        if not 0<x<width or not 0<y<height:
            return -1.,0.
        # Offset slightly from common bilinear sample values to avoid zero-area cuts.
        return value-.497,distance

    return sample


def relief_mesh(image, origin, topology, divisions=3):
    points,_,quads,weights = topology
    field = relief_field(image)
    grid = []
    grid_keys = {}
    triangles = []
    for quad in quads:
        rows = []
        for j in range(divisions+1):
            row = []
            for i in range(divisions+1):
                a,b = i/divisions,j/divisions
                factors = ((1-a)*(1-b),a*(1-b),a*b,(1-a)*b)
                key = tuple(sorted((k,round(f,8)) for k,f in zip(quad,factors,strict=True) if f))
                if key not in grid_keys:
                    xy,skin = interpolate(points,weights,quad,factors)
                    level,depth = field(xy[0]-origin[0],xy[1]-origin[1])
                    grid_keys[key] = len(grid)
                    grid.append((xy,skin,level,depth))
                row.append(grid_keys[key])
            rows.append(row)
        for j in range(divisions):
            for i in range(divisions):
                a,b = rows[j][i:i+2]
                d,c = rows[j+1][i:i+2]
                triangles.extend(((a,b,c),(a,c,d)))

    output = []
    indices = {}
    fronts = []

    def store(key, point):
        if key not in indices:
            indices[key] = len(output)
            output.append(point)
        return indices[key]

    for face in triangles:
        ring = []
        for a,b in zip(face,(*face[1:],face[0]),strict=True):
            pa,sa,la,da = grid[a]
            pb,sb,lb,db = grid[b]
            if la>0:
                ring.append(store((a,),(pa,sa,da)))
            if (la>0) != (lb>0):
                t = la/(la-lb)
                xy,skin = interpolate((pa,pb),(sa,sb),(0,1),(1-t,t))
                ring.append(store(tuple(sorted((a,b))),(xy,skin,0.)))
        for k in range(1,len(ring)-1):
            fronts.append((ring[0],ring[k],ring[k+1]))

    count = len(output)
    edges = Counter(tuple(sorted((a,b))) for face in fronts for a,b in zip(face,(*face[1:],face[0]),strict=True))
    walls = []
    for face in fronts:
        for a,b in zip(face,(*face[1:],face[0]),strict=True):
            if edges[tuple(sorted((a,b)))] == 1:
                walls.append((b,a,a+count,b+count))
    backs = [tuple(i+count for i in reversed(f)) for f in fronts]
    return output, fronts+backs+walls

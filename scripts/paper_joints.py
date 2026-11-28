"""Source-space topology and skin weights for the continuous Paper VRM backend."""
from bisect import bisect_right
from math import hypot

from PIL import Image, ImageChops, ImageDraw


def smooth(a, b, value):
    t = min(1., max(0., (value-a)/(b-a)))
    return t*t*(3-2*t)


def mix(a, b, t):
    return tuple(x+(y-x)*t for x, y in zip(a, b, strict=True))


def distance(a, b):
    return hypot(a[0]-b[0], a[1]-b[1])


def inferred_shoulder(pivot, side):
    cuff = pivot["arm_"+side]
    elbow = pivot["forearm_"+side]
    # move the socket inside the sleeve, opposite the exposed forearm
    return cuff[0] + .60*(cuff[0]-elbow[0]), cuff[1] + .97*(cuff[1]-elbow[1])


def opaque_points(image, origin):
    width = image.width
    return [(origin[0]+i % width+.5, origin[1]+i//width+.5)
            for i, alpha in enumerate(image.getchannel("A").getdata()) if alpha >= 64]


def hair_path(renderer, part):
    root = part["pivot"]
    art = renderer.tiles[part["file"]]
    points = opaque_points(art, part["origin"])
    # Find the directed curl using the upper body of the lock and the tail
    # farthest from the root. Percentile bands suppress isolated pixels.
    if not points:
        raise ValueError("The hair anchor requires a visible tuft mask")
    xs = sorted(x for x, _ in points)
    trim = len(xs) // 50
    lo, hi = xs[trim], xs[-1-trim]
    sign = 1 if hi-root[0] >= root[0]-lo else -1
    run = max(sign*(x-root[0]) for x, _ in points)
    rise = max(root[1]-y for _, y in points)
    upper = [(x, y) for x, y in points if y < root[1]-.43*rise]
    ends = []
    for fraction in (.06, .42, .86):
        center = root[0] + sign * fraction * run
        closest = sorted((upper or points) if fraction < .8 else points, key=lambda p: abs(p[0]-center))
        section = closest[:max(8, len(points)//16)]
        ends.append(tuple(sum(p[axis] for p in section)/len(section) for axis in (0, 1)))
    return (root, *ends)


def composite(renderer, names, reference, root_bone=None):
    """Share one alpha texture across skin splits; infer short hidden join fill."""
    lookup = {p["id"]: p for p in renderer.parts}
    parts = [lookup[name] for name in names]
    canvas = Image.new("RGBA", reference.size)
    if root_bone is not None:
        cap = parts[0].get("underpaint")
        if cap:
            sample = renderer.tiles[cap["file"]]
            bbox = sample.getchannel("A").getbbox()
            width, height = bbox[2]-bbox[0], bbox[3]-bbox[1]
            point = parts[0]["pivot"]
            color = sample.getpixel((sample.width//2, sample.height//2))[:3]
            # Extend 1/3 of the local join radius behind the garment. This fill
            # deliberately has no border stroke: the visible ink comes from the source.
            center = mix(point, root_bone, .32)
            rx = width * .42
            ry = height * .49
            draw = ImageDraw.Draw(canvas)
            draw.ellipse((center[0]-rx, center[1]-ry, center[0]+rx, center[1]+ry),
                         fill=(*color, 255))
            canvas.putalpha(ImageChops.multiply(canvas.getchannel("A"), reference.getchannel("A")))
    for part in sorted(parts, key=lambda item: item["z"]):
        canvas.alpha_composite(renderer.tiles[part["file"]], tuple(part["origin"]))
    bounds = canvas.getchannel("A").point(lambda a: 255 if a >= 24 else 0).getbbox()
    if not bounds:
        raise ValueError(f"Empty surface: {names}")
    x0, y0, x1, y1 = bounds
    bounds = (max(0,x0-2), max(0,y0-2), min(canvas.width,x1+2), min(canvas.height,y1+2))
    return canvas.crop(bounds), bounds[:2]


def limb_mesh(image, origin, pivots, bones):
    """Continuous rows along a limb, with clustered rings on both sides of each hinge."""
    root, hinge, end = pivots
    length = distance(root, end)
    if length < 1:
        raise ValueError(f"Coincident limb endpoints for {bones[0]}")
    axis = tuple((p-q)/length for p, q in zip(end,root,strict=True))
    across = (-axis[1],axis[0])

    def project(point):
        dx, dy = point[0]-root[0], point[1]-root[1]
        return dx*axis[0]+dy*axis[1], dx*across[0]+dy*across[1]

    pixels = sorted(project(p) for p in opaque_points(image,origin))
    if not pixels:
        raise ValueError(f"No opaque limb pixels for {bones[0]}")
    offsets = [p[0] for p in pixels]
    start, stop = offsets[0]-2, offsets[-1]+2
    joints = [project(hinge)[0], project(end)[0]]
    if not 0 < joints[0] < joints[1]:
        raise ValueError(f"Unordered limb pivots for {bones[0]} in the reference pose")
    radii = []
    for index, joint in enumerate(joints):
        nearby = [u for _,u in pixels[bisect_right(offsets,joint-3):bisect_right(offsets,joint+3)]]
        width = max(nearby)-min(nearby) if nearby else length*.10
        # The deeper hinge needs room on both sides to spread the bend.
        fraction = .59 if index == 0 else .37
        local_width = width * (1.3 if index == 0 else .90)
        radii.append(min((joints[1]-joints[0])*fraction, max(local_width, length*.10)))
    rings = {start,stop}
    for joint,radius in zip(joints,radii,strict=True):
        rings.update(joint + radius*t for t in (-1,-.72,-.44,-.22,0,.22,.44,.72,1)
                     if start < joint+radius*t < stop)
    # Large strips on rigid sections; local rings above carry the bending.
    for t in (.15,.34,.67,.92):
        rings.add(mix((start,),(stop,),t)[0])
    rings = spaced(rings, start, stop, length*.005)
    bands=[]
    for low,high in zip(rings,rings[1:]):
        sample=[u for _,u in pixels[bisect_right(offsets,low-1):bisect_right(offsets,high+1)]]
        bands.append((min(sample)-2,max(sample)+2) if sample else None)
    points=[]; uvs=[]; weights=[]; faces=[]
    for row,s in enumerate(rings):
        neighbors = [b for b in bands[max(0,row-1):row+1] if b]
        low=min(b[0] for b in neighbors) if neighbors else min(p[1] for p in pixels)-2
        high=max(b[1] for b in neighbors) if neighbors else max(p[1] for p in pixels)+2
        middle,tip=[smooth(at-r,at+r,s) for at,r in zip(joints,radii,strict=True)]
        middle=max(middle,tip)
        for index in range(5):
            u=low+(high-low)*index/4
            x=root[0]+s*axis[0]+u*across[0]; y=root[1]+s*axis[1]+u*across[1]
            points.append((x,y))
            uvs.append(((x-origin[0])/image.width,1-(y-origin[1])/image.height))
            weights.append(tuple(zip(bones,(1-middle,middle-tip,tip),strict=True)))
            if row and index:
                i=row*5+index
                # Reverse source-space winding so the surface faces Blender -Y.
                faces.append((i-6,i-5,i,i-1))
    return points,uvs,faces,weights


def spaced(values, start, stop, minimum):
    result = [start]
    for value in sorted(values):
        if value - result[-1] >= minimum and stop - value >= minimum:
            result.append(value)
    return [*result, stop]


def trunk_mesh(image, origin, pivot, shoulders, head_detail=False):
    """A shared torso/neck/head surface with garment weights near shoulders and hips."""
    x0,y0=origin; x1,y1=x0+image.width,y0+image.height
    neck=pivot["head"]; center=neck[0]
    hip_y=sum(pivot["thigh_"+side][1] for side in "lr")/2
    scale=max(4.,abs(hip_y-neck[1]))
    neck_r=scale*.09
    # Topology is sparse in the rigid face and trunk, dense where weights change.
    xs={x0,x1,center}; ys={y0,y1}
    if head_detail:
        ys.update(y0+(neck[1]-y0)*fraction for fraction in (.2,.4,.6,.8))
    for side in "lr":
        cuff=pivot["arm_"+side]; shoulder=shoulders[side]; hip=pivot["thigh_"+side]
        for value in (cuff[0],shoulder[0],hip[0]):
            xs.update(value + scale*t for t in (-.08,-.04,0,.04,.08))
        ys.update(shoulder[1]+(cuff[1]-shoulder[1])*t for t in (0,.15,.32,.5,.68,.85,1,1.12))
    ys.update(neck[1]+neck_r*t for t in (-1,-.67,-.33,0,.33,.67,1))
    ys.update(hip_y+scale*t for t in (-.19,-.14,-.10,-.07,-.04,0,.04))
    xs = spaced(xs, x0, x1, scale*.009)
    ys = list(reversed(spaced(ys, y0, y1, scale*.009)))
    points=[];uvs=[];weights=[];faces=[]
    for row,y in enumerate(ys):
        for col,x in enumerate(xs):
            side="l" if x<center else "r"
            direction=-1 if side=="l" else 1
            anatomical="right" if side=="l" else "left"
            cuff=pivot["arm_"+side]; shoulder=shoulders[side]
            span=max(scale*.08,abs(cuff[0]-shoulder[0]))
            lateral=direction*(x-shoulder[0])
            sleeve=smooth(-span*.46,span*.72,lateral)*smooth(shoulder[1]-scale*.05,cuff[1]-scale*.07,y)
            sleeve*=1-smooth(cuff[1]+scale*.015,cuff[1]+scale*.095,y)
            head=(1-smooth(neck[1]-neck_r,neck[1]+neck_r,y))
            hip=smooth(hip_y-scale*.18,hip_y+scale*.02,y)*smooth(0,scale*.12,abs(x-center))
            rest=1-head
            weights.append((("head",head),(anatomical+"UpperArm",rest*sleeve),
                            (anatomical+"UpperLeg",rest*(1-sleeve)*hip),
                            ("chest",rest*(1-sleeve)*(1-hip))))
            points.append((x,y));uvs.append(((x-x0)/image.width,1-(y-y0)/image.height))
            if row and col:
                i=row*len(xs)+col
                faces.append((i-len(xs)-1,i-len(xs),i,i-1))
    return points,uvs,faces,weights

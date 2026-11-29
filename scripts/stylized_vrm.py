"""Build the four-head fixture as an editable, volumetric VRM 1.0."""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import struct
import sys

import addon_utils
import bmesh
import bpy
from mathutils import Vector
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paper_vrm import ADDON, REQUIRED, skeleton
from rig import Renderer, write_json
from anime_surface_mesh import leaf_offsets, rear_panels
from stylized_anime_head import cap_hem, face_relief, layered_lens
from stylized_detail import FINGERS, build_hand, sleeve_opening, transcription
from stylized_source_art import eye_surface, paint_volumes
from stylized_surface import DENSITIES, counts, lock_section, material_style
from stylized_face_flow import orbital_depth, orbital_guides, orbital_rows, rear_hair_offset
from stylized_reference_finish import fit_shirt_rows
from stylized_hair_ribbons import hem_offset, ribbon_rows
from stylized_views import fit_rear_width, fit_rear_hair, fit_visible_cheeks, load_views

# Design points use the fixture's 433 × 650 guide and depth in the same units.
GUIDE_HEIGHT = 650
GUIDE_WIDTH = 433
HEAD_PROFILE = [(216,75,8,1,3),(216,84,8,27,25),(216,103,8,49,44),
    (216,130,8,61,57),(216,153,9,65,60),(216,177,9,65,57),
    (216,192,8,62,54),(216,206,8,52,47),(216,216,7,39,34),
    (216,224,6,24,22),(216,227,6,7,9),(216,228,6,1,2)]
VISEMES = ("aa", "ih", "ou", "ee", "oh")
PALETTE = {
    "skin": "FFE0CA", "ear": "F2AC94", "blush": "EE9A92",
    "hair": "F6CA8F", "gold": "FFDA9F", "hairShade": "D6986D", "underHair": "C77F83",
    "ink": "49232A", "brow": "936044", "white": "FFF7F0", "iris": "B62F47",
    "irisLight": "F1636C", "pupil": "64263A", "shirt": "F2EDF7", "rib": "D6CCE1",
    "shorts": "4C4658", "trim": "E1D8E2", "shoe": "655D70", "sole": "3A3440",
    "hole": "322F39", "hairLight": "FFE2B6", "crease": "C8B9D3", "creaseLight": "E0D7EB", "tongue": "DE767F",
}


def linear(channel):
    return channel / 12.92 if channel <= .04045 else ((channel + .055) / 1.055)**2.4


def material(name):
    found = bpy.data.materials.get(name)
    if found:
        return found
    color = tuple(linear(int(PALETTE[name][i:i+2], 16) / 255) for i in (0, 2, 4))
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = .88
    return mat


def weights(joint):
    return ((joint, 1.),)


def smooth(a, b, x):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


def catmull(a, b, c, d, t):
    return .5 * ((2*b) + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t*t*t)


def interpolate(rows, steps=4):
    for i in range(len(rows)-1):
        previous = rows[max(0, i-1)]
        following = rows[min(len(rows)-1, i+2)]
        for step in range(steps):
            yield tuple(catmull(a,b,c,d,step/steps) for a,b,c,d in
                        zip(previous,rows[i],rows[i+1],following,strict=True))
    yield rows[-1]


class Model:
    guide_width = GUIDE_WIDTH
    guide_height = GUIDE_HEIGHT
    head_profile = HEAD_PROFILE
    face_rings = list(interpolate(HEAD_PROFILE,steps=8))
    eyes = ()
    detailed_flow = False
    anime_head = False
    mesh_architecture = None
    reference_finish = False
    material = staticmethod(material)

    def __init__(self, renderer, rig, world, budget, lens_locks):
        self.renderer = renderer
        self.budget = budget
        self.lens_locks = lens_locks
        self.atlas_surfaces = []
        self.rig = rig
        self.world = world
        self.sx = renderer.rig["canvas"][0] / GUIDE_WIDTH
        self.sy = renderer.rig["canvas"][1] / GUIDE_HEIGHT
        self.refresh_pivots()

    def refresh_pivots(self):
        self.pivots = {bone.name: self.guide(bone.head_local) for bone in self.rig.data.bones}

    def point(self, point):
        x, y, depth = point
        return self.world((x*self.sx, y*self.sy), depth*self.sy*1.6/self.renderer.rig["canvas"][1])

    def guide(self, point):
        x, y, z = point
        return Vector((GUIDE_WIDTH/2 + x/(1.6/GUIDE_HEIGHT)/self.sx*self.sy,
                       GUIDE_HEIGHT-z/(1.6/GUIDE_HEIGHT), -y/(1.6/GUIDE_HEIGHT)))

    def mesh(self, name, points, faces, color, influence, targets=None, closed=True, surface=None):
        data = bpy.data.meshes.new(name)
        data.from_pydata([self.point(surface(p) if surface else p) for p in points], [], faces)
        if closed:
            topology = bmesh.new()
            topology.from_mesh(data)
            bmesh.ops.recalc_face_normals(topology, faces=list(topology.faces))
            topology.to_mesh(data)
            topology.free()
        data.update()
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        data.materials.append(material(color))
        for polygon in data.polygons:
            polygon.use_smooth = True
        obj.parent = self.rig
        modifier = obj.modifiers.new("Humanoid skin", "ARMATURE")
        modifier.object = self.rig
        groups = {}
        for index, point in enumerate(points):
            for joint, amount in influence(point):
                if amount <= 0:
                    continue
                if joint not in groups:
                    groups[joint] = obj.vertex_groups.new(name=joint)
                groups[joint].add([index], amount, "REPLACE")
        if targets:
            obj.shape_key_add(name="Basis")
            for preset, target in targets.items():
                shape = obj.shape_key_add(name=preset)
                for vert, point in zip(shape.data, points, strict=True):
                    vert.co = self.point(target(point))
                expression = getattr(self.rig.data.vrm_addon_extension.vrm1.expressions.preset,preset)
                binding = expression.morph_target_binds.add()
                binding.node.mesh_object_name = obj.name
                binding.index = shape.name
                binding.weight = 1
        return obj

    def rings(self, name, rows, color, influence, samples=24):
        points = [p for row in rows for p in row]
        faces = [
            (a+j, a+(j+1)%samples, a+samples+(j+1)%samples, a+samples+j)
            for a in range(0,len(points)-samples,samples) for j in range(samples)
        ]
        faces.extend((tuple(reversed(range(samples))),tuple(range(len(points)-samples,len(points)))))
        obj=self.mesh(name, points, faces, color, influence)
        self.atlas_surfaces.append((obj,len(rows),samples))
        return obj

    def lathe(self, name, controls, color, influence, samples=32, steps=4):
        samples,steps=counts(samples,steps,self.budget,"face" if name=="Head" else "body")
        rows = [[(x+max(.25,rx)*cos(t), y, d+max(.25,rd)*sin(t))
                 for t in (2*pi*n/samples for n in range(samples))]
                for x,y,d,rx,rd in interpolate(controls,steps)]
        return self.rings(name, rows, color, influence, samples)

    def ball(self, name, center, scale, color, joint="head"):
        x, y, d = center
        rx, ry, rd = scale
        # Narrow poles are capped by the surface builder.
        samples,spans=counts(32,16,self.budget,"face" if joint=="head" else "body")
        controls = [(x,y+ry*cos(pi*j/spans),d,max(.15,rx*sin(pi*j/spans)),max(.15,rd*sin(pi*j/spans)))
                    for j in range(spans,-1,-1)]
        rows = [[(cx+a*cos(t), cy, depth+b*sin(t)) for t in (2*pi*n/samples for n in range(samples))]
                for cx,cy,depth,a,b in controls]
        return self.rings(name, rows, color, lambda p: weights(joint), samples=samples)

    def tube(self, name, controls, color, influence, samples=16, steps=4):
        feature = "finger" if name.startswith("Finger") else "face" if name in ("Mouth","Smile") else "body"
        samples,steps=counts(samples,steps,self.budget,feature)
        lens=self.lens_locks and color in ("hair","gold","hairShade","underHair","hairLight")
        layered = self.anime_head and lens and name.startswith(
            ("Center bangs","Outer bang","Layered bang","Pointed front lock","Side hair","Temple strand"))
        strips = self.mesh_architecture and layered and (
            self.mesh_architecture == "H" or name.startswith(("Center bangs","Outer bang","Layered bang"))
        )
        if strips:
            samples,steps = 8,2
        locations = list(interpolate(controls,steps))
        rows = []
        for i,(x,y,d,rx,rd) in enumerate(locations):
            point = Vector((x,y,d))
            axis = (Vector(locations[min(i+1,len(locations)-1)][:3]) -
                    Vector(locations[max(i-1,0)][:3])).normalized()
            side = Vector((axis.y,-axis.x,0)).normalized()
            if not side.length:
                side = Vector((1,0,0))
            forward = side.cross(axis)
            row=[]
            # Thin large lens sections while preserving more support at the root
            # and leaving already-thin strands and the animated tuft intact.
            if lens and getattr(self, "refine_hair", False) and name != "Cowlick":
                position = i / (len(locations) - 1)
                thickness = .85 - .30 * smooth(.12, .85, position)
                rd -= max(0., rd - 5.) * (1. - thickness)
            if getattr(self, "hair_guides", ()) and ("bang" in name.lower() or "front lock" in name):
                position = i / (len(locations) - 1)
                rd *= .94 - .36 * smooth(.22, .95, position)
                rx *= 1. - .35 * smooth(.68, 1., position)
                point.z -= 2.4 * (1. - smooth(.05, .35, position))
            if layered:
                t = i / (len(locations)-1)
                rd *= .83-.29*smooth(.30,.95,t)
                rx *= 1.-.22*smooth(.69,1.,t)
                point.z -= 2.2*(1.-smooth(0.,.33,t))
                if name == "Center bangs":
                    point.y += 4.5*smooth(.52,1.,t)
            if strips:
                cross = leaf_offsets(rx,rd,self.mesh_architecture=="H")
                rows.append([point+side*u+forward*v for u,v in cross])
                continue
            for j in range(samples):
                angle=2*pi*j/samples
                width,depth=max(.1,rx),max(.1,rd)
                if layered:
                    u,v=layered_lens(angle,width,depth)
                elif lens:
                    u,v=lock_section(angle,width,depth)
                else:
                    u,v=width*cos(angle),depth*sin(angle)
                row.append(point+side*u+forward*v)
            rows.append(row)
        return self.rings(name, rows, color, influence, samples)

    def head_section(self, y):
        for a,b in zip(self.face_rings,self.face_rings[1:]):
            if a[1]<=y<=b[1]:
                weight=(y-a[1])/(b[1]-a[1])
                return tuple(u+(v-u)*weight for u,v in zip(a,b,strict=True))
        return self.face_rings[-1]

    def face_depth(self, x, y):
        center,_,d,rx,rd = self.head_section(y)
        frontal=sqrt(max(.018,1-((x-center)/rx)**2))
        if not self.face_rings[0][1] <= y <= self.face_rings[-1][1]:
            return d
        return d+rd*frontal+self.posed_face_relief(x,y,center,frontal)

    def posed_face_relief(self, x, y, center, frontal):
        depth = orbital_depth(x,y,frontal,self.eyes)
        if self.anime_head:
            depth += face_relief(x,y,center,frontal)
        return depth

    def detailed_head(self):
        samples,steps=counts(80,8,self.budget,"face")
        levels,angles=orbital_rows(list(interpolate(self.head_profile,steps)),samples,self.eyes)
        if self.anime_head:
            levels = sorted(set(levels) | {174.,181.,185.,188.,191.,195.,199.,213.,216.,219.})
            angles = sorted(set(angles) | {pi/2+i*.028 for i in range(-5,6)})
        rings=[]
        for y in levels:
            cx,_,d,rx,rd=self.head_section(y)
            row=[]
            for angle in angles:
                x=cx+rx*cos(angle)
                frontal=sin(angle)
                depth=d+rd*frontal+self.posed_face_relief(x,y,cx,frontal)
                row.append((x,y,depth))
            rings.append(row)
        head = self.rings("Head",rings,"skin",lambda p: weights("head"),len(angles))
        if self.reference_finish:
            skin = head.data.materials[0].copy()
            skin.name = "skin — Face shell"
            head.data.materials[0] = skin
        return head

    def paneled_hair(self, controls, influence, posterior_width):
        # Keep the crown under the rear bands and close above the hem so
        # their tips own the outer silhouette.
        guides = self.surface_guides
        support = [*controls[:6], *((controls[5][0], *row) for row in guides["backing_hem"])]
        rings=[]
        for x,y,d,rx,rd in interpolate(support,2):
            width = posterior_width(y) if posterior_width else 1.
            lower = smooth(144.,201.,y)
            row=[]
            for j in range(48):
                angle = 2*pi*j/48
                front = max(0.,sin(angle))
                rear = max(0.,-sin(angle))
                section = 1.+(width-1.)*rear
                row.append((x+rx*section*cos(angle), y-9.*lower*front,
                            d+(rd-9.*lower*front-7.*lower*rear)*sin(angle)))
            rings.append(row)
        self.rings("Hair crown backing",rings,"hair",influence,48)
        envelope = [*controls[2:6],controls[6],controls[7]]
        # Follow the multi-view posterior width without moving the front.
        envelope = [(x,y,d,rx*(posterior_width(y) if posterior_width else 1.),rd)
                    for x,y,d,rx,rd in envelope]
        for index,rows in enumerate(rear_panels(envelope,guides["rear_panels"],guides["rear_tip_offsets"])):
            self.rings(f"Panel hair {index+1}",rows,"hair",influence,8)

    def flowed_cap(self, controls, influence, posterior_width=None):
        _,steps=counts(88,11,self.budget,"body")
        # The rear has eleven grooves. Keep enough samples across each groove.
        samples=112
        profile = list(interpolate(controls, steps))
        guides = getattr(self, "hair_guides", ())
        widths = [posterior_width(row[1]) if posterior_width else 1. for row in profile]

        def cross_section(row, width, angle):
            x,y,d,rx,rd = row
            radial,hem = rear_hair_offset(y,angle)
            section = 1. + (width - 1.) * smooth(0., .80, -sin(angle))
            if self.anime_head:
                inset, edge = cap_hem(y,angle)
                radial += inset
                hem += edge
            if guides and self.hair_variant == "shell":
                hem += hem_offset(angle, (y-controls[0][1])/(controls[-1][1]-controls[0][1]), guides)
            return (x+max(.5,rx+radial)*section*cos(angle), y+hem, d+max(.5,rd+radial)*sin(angle))

        rings = [[cross_section(row,width,2*pi*col/samples) for col in range(samples)]
                 for row,width in zip(profile,widths,strict=True)]
        cap = self.rings("Flowed hair cap",rings,"hair",influence,samples)
        if guides and self.hair_variant == "ribbon":
            def surface(height, angle):
                index = max(0., min(1., height)) * (len(profile) - 1)
                low = int(index)
                high = min(low+1,len(profile)-1)
                t = index-low
                a,b = (cross_section(profile[i],widths[i],angle) for i in (low,high))
                return tuple(x+(y-x)*t for x,y in zip(a,b,strict=True))

            for index, guide in enumerate(guides):
                self.rings(f"Rear ribbon lock {index+1}",ribbon_rows(guide,surface,interpolate),"hair",influence,16)
        return cap

    def facial_disk(self, name, color, surface, expression_surfaces=None):
        count = 28
        uv = [(0.,0.)] + [(r*cos(2*pi*i/count), r*sin(2*pi*i/count))
                             for r in (.25,.55,.8,1.) for i in range(count)]
        faces = [(0,1+(i+1)%count,1+i) for i in range(count)]
        for ring in range(3):
            for i in range(count):
                a=1+ring*count+i
                b=1+ring*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
        self.mesh(name,uv,faces,color,lambda p: weights("head"),closed=False,
                  targets=expression_surfaces,surface=surface)

    def mouth(self):
        # Each layer uses the same UV disk for all expressions. Depth follows
        # the cheek curvature at each target so the outline stays on the head.
        profiles = {
            "neutral": (10.4,.7,2.9), "aa": (11.2,9.0,1.8), "ih": (13.5,3.1,2.4),
            "ou": (5.0,4.8,.5), "ee": (14.6,5.3,2.4), "oh": (7.8,7.4,.6),
        }
        for layer,color in (("Cavity","ink"),("Tongue","tongue"),("Teeth","white")):
            def surface(preset):
                rx,ry,curve = profiles[preset]
                def point(uv):
                    u,v = uv
                    shift,depth = 0.,1.25
                    if layer == "Tongue":
                        u,v,shift,depth = .67*u,.30*v,.47,2.05
                    elif layer == "Teeth":
                        u,v,shift,depth = .72*u,.20*v,-.53,2.15
                    if layer != "Cavity" and (preset == "neutral" or
                                              layer == "Teeth" and preset not in ("aa","ih","ee")):
                        depth = -3
                    x = 216+rx*u
                    y = 201+ry*(v+shift)+curve*(1-u*u)
                    return x,y,self.face_depth(x,y)+depth
                return point
            self.facial_disk("Mouth "+layer,color,surface("neutral"),
                             {preset:surface(preset) for preset in VISEMES})

    def closed_eye(self, x, y):
        points = []
        for i in range(21):
            u = (i-10)/10
            px=x+19*u
            py=y+3*(1-u*u)
            width=1.45*max(.12,1-u*u)
            for v in (py-width,py+width):
                points.append((px,v,self.face_depth(px,v)-3))
        faces = [(i,i+1,i+3,i+2) for i in range(0,len(points)-2,2)]
        self.mesh(f"Closed eye {x}",points,faces,"ink",lambda p: weights("head"),
                  targets={"blink":lambda p: (p[0],p[1],self.face_depth(*p[:2])+2.25)},closed=False)

    def facial_curve(self, name, path, color, width, offset=2):
        self.tube(name, [(x,y,self.face_depth(x,y)+offset,r*width,r*width)
                         for x,y,r in path],color,lambda p: weights("head"),samples=8)


def build_head(model, source, annotation, output, views, alignment):
    if model.detailed_flow:
        model.eyes=orbital_guides(annotation["face"]["gaze"]["apertures"])
        model.detailed_head()
    else:
        model.lathe("Head",model.head_profile,"skin",lambda p: weights("head"),80,steps=8)
    model.ball("Neck", (216,233,0),(18,27,18),"skin","neck")
    for side in (-1,1):
        ear_x = 216+side*63
        model.ball(f"Ear {side}",(ear_x,183,10),(12,15,9),"skin")
        model.ball(f"Inner ear {side}",(ear_x+side*2,184,16),(6,9,4),"ear")
        x = 216+side*30
        index = 0 if side<0 else 1
        sx,sy = source.width/433,source.height/650
        polygon = [(round(u*sx),round(v*sy)) for u,v in annotation["face"]["blink"][index]["mask"]]
        eye_surface(model,source,polygon,"right" if side<0 else "left",output)
        model.closed_eye(x,167)
        model.facial_curve(f"Brow {side}",[(x-15,140,.22),(x-7,137,.72),(x+3,136.5,.82),
                           (x+15,140,.18)],"brow",1.35)
        for i in (-1,0,1):
            u = 216+side*43+i*4
            model.facial_curve(f"Cheek {side} {i}",[(u-1.6,190,0.5),(u+1,186,1)],
                               "blush",1.1,1.2)
    if not model.anime_head:
        model.ball("Nose", (216,188,model.face_depth(216,188)-1.6),(3.05,3.7,3.4),"skin")
    model.mouth()

    head = lambda p: weights("head")
    nape = [(216,37,-15,3,7),(216,48,-16,43,43),(216,75,-22,73,56),
        (216,115,-27,89,61),(216,162,-29,91,58),(216,191,-34,84,51),
        (216,217,-30,72,43),(216,229,-25,46,29),(216,231,-22,7,12)]
    if model.anime_head:
        # A shorter open-looking hem returns inward underneath. Avoid a
        # horizontal disk at chin height spanning the entire rear shell.
        nape[-3:] = [(216,213,-31,76,46),(216,223,-27,57,35),(216,219,-24,8,14)]
    nape=fit_rear_hair(nape,views,alignment,GUIDE_HEIGHT)
    if model.detailed_flow:
        posterior_width = None
        if model.refine_hair and "rear" in views:
            front_alpha, rear_alpha = views["front"][1], views["rear"][1]
            def posterior_width(y):
                observed = fit_rear_width(rear_alpha, alignment["rear"], front_alpha,
                                          y * front_alpha.height / GUIDE_HEIGHT)
                confidence = smooth(45., 75., y) * (1. - smooth(214., 230., y))
                return 1. + confidence * (observed - 1.)
        if model.mesh_architecture == "H":
            model.paneled_hair(nape,head,posterior_width)
        else:
            model.flowed_cap(nape,head,posterior_width)
    else:
        model.lathe("Rear hair volume",nape,"hair",head,64,steps=8)
    for side in (-1,1):
        def lock(name, rows, color):
            model.tube(f"{name} {side}",[(216+side*x,y,d,w,h) for x,y,d,w,h in rows],color,head,40,steps=8)

        if not model.hair_guides:
            lining = [(66,132,-14,16,26),(73,166,-10,20,26),(69,202,-9,16,26),
                      (60,224,0,12,14),(49,233,5,1,1)]
            if model.anime_head:
                # Narrow the visible lining at the jaw and taper its end behind
                # the outer locks. Keep the warm inner color seen in front.
                lining = [(66,132,-15,15,22),(73,166,-12,18,23),(68,199,-10,14,22),
                          (59,218,-1,9,14),(48,229,4,.45,.55)]
            lock("Lower hair lining",lining,"underHair")
        lock("Side hair",[(29,62,-3,12,16),(59,80,9,19,20),(75,119,19,18,24),
                          (84,164,22,14,18),(81,199,24,12,15),(62,225,32,.30,.45)],"gold")
        lock("Side strand",[(67,108,-10,8,13),(83,140,5,11,18),(90,177,0,12,17),
                            (91,207,4,9,13),(82,225,13,.3,.4)],"hair")
        lock("Temple strand",[(28,81,25,11,12),(51,103,39,12,11),(60,133,46,12,11),
                              (62,165,37,9,14),(49,192,40,.5,.5)],"gold")
        if not model.hair_guides:
            inner_nape = [(24,159,-60,13,12),(32,189,-67,15,10),
                          (44,213,-63,12,9),(49,228,-52,.4,.5)]
            if model.anime_head:
                inner_nape = [(24,159,-53,13,11),(32,185,-55,13,9),
                              (44,206,-52,9,7),(49,221,-43,.4,.5)]
            lock("Nape inner lock",inner_nape,"underHair")
        if not model.detailed_flow:
            lock("Rear locks",[(27,76,-60,12,11),(48,110,-68,16,13),(64,154,-68,18,13),
                               (65,188,-62,15,14),(52,221,-53,5,6),(43,228,-48,.4,.6)],"hair")
            lock("Back surface lock",[(13,66,-48,6,7),(25,108,-79,13,9),(35,148,-86,16,8),
                 (43,179,-82,14,9),(38,215,-68,10,7),(31,229,-52,.5,.6)],"gold")
        lock("Rear side lock",[(74,120,-40,10,13),(85,153,-47,11,13),(83,185,-49,11,12),
                               (69,220,-45,5,7),(63,223,-43,.45,.55)],
             "hair" if model.detailed_flow else "hairShade")
        lock("Flyaway",[(79,115,14,4.2,3.5),(94,140,11,3.4,2.8),(104,158,10,2.5,2.2),
                        (106,174,9,2,1.6),(101,189,12,.25,.35)],"gold")
        lock("Outer bang",[(12,63,17,7,8),(27,80,37,13,12),(34,105,55,13,10),
                           (43,124,59,9,6),(51,146,55,.35,.45)],"hair")
    model.tube("Center bangs", [(208,60,26,11,13),(207,85,50,15,15),(207,111,61,16,10),
                               (211,136,69,13,6),(215,151,68,8,3),(217,164,65,.3,.4)],"gold",head,56,steps=9)
    model.tube("Layered bang", [(211,64,24,6,9),(193,84,52,11,13),(181,112,59,11,10),
                               (175,132,56,7,5),(163,149,49,.35,.45)],"gold",head,48,steps=8)
    for side in (-1,1):
        model.tube(f"Pointed front lock {side}",
            [(216+side*x,y,d,w,t) for x,y,d,w,t in (
                (42,73,41,7,7),(57,106,49,10,8),(65,133,48,11,7),
                (67,157,44,9,6),(64,185,39,7,5),(56,200,37,.35,.4),
            )],"gold",head,44,steps=8)
    root = model.pivots["hair_tuft"]
    def tuft_skin(point):
        p = Vector(point)
        blend_out = smooth(25,37,p.x-root.x)
        blend_mid = smooth(8,27,root.y-p.y)
        return (("hair_tuft",(1-blend_mid)*(1-blend_out)),
                ("hair_tuft_mid",blend_mid*(1-blend_out)),("hair_tuft_tip",blend_out))
    model.tube("Cowlick",[(215,48,13,7,10),(207,34,13,8,9),(204,23,12,9,8),
                          (213,15,11,7,7),(227,13,10,5.5,5),(243,16,9,3,3),(254,22,9,.3,.3)],
               "gold",tuft_skin,44,steps=8)


def build_body(model, source):
    def body_skin(point):
        y = point[1]
        lower = smooth(348,390,y)
        return (("chest",1-lower),("hips",lower))

    shirt = [(216,239,0,18,18),(216,248,-2,44,29),(216,263,-2,54,35),
        (216,297,-2,45,35),(216,329,-4,45,33),(216,361,-2,57,37),(216,382,0,64,41),
        (216,392,0,64,42),(216,395,0,61,41)]
    shirt_fit = []
    if model.reference_finish:
        shirt, shirt_fit = fit_shirt_rows(shirt,source,(model.guide_width,model.guide_height))
    model.lathe("T-shirt torso",shirt,"shirt",body_skin,80,steps=9)
    ring_samples = list(interpolate(shirt))
    for name,color,points in (
        ("Left fabric fold","crease",[(181,303,0),(181,330,4),(173,351,0)]),
        ("Centre fabric fold","creaseLight",[(232,306,0),(227,333,3),(216,354,4),(205,363,0)]),
        ("Lower fabric fold","crease",[(252,346,0),(247,356,3),(234,364,5),(219,363,0)]),
        ("Hem crease","creaseLight",[(170,380,0),(191,380,1.2),(217,384,1.6),(248,381,1),(264,378,0)]),
    ):
        vertices = []
        for x,y,width in interpolate(points):
            row = next(i for i, sample in enumerate(ring_samples) if sample[1]>=y)
            a,b = ring_samples[row-1:row+1]
            ratio = (y-a[1])/(b[1]-a[1])
            center,_,depth,rx,rd = [u+(v-u)*ratio for u,v in zip(a,b,strict=True)]
            for px in (x-max(.15,width),x+max(.15,width)):
                front = depth+rd*sqrt(max(.01,1-((px-center)/rx)**2))
                vertices.append((px,y,front+.65))
        faces = [(i,i+1,i+3,i+2) for i in range(0,len(vertices)-2,2)]
        model.mesh(name,vertices,faces,color,body_skin,closed=False)
    model.lathe("Collar band",[(216,233,0,17,17),(216,239,0,22,20),(216,245,0,26,23),
                               (216,247,0,25,22)],"rib",lambda p: weights("chest"))
    model.lathe("Waistband",[(216,385,0,49,29),(216,397,0,55,34),(216,408,1,48,30),
                            (216,412,1,32,24)],"shorts",lambda p: weights("hips"))
    for side,sign in (("left",1),("right",-1)):
        arm, elbow, wrist, hip, knee, ankle = [model.pivots[side+name] for name in
                ("UpperArm","LowerArm","Hand","UpperLeg","LowerLeg","Foot")]

        def points(points):
            return [(*p,r,s) for p,r,s in points]

        def transition(pivot, axis, extent, before, after):
            def at(point):
                ratio = smooth(-extent, extent,(Vector(point)-pivot).dot(axis))
                return ((before,1-ratio),(after,ratio))
            return at

        first = side+"UpperArm"
        sleeve_axis = (elbow-arm).normalized()
        sleeve_skin = transition(arm.lerp(elbow,.12), sleeve_axis, 17, "chest", first)
        sleeve_opening(model,side,arm,elbow,sleeve_skin)
        def with_distal(primary, pivot, axis, extent, distal):
            def skin(point):
                amount = smooth(-extent,extent,(Vector(point)-pivot).dot(axis))
                return (*((bone,weight*(1-amount)) for bone,weight in primary(point)),(distal,amount))
            return skin

        lower_skin = transition(elbow,(wrist-arm).normalized(),19,first,side+"LowerArm")
        arm_skin = with_distal(lower_skin,wrist,(wrist-elbow).normalized(),9,side+"Hand")
        model.tube("Arm "+side,points([(arm.lerp(elbow,-.12),17,18),(arm.lerp(elbow,.38),16,16),
            (elbow.lerp(arm,.25),12,12),(elbow,10.5,10.6),(elbow.lerp(wrist,.27),10.5,10),
            (elbow.lerp(wrist,.65),8.2,7.7),(wrist,6.4,6.5),(wrist+(wrist-elbow)*.14,5.7,5.8)]),
            "skin",arm_skin,24)
        build_hand(model,side,wrist,elbow)

        model.lathe("Shorts "+side,[(hip.x,389,0,25,28),(hip.x,402,0,30,33),
            (hip.x+sign*3,428,1,31,31),(hip.x+sign*3,437,2,28,26)],"shorts",
            transition(Vector((hip.x,403,0)),Vector((0,1,0)),24,"hips",side+"UpperLeg"))
        hems = [(hip.x+sign*3,433,2,30.4,30.5),
                (hip.x+sign*3,437,2,29.1,27.7),(hip.x+sign*3,439,2,28.3,26.5)]
        if model.reference_finish:
            # Keep the pale binding just outside the dark shorts and run its
            # upper edge with the same skin transition as the garment.
            hems = [(hip.x+sign*3,433,2,31.7,31.7),
                    (hip.x+sign*3,437.5,2,30.4,29.8),(hip.x+sign*3,441,2,28.7,27.1)]
        hem_skin = (transition(Vector((hip.x,403,0)),Vector((0,1,0)),24,"hips",side+"UpperLeg")
                    if model.reference_finish else lambda p: weights(side+"UpperLeg"))
        model.lathe("Shorts hem "+side,hems,"trim",hem_skin)
        leg_skin = transition(knee,(ankle-hip).normalized(),22,side+"UpperLeg",side+"LowerLeg")
        ankle_skin = with_distal(leg_skin,ankle,(ankle-knee).normalized(),10,side+"Foot")
        model.tube("Leg "+side,points([(hip.lerp(knee,-.16),25,23),(hip.lerp(knee,.24),24,22),
            (knee.lerp(hip,.30),18,19),(knee,14.8,16),(knee.lerp(ankle,.27),17,17),
            (knee.lerp(ankle,.57),15,15),(ankle,11.5,11.5),(ankle+(ankle-knee)*.23,11,11)]),
            "skin",ankle_skin,24)
        foot=side+"Foot"
        x=ankle.x
        model.ball("Shoe sole "+side,(x,633,12),(28,13,46),"sole",foot)
        model.ball("Shoe upper "+side,(x,617,15),(27,24,44),"shoe",foot)
        for u,d in ((-10,38),(0,38),(10,38),(-8,48),(4,49)):
            y=617-24*sqrt(1-(u/27)**2-((d-15)/44)**2)
            model.ball(f"Vent {side} {u} {d}",(x+u,y-.35,d),(2.25,1.25,2.9),"hole",foot)
        model.tube("Heel strap "+side,[(x-25,610,-1,3.3,2.1),(x-23,606,-16,3.7,2.4),
            (x-15,604,-24,4,2.4),(x,605,-28,4.3,2.3),(x+15,604,-24,4,2.4),
            (x+23,606,-16,3.7,2.4),(x+25,610,-1,3.3,2.1)],"shoe",lambda p: weights(foot),12)
        model.ball("Heel strap hinge "+side,(x+sign*24,610,-1),(5,6,5),"rib",foot)
    return shirt_fit


def inspect_vrm(path):
    data = path.read_bytes()
    magic, version, size, chunk, kind = struct.unpack_from("<4sIII4s", data)
    if (magic,version,size,kind) != (b"glTF",2,len(data),b"JSON"):
        raise ValueError("Invalid VRM GLB container")
    gltf = json.loads(data[20:20+chunk])
    vrm = gltf["extensions"]["VRMC_vrm"]
    bones = vrm["humanoid"]["humanBones"]
    presets = vrm["expressions"]["preset"]
    finger_bones = [side+digit+suffix for side in ("left","right")
                    for digit,(suffixes,*_) in FINGERS.items() for suffix in suffixes]
    if not set(finger_bones) <= bones.keys():
        raise ValueError("Digit humanoid mappings did not survive export")
    expressions = {name:presets[name]["morphTargetBinds"] for name in ("blink",*VISEMES)}
    binds = [bind for group in expressions.values() for bind in group]
    if vrm["specVersion"] != "1.0" or not REQUIRED <= bones.keys() or not all(expressions.values()):
        raise ValueError("Incomplete VRM 1.0 humanoid or expression export")
    for bind in binds:
        node = gltf["nodes"][bind["node"]]
        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
            if "POSITION" not in primitive["targets"][bind["index"]]:
                raise ValueError("Expression bind did not survive export")
    triangles = 0
    for mesh in gltf["meshes"]:
        for part in mesh["primitives"]:
            if not {"JOINTS_0","WEIGHTS_0"} <= part["attributes"].keys():
                raise ValueError("Unskinned volume")
            triangles += gltf["accessors"][part["indices"]]["count"]//3
    return {"vrm_version":"1.0","humanoid_bones":sorted(bones),"blink_bind_count":len(expressions["blink"]),
            "expression_bind_counts":{name:len(group) for name,group in expressions.items()},
            "finger_bones":finger_bones,"meshes":len(gltf["meshes"]),"triangles":triangles,"bytes":len(data),
            "mesh_indices":{mesh["name"]:i for i,mesh in enumerate(gltf["meshes"])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("model","addon","output"):
        parser.add_argument(field,type=Path)
    parser.add_argument("--budget",type=int,choices=DENSITIES,default=156000)
    parser.add_argument("--style",choices=("pbr","unlit","mtoon"),default="pbr")
    parser.add_argument("--lens-locks",action="store_true")
    parser.add_argument("--uv-atlas",action="store_true")
    parser.add_argument("--views",type=Path)
    parser.add_argument("--fit-front-face",action="store_true")
    parser.add_argument("--facial-flow-detail",action="store_true")
    parser.add_argument("--refine-hair",action="store_true")
    parser.add_argument("--rear-hair-pigment",action="store_true")
    parser.add_argument("--reference-finish",action="store_true")
    parser.add_argument("--anime-head",action="store_true")
    parser.add_argument("--mesh-architecture",choices=("G","H"))
    parser.add_argument("--surface-guides",type=Path)
    parser.add_argument("--hair-guides",type=Path)
    parser.add_argument("--hair-variant",choices=("shell","ribbon"),default="ribbon")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.style=="mtoon" and not args.uv_atlas:
        parser.error("MToon requires UV atlases for the illustration colors")
    if args.reference_finish and (not args.views or args.style != "mtoon"):
        parser.error("--reference-finish requires --views and --style mtoon")
    if args.anime_head and not (args.facial_flow_detail and args.lens_locks):
        parser.error("--anime-head requires --facial-flow-detail and --lens-locks")
    if args.mesh_architecture and (not args.anime_head or not args.uv_atlas):
        parser.error("--mesh-architecture requires --anime-head and --uv-atlas")
    if args.mesh_architecture=="H" and not args.surface_guides:
        parser.error("Architecture H requires --surface-guides")
    renderer = Renderer(args.model.resolve())
    if renderer.rig["id"] != "blonde-red-eyes-4heads":
        raise ValueError("This design preset is indexed to the four-head fixture")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0,str(args.addon.resolve()))
    addon = addon_utils.enable(ADDON,default_set=True)
    if bpy.app.version != (4,3,2) or not addon or tuple(addon.bl_info["version"]) != (4,10,5):
        raise RuntimeError("Expected Blender 4.3.2 and VRM Add-on 4.10.5")
    rig, _, world, _, _, _ = skeleton(renderer,False)
    rig.name = "Four-head humanoid"
    vrm = rig.data.vrm_addon_extension.vrm1
    vrm.meta.vrm_name = "Blonde red eyes — Stylized 3D"
    model = Model(renderer,rig,world,args.budget,args.lens_locks)
    model.detailed_flow=args.facial_flow_detail
    model.refine_hair=args.refine_hair
    model.reference_finish=args.reference_finish
    model.anime_head=args.anime_head
    model.mesh_architecture=args.mesh_architecture
    model.surface_guides=json.loads(args.surface_guides.read_text()) if args.surface_guides else {}
    model.hair_guides=json.loads(args.hair_guides.read_text())["guides"] if args.hair_guides else ()
    model.hair_variant=args.hair_variant
    if model.hair_guides and not (args.facial_flow_detail and args.refine_hair and args.uv_atlas):
        parser.error("--hair-guides requires --facial-flow-detail, --refine-hair and --uv-atlas")
    detail = json.loads((Path(__file__).resolve().parents[1]/"examples/fixtures/blonde-red-eyes/rig-4heads-detail.json").read_text())
    transcription(model,detail)
    path = args.output.resolve()
    reference_dir = Path(__file__).resolve().parents[1]/"examples/fixtures/blonde-red-eyes"
    annotation = json.loads((reference_dir/"rig-4heads.json").read_text())
    with Image.open(reference_dir/annotation["source"]) as original:
        source=original.convert("RGBA")
    face_fit=[]
    if args.fit_front_face:
        mouth=annotation["face"]["mouth"]
        model.head_profile,face_fit=fit_visible_cheeks(HEAD_PROFILE,source,(GUIDE_WIDTH,GUIDE_HEIGHT),
                                                       mouth["sample"],mouth["mask"])
        model.face_rings=list(interpolate(model.head_profile,steps=8))
    views,alignment=load_views(args.views) if args.views else ({},{})
    build_head(model,source,annotation,path,views,alignment)
    shirt_fit = build_body(model,source)
    if args.uv_atlas:
        from stylized_atlas import paint_atlases
        rear_reference = None
        if args.rear_hair_pigment:
            if not model.refine_hair or "rear" not in views:
                parser.error("--rear-hair-pigment requires --refine-hair and a rear view")
            rear_reference = (args.views.parent / views["rear"][0]["image"], alignment["rear"])
        paint_views = []
        if model.reference_finish:
            for name in ("side","rear"):
                if name in views:
                    entry = views[name][0]
                    paint_views.append((name,args.views.parent/entry["image"],entry,alignment[name]))
        painted=paint_atlases(model,source,PALETTE,path,rear_reference,paint_views)
    else:
        painted=paint_volumes(model,source,linear)
    joints = {bone.name: [bone.head_local.x,bone.head_local.z,-bone.head_local.y]
              for bone in rig.data.bones}
    bpy.ops.wm.save_as_mainfile(filepath=str(path/"stylized-avatar.blend"))
    for obj in bpy.context.scene.objects:
        obj.select_set(obj == rig or obj.parent == rig)
    vrm_file = path/"stylized-avatar.vrm"
    raw=path/"stylized-avatar-raw.vrm"
    result = bpy.ops.export_scene.vrm("EXEC_DEFAULT",filepath=str(raw),
                                      armature_object_name=rig.name,export_only_selections=True)
    if result != {"FINISHED"} or not raw.is_file():
        raise RuntimeError(f"VRM export failed: {result}")
    material_style(raw,vrm_file,args.style,reference_finish=args.reference_finish)
    raw.unlink(missing_ok=True)
    write_json(path/"stylized-export.json",inspect_vrm(vrm_file) | {
        "reference_joints":joints,"source":renderer.rig["source"],"detail_reference":detail["provenance"],
        "blender":bpy.app.version_string,"vrm_addon":"4.10.5",
        "source_painted_volumes":painted,"illustrated_eyes":True,
        "mesh_architecture":args.mesh_architecture,"reference_finish":args.reference_finish,"anime_head":args.anime_head,"shirt_fit":shirt_fit,
        "reference_alignment":alignment,"visible_face_fit":face_fit,"budget_target":args.budget,"material_style":args.style,"lens_locks":args.lens_locks,"uv_atlas":args.uv_atlas,"facial_flow_detail":args.facial_flow_detail,
    })


if __name__ == "__main__":
    main()

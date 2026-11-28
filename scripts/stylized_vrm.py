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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paper_vrm import ADDON, REQUIRED, skeleton
from rig import Renderer, write_json

# Design points use the fixture's 433 × 650 guide and depth in the same units.
GUIDE_HEIGHT = 650
GUIDE_WIDTH = 433
PALETTE = {
    "skin": "FFD4BB", "ear": "F2AC94", "blush": "EE9A92",
    "hair": "F6CA8F", "gold": "FFDA9F", "hairShade": "D6986D", "underHair": "C77F83",
    "ink": "49232A", "brow": "936044", "white": "FFF7F0", "iris": "B62F47",
    "irisLight": "F1636C", "pupil": "64263A", "shirt": "EDE7EF", "rib": "D3C9DB",
    "shorts": "4C4658", "trim": "E1D8E2", "shoe": "655D70", "sole": "3A3440",
    "hole": "322F39", "hairLight": "FFE2B6", "crease": "DDD4E6",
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


def interpolate(rows):
    for i in range(len(rows)-1):
        previous = rows[max(0, i-1)]
        following = rows[min(len(rows)-1, i+2)]
        for step in range(4):
            yield tuple(catmull(a,b,c,d,step/4) for a,b,c,d in
                        zip(previous,rows[i],rows[i+1],following,strict=True))
    yield rows[-1]


class Model:
    def __init__(self, renderer, rig, world):
        self.renderer = renderer
        self.rig = rig
        self.world = world
        self.sx = renderer.rig["canvas"][0] / GUIDE_WIDTH
        self.sy = renderer.rig["canvas"][1] / GUIDE_HEIGHT
        self.pivots = {bone.name: self.guide(bone.head_local) for bone in rig.data.bones}

    def point(self, point):
        x, y, depth = point
        return self.world((x*self.sx, y*self.sy), depth*self.sy*1.6/self.renderer.rig["canvas"][1])

    def guide(self, point):
        x, y, z = point
        return Vector((GUIDE_WIDTH/2 + x/(1.6/GUIDE_HEIGHT)/self.sx*self.sy,
                       GUIDE_HEIGHT-z/(1.6/GUIDE_HEIGHT), -y/(1.6/GUIDE_HEIGHT)))

    def mesh(self, name, points, faces, color, influence, blink_target=None, closed=True):
        data = bpy.data.meshes.new(name)
        data.from_pydata([self.point(p) for p in points], [], faces)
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
        if blink_target:
            obj.shape_key_add(name="Basis")
            shape = obj.shape_key_add(name="blink")
            for vert, point in zip(shape.data, points, strict=True):
                vert.co = self.point(blink_target(point))
            binding = self.rig.data.vrm_addon_extension.vrm1.expressions.preset.blink.morph_target_binds.add()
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
        return self.mesh(name, points, faces, color, influence)

    def lathe(self, name, controls, color, influence, samples=32):
        rows = [[(x+max(.25,rx)*cos(t), y, d+max(.25,rd)*sin(t))
                 for t in (2*pi*n/samples for n in range(samples))]
                for x,y,d,rx,rd in interpolate(controls)]
        return self.rings(name, rows, color, influence, samples)

    def ball(self, name, center, scale, color, joint="head"):
        x, y, d = center
        rx, ry, rd = scale
        # Narrow poles are capped by the surface builder.
        controls = [(x,y+ry*cos(pi*j/16),d,max(.15,rx*sin(pi*j/16)),max(.15,rd*sin(pi*j/16)))
                    for j in range(16,-1,-1)]
        rows = [[(cx+a*cos(t), cy, depth+b*sin(t)) for t in (2*pi*n/32 for n in range(32))]
                for cx,cy,depth,a,b in controls]
        return self.rings(name, rows, color, lambda p: weights(joint), samples=32)

    def tube(self, name, controls, color, influence, samples=16):
        locations = list(interpolate(controls))
        rows = []
        for i,(x,y,d,rx,rd) in enumerate(locations):
            point = Vector((x,y,d))
            axis = (Vector(locations[min(i+1,len(locations)-1)][:3]) -
                    Vector(locations[max(i-1,0)][:3])).normalized()
            side = Vector((axis.y,-axis.x,0)).normalized()
            if not side.length:
                side = Vector((1,0,0))
            forward = side.cross(axis)
            rows.append([point+side*max(.1,rx)*cos(t)+forward*max(.1,rd)*sin(t)
                         for t in (2*pi*j/samples for j in range(samples))])
        return self.rings(name, rows, color, influence, samples)

    def face_depth(self, x, y):
        return 9 + 59*sqrt(max(.018, 1-((x-216)/65)**2-((y-150)/76)**2))

    def patch(self, name, center, radius, color, offset, blink_center=None):
        x, y = center
        rx, ry = radius
        points = [(x,y,self.face_depth(x,y)+offset)]
        count = 28
        for r in (.25,.55,.8,1.):
            for step in range(count):
                angle = 2*pi*step/count
                u,v = x+r*rx*cos(angle),y+r*ry*sin(angle)
                points.append((u,v,self.face_depth(u,v)+offset))
        faces = [(0,1+(i+1)%count,1+i) for i in range(count)]
        for ring in range(3):
            for i in range(count):
                a=1+ring*count+i
                b=1+ring*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
        def close(point):
            px,py,_ = point
            py = blink_center + .06*(py-blink_center)
            return px,py,self.face_depth(px,py)-3
        self.mesh(name, points, faces, color, lambda p: weights("head"),
                  blink_target=close if blink_center is not None else None, closed=False)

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
                  blink_target=lambda p: (p[0],p[1],self.face_depth(*p[:2])+2.25),closed=False)

    def facial_curve(self, name, path, color, width, offset=2):
        self.tube(name, [(x,y,self.face_depth(x,y)+offset,r*width,r*width)
                         for x,y,r in path],color,lambda p: weights("head"),samples=8)


def build_head(model):
    model.ball("Head", (216,150,9),(65,76,59),"skin")
    model.ball("Neck", (216,233,0),(18,27,18),"skin","neck")
    for side in (-1,1):
        ear_x = 216+side*63
        model.ball(f"Ear {side}",(ear_x,183,10),(12,15,9),"skin")
        model.ball(f"Inner ear {side}",(ear_x+side*2,184,16),(6,9,4),"ear")
        x = 216+side*30
        eye_y = 166
        model.patch(f"Eye liner {side}",(x,eye_y),(19,18.5),"ink",1.6,eye_y)
        model.patch(f"Sclera {side}",(x,eye_y+2),(16.8,15.3),"white",2.3,eye_y)
        model.patch(f"Iris {side}",(x,eye_y+2),(11.3,15.1),"iris",3,eye_y)
        model.patch(f"Iris glow {side}",(x,eye_y+8),(9.6,7.8),"irisLight",3.4,eye_y)
        model.patch(f"Pupil {side}",(x,eye_y+.5),(5.2,10.4),"pupil",4,eye_y)
        model.patch(f"Catchlight {side}",(x-4.1,eye_y-3.4),(4.1,5.2),"white",4.6,eye_y)
        model.patch(f"Glint {side}",(x+5.8,eye_y+8),(1.6,2),"white",4.6,eye_y)
        model.closed_eye(x,eye_y+2)
        model.facial_curve(f"Brow {side}",[(x-14,140,.30),(x-7,135,.88),(x+3,134,1),
                           (x+13,139,.25)],"brow",1.4)
        for i in (-1,0,1):
            u = 216+side*43+i*4
            model.facial_curve(f"Cheek {side} {i}",[(u-1.6,190,0.5),(u+1,186,1)],
                               "blush",1.1,1.2)
    model.ball("Nose", (216,186,model.face_depth(216,186)-1),(4.4,5.5,5),"skin")
    model.facial_curve("Smile",[(206,199,.38),(211,203,.82),(216,204,1),(221,203,.88),(226,199,.32)],"ink",1.25,1.4)

    head = lambda p: weights("head")
    model.lathe("Rear hair volume",[(216,37,-15,3,7),(216,48,-16,43,43),(216,75,-22,73,56),
        (216,115,-27,89,61),(216,162,-29,91,58),(216,191,-34,84,51),
        (216,217,-30,72,43),(216,229,-25,46,29),(216,231,-22,7,12)],"hair",head)
    for side in (-1,1):
        def lock(name, rows, color):
            model.tube(f"{name} {side}",[(216+side*x,y,d,w,h) for x,y,d,w,h in rows],color,head)

        lock("Lower hair lining",[(66,132,-14,16,26),(73,166,-10,20,26),(69,202,-9,16,26),
                                  (60,224,0,12,14),(49,233,5,1,1)],"underHair")
        lock("Side hair",[(29,62,-3,12,16),(59,80,9,19,20),(75,119,19,18,24),
                          (84,164,22,15,22),(79,202,23,14,18),(63,229,24,1,1)],"gold")
        lock("Side strand",[(67,108,-10,8,13),(83,140,5,11,18),(90,177,0,12,17),
                            (91,207,4,9,13),(82,225,13,.3,.4)],"hair")
        lock("Temple strand",[(28,81,25,11,12),(51,103,39,12,11),(60,133,46,12,11),
                              (62,165,37,9,14),(49,192,40,.5,.5)],"gold")
        lock("Rear locks",[(27,76,-60,12,11),(48,110,-68,16,13),(64,154,-68,18,13),
                           (65,188,-62,15,14),(52,221,-53,5,6),(43,228,-48,.4,.6)],"hair")
        lock("Rear side lock",[(74,120,-40,10,13),(85,153,-47,11,13),(83,185,-49,11,12),
                               (69,220,-45,5,7),(63,223,-43,.45,.55)],"hairShade")
        lock("Outer bang",[(12,63,17,7,8),(27,80,37,13,12),(34,105,55,13,10),
                           (41,133,59,9,7),(48,149,55,.4,.6)],"hair")
    model.tube("Center bangs", [(208,60,26,11,13),(207,85,50,15,15),(209,113,61,17,13),
                               (214,140,69,13,9),(220,160,67,6,3),(223,173,65,.4,.4)],"gold",head,24)
    model.tube("Layered bang", [(211,64,24,6,9),(193,84,52,11,13),(181,112,59,11,10),
                               (177,137,57,7,7),(169,150,52,.4,.4)],"gold",head)
    model.tube("Bang highlight",[(199,79,61,.3,.35),(196,87,65,2,1.3),(194,96,70,2.3,1.25),
                                 (193,103,71,.4,.55)],"hairLight",head,12)
    model.tube("Cowlick",[(211,51,9,7,10),(207,34,11,8,9),(203,19,11,9,9),
                          (211,10,10,8,8),(229,7,8,6,6),(245,15,7,3,3),(251,24,6,.3,.3)],
               "gold",lambda p: weights("hair_tuft"),24)


def build_body(model):
    def body_skin(point):
        y = point[1]
        lower = smooth(348,390,y)
        return (("chest",1-lower),("hips",lower))

    model.lathe("T-shirt torso",[(216,239,0,18,18),(216,248,-2,44,29),(216,263,-2,53,35),
        (216,297,-2,47,35),(216,329,-5,46,31),(216,361,-2,58,37),(216,382,0,64,41),
        (216,393,0,63,42),(216,395,0,61,41)],"shirt",body_skin,40)
    for label,path in (
        ("Left fabric fold", [(247,308,25,.7,.45),(241,322,29,1.5,.55),(235,339,33,1,.50)]),
        ("Right fabric fold", [(184,329,19,.45,.35),(191,342,25,1.6,.6),(199,355,32,1.1,.6)]),
    ):
        model.tube(label,path,"crease",body_skin,8)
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
        sleeve_end = arm.lerp(elbow,.52)
        sleeve_axis = (elbow-arm).normalized()
        sleeve_skin = transition(arm.lerp(elbow,.12), sleeve_axis, 17, "chest", first)
        model.tube("Sleeve "+side,points([(arm.lerp(elbow,-.42),14,17),(arm,24,27),
            (arm.lerp(elbow,.29),23,25),(sleeve_end,21,23),(arm.lerp(elbow,.55),19,21)]),
            "shirt",sleeve_skin,24)
        model.tube("Sleeve hem "+side,points([(arm.lerp(elbow,.48),21.3,23.3),
            (sleeve_end,21.5,23.5),(arm.lerp(elbow,.55),19.2,21.2)]),"rib",sleeve_skin,24)
        lower_skin = transition(elbow,(wrist-arm).normalized(),19,first,side+"LowerArm")
        model.tube("Arm "+side,points([(arm.lerp(elbow,-.12),17,18),(arm.lerp(elbow,.38),16,16),
            (elbow.lerp(arm,.25),12,12),(elbow,10.5,10.6),(elbow.lerp(wrist,.27),10.5,10),
            (elbow.lerp(wrist,.65),8.2,7.7),(wrist,6.4,6.5),(wrist+(wrist-elbow)*.14,5.7,5.8)]),
            "skin",lower_skin,24)
        hand_center=wrist+(wrist-elbow)*.26
        model.tube("Palm "+side,points([(wrist,5.8,5.6),(hand_center,10,6.8),
            (wrist+(wrist-elbow)*.47,7.4,4.7),(wrist+(wrist-elbow)*.62,2,2.8)]),
            "skin",lambda p: weights(side+"Hand"))
        thumb=hand_center+Vector((-sign*7,3,1))
        model.tube("Thumb "+side,points([(hand_center,5,4.4),(thumb,4.4,3.8),
            (thumb+Vector((-sign*3,9,1)),2.3,2.5)]),"skin",lambda p: weights(side+"Hand"))

        model.lathe("Shorts "+side,[(hip.x,389,0,25,28),(hip.x,402,0,30,33),
            (hip.x+sign*3,428,1,31,31),(hip.x+sign*3,437,2,28,26)],"shorts",
            transition(Vector((hip.x,403,0)),Vector((0,1,0)),24,"hips",side+"UpperLeg"))
        model.lathe("Shorts hem "+side,[(hip.x+sign*3,433,2,30.4,30.5),
            (hip.x+sign*3,437,2,29.1,27.7),(hip.x+sign*3,439,2,28.3,26.5)],
            "trim",lambda p: weights(side+"UpperLeg"))
        leg_skin = transition(knee,(ankle-hip).normalized(),22,side+"UpperLeg",side+"LowerLeg")
        model.tube("Leg "+side,points([(hip.lerp(knee,-.16),25,23),(hip.lerp(knee,.24),24,22),
            (knee.lerp(hip,.30),18,19),(knee,14.8,16),(knee.lerp(ankle,.27),17,17),
            (knee.lerp(ankle,.57),15,15),(ankle,11.5,11.5),(ankle+(ankle-knee)*.23,11,11)]),
            "skin",leg_skin,24)
        foot=side+"Foot"
        x=ankle.x
        model.ball("Shoe sole "+side,(x,633,12),(28,13,46),"sole",foot)
        model.ball("Shoe upper "+side,(x,617,15),(27,24,44),"shoe",foot)
        for u,d in ((-10,38),(0,38),(10,38),(-8,48),(4,49)):
            y=617-24*sqrt(1-(u/27)**2-((d-15)/44)**2)
            model.ball(f"Vent {side} {u} {d}",(x+u,y-.35,d),(2.25,1.25,2.9),"hole",foot)
        model.ball("Heel strap hinge "+side,(x+sign*24,610,-1),(5,6,5),"rib",foot)


def inspect_vrm(path):
    data = path.read_bytes()
    magic, version, size, chunk, kind = struct.unpack_from("<4sIII4s", data)
    if (magic,version,size,kind) != (b"glTF",2,len(data),b"JSON"):
        raise ValueError("Invalid VRM GLB container")
    gltf = json.loads(data[20:20+chunk])
    vrm = gltf["extensions"]["VRMC_vrm"]
    bones = vrm["humanoid"]["humanBones"]
    binds = vrm["expressions"]["preset"]["blink"]["morphTargetBinds"]
    if vrm["specVersion"] != "1.0" or not REQUIRED <= bones.keys() or not binds:
        raise ValueError("Incomplete VRM 1.0 humanoid or blink export")
    for bind in binds:
        node = gltf["nodes"][bind["node"]]
        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
            if "POSITION" not in primitive["targets"][bind["index"]]:
                raise ValueError("Blink bind did not survive export")
    triangles = 0
    for mesh in gltf["meshes"]:
        for part in mesh["primitives"]:
            if not {"JOINTS_0","WEIGHTS_0"} <= part["attributes"].keys():
                raise ValueError("Unskinned volume")
            triangles += gltf["accessors"][part["indices"]]["count"]//3
    return {"vrm_version":"1.0","humanoid_bones":sorted(bones),"blink_bind_count":len(binds),
            "meshes":len(gltf["meshes"]),"triangles":triangles,"bytes":len(data),
            "mesh_indices":{mesh["name"]:i for i,mesh in enumerate(gltf["meshes"])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("model","addon","output"):
        parser.add_argument(field,type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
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
    model = Model(renderer,rig,world)
    build_head(model)
    build_body(model)
    path = args.output.resolve()
    joints = {bone.name: [bone.head_local.x,bone.head_local.z,-bone.head_local.y]
              for bone in rig.data.bones}
    bpy.ops.wm.save_as_mainfile(filepath=str(path/"stylized-avatar.blend"))
    for obj in bpy.context.scene.objects:
        obj.select_set(obj == rig or obj.parent == rig)
    vrm_file = path/"stylized-avatar.vrm"
    result = bpy.ops.export_scene.vrm("EXEC_DEFAULT",filepath=str(vrm_file),
                                      armature_object_name=rig.name,export_only_selections=True)
    if result != {"FINISHED"} or not vrm_file.is_file():
        raise RuntimeError(f"VRM export failed: {result}")
    write_json(path/"stylized-export.json",inspect_vrm(vrm_file) | {
        "reference_joints":joints,"source":renderer.rig["source"],
        "blender":bpy.app.version_string,"vrm_addon":"4.10.5",
    })


if __name__ == "__main__":
    main()

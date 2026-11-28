"""Front-diagram rig and detailed volumes for the four-head stylized design."""
from math import cos, pi, sin

import bpy
from mathutils import Vector


FINGERS = {
    "Thumb": (("Metacarpal","Proximal","Distal"), -7, 18, -8, 2.95),
    "Index": (("Proximal","Intermediate","Distal"), -5.7, 18, -2.1, 2.45),
    "Middle": (("Proximal","Intermediate","Distal"), -1.7, 20, -.45, 2.55),
    "Ring": (("Proximal","Intermediate","Distal"), 2.2, 17, 1.4, 2.35),
    "Little": (("Proximal","Intermediate","Distal"), 5.5, 13, 3.2, 2.15),
}


def digit_paths(wrist, elbow, side):
    axis = (wrist-elbow).normalized()
    across = Vector((axis.y,-axis.x,0)) * (1 if side == "left" else -1)
    for digit,(suffixes,offset,length,spread,radius) in FINGERS.items():
        start = wrist+axis*(7 if digit=="Thumb" else 15)+across*offset
        end = start+axis*length+across*spread+Vector((0,0,2.3))
        path = [start.lerp(end,t) for t in (0,.43,.75,1)]
        yield digit,[side+digit+suffix for suffix in suffixes],path,radius


def transcription(model, data):
    w,h = data["canvas"]

    def guide(xy, depth=0):
        return Vector((xy[0]*model.guide_width/w,xy[1]*model.guide_height/h,depth))

    def coordinates(key, depths):
        return [guide(point,depth) for point,depth in zip(data[key],depths,strict=True)]

    bpy.context.view_layer.objects.active = model.rig
    bpy.ops.object.mode_set(mode="EDIT")
    bones = model.rig.data.edit_bones

    def place(name,start,stop,parent=None):
        bone = bones.get(name)
        if bone is None:
            bone = bones.new(name)
        bone.head,bone.tail = model.point(start),model.point(stop)
        if parent:
            bone.parent = bones[parent]

    spine = coordinates("spine",(0,0,0,0,0,0))
    for name,a,b in zip(("hips","spine","chest","neck","head"),spine[:-1],spine[1:],strict=True):
        place(name,a,b)
    hair = coordinates("tuft",(14,13,11,9))
    for name,a,b in zip(("hair_tuft","hair_tuft_mid","hair_tuft_tip"),hair[:-1],hair[1:],strict=True):
        place(name,a,b)
    for side in ("left","right"):
        arm = coordinates(side+"_arm",(0,0,0,0,1))
        leg = coordinates(side+"_leg",(0,4,0,26))
        for suffix,a,b,parent in zip(("Shoulder","UpperArm","LowerArm","Hand"),arm[:-1],arm[1:],
            ("chest",side+"Shoulder",side+"UpperArm",side+"LowerArm"),strict=True):
            place(side+suffix,a,b,parent)
        for suffix,a,b in zip(("UpperLeg","LowerLeg","Foot"),leg[:-1],leg[1:],strict=True):
            place(side+suffix,a,b)
        for _,names,path,_ in digit_paths(arm[3],arm[2],side):
            for name,a,b,parent in zip(names,path[:-1],path[1:],[side+"Hand",*names[:-1]],strict=True):
                place(name,a,b,parent)
    bpy.ops.object.mode_set(mode="OBJECT")
    humanoid = model.rig.data.vrm_addon_extension.vrm1.humanoid
    for name,slot in humanoid.human_bones.human_bone_name_to_human_bone().items():
        if name.value in model.rig.data.bones:
            slot.node.bone_name = name.value
    model.refresh_pivots()


def build_hand(model, side, wrist, elbow):
    hand = side+"Hand"
    axis = (wrist-elbow).normalized()
    model.tube("Palm "+side,[(*p,r,d) for p,r,d in (
        (wrist,6.5,5.9),(wrist+axis*7,9.3,6.1),
        (wrist+axis*13,8.9,5.5),(wrist+axis*17,7.5,4.4),
    )],"skin",lambda p: ((hand,1.),),20)
    for digit,names,path,radius in digit_paths(wrist,elbow,side):
        root,_,_,tip = path
        direction = (tip-root).normalized()
        length = (tip-root).length
        controls = [
            (root-direction*2.2,radius*1.18),(root,radius),
            (path[1],radius*.91),(path[2],radius*.75),(tip-direction*.9,radius*.56),(tip,.25),
        ]
        def skin(point):
            along = (Vector(point)-root).dot(direction)/length
            knots = (-.13,.17,.56,.89)
            for i,(lower,upper) in enumerate(zip(knots,knots[1:])):
                if along < upper:
                    t = min(1.,max(0.,(along-lower)/(upper-lower)))
                    t = t*t*(3-2*t)
                    return (([hand,*names][i],1-t),(names[i],t))
            return ((names[-1],1.),)
        model.tube("Finger "+side+digit,[(*p,r,r*.9) for p,r in controls],
                   "skin",skin,12)


def sleeve_opening(model, side, arm, elbow, skin):
    axis = (elbow-arm).normalized()
    across = Vector((axis.y,-axis.x,0)).normalized()
    front = across.cross(axis)
    # Profiles travel down the outside and back up the inside, closing the rim.
    sections = ((-.14,15,18),(.05,23,25),(.15,25,26),(.34,25,25),(.48,24,24),
                (.59,23,23),(.65,22,22),(.65,19.4,19.4),(.57,20,19.8),(.38,21.2,22.1),
                (.12,21.4,23.5),(-.14,12,15))
    n = 40
    points = []
    for t,rx,rd in sections:
        center = arm.lerp(elbow,t)
        points.extend(center+across*(rx*cos(2*pi*j/n))+front*(rd*sin(2*pi*j/n)) for j in range(n))
    faces = []
    for row in range(len(sections)):
        first,next_row = row*n,((row+1)%len(sections))*n
        for j in range(n):
            k = (j+1)%n
            faces.append((first+j,first+k,next_row+k,next_row+j))
    sleeve = model.mesh("Sleeve "+side,points,faces,"shirt",skin)
    sleeve.data.materials.append(model.material("rib"))
    for polygon in sleeve.data.polygons:
        if 6*n <= polygon.index < 9*n:
            polygon.material_index = 1

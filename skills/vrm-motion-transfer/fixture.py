#!/usr/bin/env python3
"""Write two synthetic skeleton-only VRM 1.0 fixtures."""
import json
import struct
import sys
from pathlib import Path

def write(path, hip_width, thigh, shin, trunk, shoulder, arm, forearm):
    nodes, bones = [], {}
    def joint(n, p, x, y, z=0):
        i=len(nodes)
        nodes.append({"name":n,"translation":[x,y,z]})
        bones[n]={"node":i}
        if p: nodes[bones[p]["node"]].setdefault("children",[]).append(i)
    joint("hips",None,0,thigh+shin+.06)
    joint("spine","hips",0,trunk*.33)
    joint("chest","spine",0,trunk*.67)
    joint("neck","chest",0,.065)
    joint("head","neck",0,.08)
    for k,s in (("left",1),("right",-1)):
        joint(k+"Shoulder","chest",s*shoulder*.45,.025)
        joint(k+"UpperArm",k+"Shoulder",s*shoulder*.55,0)
        joint(k+"LowerArm",k+"UpperArm",s*arm,0)
        joint(k+"Hand",k+"LowerArm",s*forearm,0)
        joint(k+"UpperLeg","hips",s*hip_width,0)
        joint(k+"LowerLeg",k+"UpperLeg",0,-thigh)
        joint(k+"Foot",k+"LowerLeg",0,-shin)
        joint(k+"Toes",k+"Foot",0,-.06,.115)
    doc={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":nodes,
         "extensionsUsed":["VRMC_vrm"],"extensions":{"VRMC_vrm":{
             "specVersion":"1.0","meta":{"name":path.stem,"authors":["VRM Motion QA fixture contributors"],
             "licenseUrl":"https://vrm.dev/licenses/1.0/","avatarPermission":"onlyAuthor","allowRedistribution":False},
             "humanoid":{"humanBones":bones}}}}
    p=json.dumps(doc,separators=(",",":"),allow_nan=False).encode()
    p+=b" "*(-len(p)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(p),len(p),b"JSON")+p)

if __name__=="__main__":
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    write(dest/"neutral-long-leg.vrm",.09,.44,.42,.44,.205,.30,.26)
    write(dest/"neutral-short-leg.vrm",.13,.29,.255,.56,.255,.28,.245)

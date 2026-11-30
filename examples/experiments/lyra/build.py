"""Build the Lyra art-directed variant from the licensed four-head Vivi checkpoint."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from art_first_review import accessor_values
from hybrid_review import read_glb
from neural_hair_fit import write_glb

BASE = "1fd96b2683993ca7beca4a1285ab448aa78257dfce1cd7d63cafe7d617826434"
VIVI = "eaf902e041a7a810f1423599ae75682f61184ab6ef0206da9a8ed9caa8ec3a9d"
MTOON = "VRMC_materials_mtoon"


def ramp(light, stops, colors):
    rgb = np.array([list(bytes.fromhex(c)) for c in colors])
    return np.stack([np.interp(light, stops, channel) for channel in rgb.T], axis=-1)


def diamond(draw, x, y, w, h, color):
    draw.polygon([(x, y-h), (x+w*.28, y-h*.21), (x+w, y), (x+w*.28, y+h*.21),
                  (x, y+h), (x-w*.28, y+h*.21), (x-w, y), (x-w*.28, y-h*.21)], fill=color)


def textile(image):
    """Retain the artist's seam, embroidery, lace, shadows and fold placement."""
    rgba = np.asarray(image.convert("RGBA")).copy()
    hsv = np.asarray(image.convert("HSV"))
    hue, sat = hsv[:, :, 0], hsv[:, :, 1]
    light = np.asarray(image.convert("L"))
    green = (hue >= 36) & (hue <= 98) & (sat > 36)
    rgba[green, :3] = ramp(light[green], [0, 68, 130, 175, 230, 255],
                           ["15142a","22243c","303653","424a70","677197","858bae"])
    warm = (hue < 34) & (sat > 82) & ~green
    rgba[warm, :3] = ramp(light[warm], [0, 65, 140, 192, 255],
                          ["33233a","622f48","a45560","d9a67f","ffe4a7"])
    dress = Image.fromarray(rgba)
    # A sky chart printed above the pre-existing woven hem. Respect the UV islands.
    w, h = dress.size
    overlay = Image.new("RGBA",dress.size)
    pen = ImageDraw.Draw(overlay)
    for j in range(8):
        x = (j+.48)/8*w
        y = h*(.814 if j%2 else .835)
        points = [(x-w*.038,y+h*.014),(x-w*.015,y-h*.008),(x,y),(x+w*.027,y-h*.020)]
        pen.line(points, fill=(220,181,131,160), width=max(1,w//1100))
        for a,b in points[::3]:
            r=w*.0017
            pen.ellipse((a-r,b-r,a+r,b+r),fill=(251,224,176,255))
        diamond(pen,x,y,w*.007,h*.011,(255,224,166,255))
    overlay.putalpha(Image.fromarray(np.where(green, np.asarray(overlay.getchannel("A")), 0).astype("uint8")))
    return Image.alpha_composite(dress, overlay)


def recolor(image, role):
    if role == "cloth":
        return textile(image)
    alpha = image.convert("RGBA").getchannel("A")
    light = np.asarray(image.convert("L"))
    if role == "iris":
        rgb = ramp(light,[0,8,18,32,53,79,145,255],
                   ["210e23","310f2a","551330","85182c","bc2338","e34a4c","ff9380","ffe0ad"])
    elif role in ("shoes", "boot shafts"):
        rgb = ramp(light,[0,56,105,165,225,255],
                   ["171527","38283a","544359","ac796f","e7bc91","fff0c7"])
    else:
        rgb = ramp(light,[0,42,93,144,194,229,255],
                   ["754758","a56564","ce9479","e9b98b","f6d49f","ffeabe","fff4d4"])
    if role == "boot shafts":
        # The boot uppers share the body texture. Select the dark leather islands
        # and their enclosed lacing, preserving nearby skin texels.
        h,w = light.shape
        y,x = np.ogrid[:h,:w]
        island = ((x < .239*w) | (x > .761*w)) & (y > .785*h)
        leather = island & (light < 157)
        leather[-1,:] |= island[-1,:]
        mask = binary_fill_holes(np.pad(leather, 1))[1:-1,1:-1]
        rgb = np.where(mask[:,:,None],rgb,np.asarray(image.convert("RGB")))
    out = Image.fromarray(rgb.astype("uint8"))
    out.putalpha(alpha)
    return out


def add_physics(asset, donor):
    nodes = asset["nodes"]
    names = {n["name"]: i for i,n in enumerate(nodes)}
    vrm = asset["extensions"]["VRMC_vrm"]
    springs = []
    for group in donor["extensions"]["VRM"]["secondaryAnimation"]["boneGroups"]:
        if group["comment"]:
            continue
        for root in group["bones"]:
            i = names[donor["nodes"][root]["name"]]
            joints = []
            while True:
                joints.append(dict(node=i, hitRadius=.0035, stiffness=1.35+group["stiffiness"],
                                   gravityPower=.03, gravityDir=[0,-1,0], dragForce=.62))
                children = nodes[i].get("children",[])
                if not children:
                    break
                if len(children) != 1:
                    raise ValueError("Expected a single authored strand chain")
                i = children[0]
            if len(joints) > 1:
                springs.append(dict(name=f"Bob lock {len(springs)+1}", joints=joints, colliderGroups=[0]))
    head = vrm["humanoid"]["humanBones"]["head"]["node"]
    key = "VRMC_springBone"
    if key not in asset["extensionsUsed"]:
        asset["extensionsUsed"].append(key)
    asset["extensions"][key] = dict(specVersion="1.0", springs=springs,
        colliders=[dict(node=head,shape=dict(sphere=dict(offset=[0,.168,-.027], radius=.093)))],
        colliderGroups=[dict(name="Head",colliders=[0])])


def world_matrix(nodes, i):
    n = nodes[i]
    mat = np.eye(4)
    mat[:3,:3] = Rotation.from_quat(n.get("rotation",[0,0,0,1])).as_matrix() @ np.diag(n.get("scale",[1,1,1]))
    mat[:3,3] = n.get("translation",[0,0,0])
    parent = next((j for j,p in enumerate(nodes) if i in p.get("children",[])), None)
    return world_matrix(nodes,parent) @ mat if parent is not None else mat


def add_barrette(asset, binary):
    """Model a pierced brass crescent, a small star and a two-tone garnet at the temple."""
    primitives = []
    head = asset["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]["head"]["node"]
    # Use the frontmost hair triangle under the desired pin, including a short clearance.
    x,y = .135,1.42
    hair = next(m for m in asset["meshes"] if m["name"].startswith("Hair"))
    depths = []
    for p in hair["primitives"]:
        pos = accessor_values(asset,binary,p["attributes"]["POSITION"])
        idx = accessor_values(asset,binary,p["indices"]).reshape(-1,3)
        tri = pos[idx]
        u,v = tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        delta = np.array([x,y])-tri[:,0,:2]
        det = u[:,0]*v[:,1]-u[:,1]*v[:,0]
        ok = abs(det)>1e-9
        a = np.divide(delta[:,0]*v[:,1]-delta[:,1]*v[:,0],det,out=np.zeros_like(det),where=ok)
        b = np.divide(u[:,0]*delta[:,1]-u[:,1]*delta[:,0],det,out=np.zeros_like(det),where=ok)
        inside = ok & (a>=0) & (b>=0) & (a+b<=1)
        depths.extend((tri[:,0,2]+a*u[:,2]+b*v[:,2])[inside].tolist())
    anchor = np.array([x,y,max(depths)+.014])
    right = np.array([.81,.15,-.56])
    right /= np.linalg.norm(right)
    forward = np.cross(right,[0,1,0])
    forward /= np.linalg.norm(forward)
    up = np.cross(forward,right)
    inv = np.linalg.inv(world_matrix(asset["nodes"],head))
    blocks = {}
    def face(material, *verts):
        dest = blocks.setdefault(material, [])
        dest.extend([verts[:3]] if len(verts)==3 else [verts[:3],(verts[0],verts[2],verts[3])])
    gold, pale, garnet, pink, velvet, fold = range(6)
    # A midnight enamel medallion keeps fine gold details legible on blonde hair.
    angles = np.linspace(0,np.pi*2,41)
    for a,b in zip(angles,angles[1:]):
        def rim(theta,r,z):
            return (r*np.cos(theta),r*np.sin(theta),z)
        face(velvet,(0,0,-.001),rim(a,.034,-.002),rim(b,.034,-.002))
        face(fold,rim(a,.034,-.002),rim(a,.037,-.003),rim(b,.037,-.003),rim(b,.034,-.002))
        face(gold,rim(a,.037,-.003),rim(a,.037,-.006),rim(b,.037,-.006),rim(b,.037,-.003))
    # A strip of varying width forms the crescent. Both arcs share the two pointed ends.
    rows=[]
    for t in np.linspace(0,1,29):
        angle = np.radians(67+235*t)
        outer = .034
        inner = outer-.012*np.sin(np.pi*t)
        rows.append([(r*np.cos(angle),r*np.sin(angle),z) for r,z in
                     [(outer,0),(outer,.003),(inner,.004),(inner,0)]])
    for a,b in zip(rows,rows[1:]):
        for k in range(4):
            face(pale if k==1 else gold,a[k],b[k],b[(k+1)%4],a[(k+1)%4])
    def jewel(cx,cy,z,rx,ry,ring,depth,colors):
        edges=[(cx+rx*r*np.cos(a),cy+ry*r*np.sin(a),z) for a,r in ring]
        for k,(a,b) in enumerate(zip(edges,edges[1:]+edges[:1])):
            face(colors[k%len(colors)],a,b,(cx,cy,z+depth))
            face(colors[0],b,a,(cx,cy,z-depth*.45))
    ring=[(i*np.pi/4,1 if i%2==0 else .30) for i in range(8)]
    jewel(.009,.001,.006,.018,.024,ring,.004,[pale,gold])
    jewel(.020,.028,.004,.006,.010,ring,.002,[pale,gold])
    jewel(-.011,-.047,.004,.008,.014,[(i*np.pi/2,1) for i in range(4)],.006,[garnet,pink])
    face(gold,(-.012,-.029,.003),(-.010,-.029,.003),(-.010,-.036,.003),(-.012,-.036,.003))
    def stream(points, bounds=False):
        array = np.asarray(points,dtype="<f4")
        binary.extend(b"\0"*(-len(binary)%4))
        view = len(asset["bufferViews"])
        asset["bufferViews"].append(dict(buffer=0,byteOffset=len(binary),byteLength=array.nbytes,target=34962))
        binary.extend(array.tobytes())
        acc = dict(bufferView=view,componentType=5126,count=len(array),type="VEC3")
        if bounds: acc.update(min=array.min(axis=0).tolist(),max=array.max(axis=0).tolist())
        asset["accessors"].append(acc)
        return len(asset["accessors"])-1
    for index,(name,color) in enumerate([("Antique brass",[.53,.25,.075]),("Champagne enamel",[1,.72,.30]),
                                         ("Garnet",[.35,.012,.050]),("Rose facet",[.85,.055,.11]),("Midnight silk",[.044,.042,.096]),("Violet silk",[.12,.095,.20])]):
        positions,normals=[],[]
        for tri in blocks[index]:
            local=np.asarray(tri)
            points=(anchor+local @ np.array([right,up,forward])) @ inv[:3,:3].T+inv[:3,3]
            normal=np.cross(points[1]-points[0],points[2]-points[0])
            if np.linalg.norm(normal)<1e-11:continue
            positions.extend(points)
            normals.extend([normal/np.linalg.norm(normal)]*3)
        mat = len(asset["materials"])
        asset["materials"].append(dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=color+[1],metallicFactor=0,roughnessFactor=1),
            extensions={MTOON:dict(specVersion="1.0",shadeColorFactor=[v*.72 for v in color],
                                    shadingToonyFactor=.9)}))
        primitives.append(dict(attributes=dict(POSITION=stream(positions,True),NORMAL=stream(normals)),material=mat))
    asset["meshes"].append(dict(name="Lunar clockwork barrette",primitives=primitives))
    asset["nodes"][head]["children"].append(len(asset["nodes"]))
    asset["nodes"].append(dict(name="Lyra crescent, north star and garnet",mesh=len(asset["meshes"])-1))


def build(base, source, out, portrait=None):
    for p,digest in [(base,BASE),(source,VIVI)]:
        if sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Unexpected asset revision: {p}")
    asset,raw = read_glb(base)
    donor,_ = read_glb(source)
    binary=bytearray(raw)
    replacements={}
    for m in asset["materials"]:
        name=m["name"]
        role = next((r for hint,r in [("Body_00_SKIN","boot shafts"),("EyeIris","iris"),("HAIR","hair"),("Shoes","shoes"),("Tops","cloth")]
                     if hint in name),None)
        toon=m["extensions"][MTOON]
        if role or name.endswith("_SKIN"):
            toon.update(matcapFactor=[0,0,0],shadingToonyFactor=.90,shadingShiftFactor=.10,
                        shadeColorFactor=[.84,.75,.79] if role!="iris" else [1,1,1])
        # Other face slots in the pinned source use an 8x8 constant (127,127,255) map.
        m.pop("normalTexture",None)
        if role:
            tex=m["pbrMetallicRoughness"]["baseColorTexture"]["index"]
            im=asset["images"][asset["textures"][tex]["source"]]
            vi=im["bufferView"]
            v=asset["bufferViews"][vi]; start=v.get("byteOffset",0)
            with Image.open(BytesIO(raw[start:start+v["byteLength"]])) as source_im:
                result=recolor(source_im,role)
            data=BytesIO();result.save(data,format="PNG");replacements[vi]=data.getvalue()
    vrm = asset["extensions"]["VRMC_vrm"]
    face_node = next(i for i,n in enumerate(asset["nodes"]) if n["name"]=="Face" and "mesh" in n)
    target_names = asset["meshes"][asset["nodes"][face_node]["mesh"]]["extras"]["targetNames"]
    surprised = next(i for i,name in enumerate(target_names) if name.endswith("Fcl_ALL_Surprised"))
    vrm["expressions"]["preset"]["surprised"]["morphTargetBinds"] = [
        dict(node=face_node,index=surprised,weight=1.0)]
    add_physics(asset,donor)
    add_barrette(asset,binary)
    # Repack the buffer views to avoid retaining unreferenced copies of edited textures.
    packed=bytearray()
    for i,v in enumerate(asset["bufferViews"]):
        start=v.get("byteOffset",0)
        data=replacements.get(i,binary[start:start+v["byteLength"]])
        packed.extend(b"\0"*(-len(packed)%4))
        v.update(byteOffset=len(packed),byteLength=len(data));packed.extend(data)
    if portrait:
        with Image.open(portrait) as source_image:
            thumb = source_image.convert("RGBA")
            thumb.thumbnail((512,512))
            data = BytesIO()
            thumb.save(data,format="PNG")
        packed.extend(b"\0"*(-len(packed)%4))
        asset["bufferViews"].append(dict(buffer=0,byteOffset=len(packed),byteLength=data.tell()))
        vrm["meta"]["thumbnailImage"] = len(asset["images"])
        asset["images"].append(dict(name="Lyra portrait",mimeType="image/png",bufferView=len(asset["bufferViews"])-1))
        packed.extend(data.getvalue())
    packed.extend(b"\0"*(-len(packed)%4))
    asset["buffers"][0]["byteLength"]=len(packed)
    asset["extensions"]["VRMC_vrm"]["meta"].update(name="Lyra | 宵星リラ",version="1.0",
        authors=["Character Model Forge","pixiv Inc. / VRoid Project (Vivi base)"],
        avatarPermission="everyone",references=["https://vroid.pixiv.help/hc/ja/articles/900000088126"])
    asset["extensions"]["VRMC_vrm"]["meta"].pop("otherLicenseUrl",None)
    out.parent.mkdir(parents=True,exist_ok=True)
    write_glb(out,asset,packed)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("base","vivi","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--portrait",type=Path)
    args=parser.parse_args()
    build(args.base,args.vivi,args.output,args.portrait)

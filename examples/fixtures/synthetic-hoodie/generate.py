"""Generate an original test character and its independent guide."""
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw


def box(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def generate(output):
    output.mkdir(parents=True,exist_ok=False)
    size = (360,700)
    image = Image.new("RGBA",size)
    ink,skin,hair,cloth,trouser,shoe = "#272238","#b77b62","#236e83","#7864a4","#3e4a60","#313346"
    draw = ImageDraw.Draw(image)

    def polygon(points,color):
        draw.polygon(points,fill=color,outline=ink,width=2)

    draw.rounded_rectangle((165,96,195,145),radius=7,fill=skin,outline=ink,width=2)
    for sign in (-1,1):
        def mirror(points):
            return [(180+sign*(x-180),y) for x,y in points]
        polygon(mirror([(137,321),(177,338),(168,511),(153,655),(119,653),(125,523),(120,343)]),trouser)
        polygon(mirror([(117,638),(156,638),(157,670),(110,681),(99,675),(100,661)]),shoe)
        draw.line(mirror([(110,665),(142,663)]),fill="#82869a",width=4)
        polygon(mirror([(128,144),(151,168),(108,243),(77,333),(85,347),(73,370),
                        (50,365),(46,345),(58,317),(83,223)]),cloth)
        polygon(mirror([(58,321),(80,329),(85,347),(73,370),(50,365),(46,345)]),skin)
        draw.line(mirror([(62,307),(80,315)]),fill="#b4a2cb",width=3)

    polygon([(158,120),(202,120),(233,148),(246,327),(222,352),(137,352),(115,327),(128,148)],cloth)
    draw.line([(150,134),(180,159),(211,133)],fill="#a894c8",width=5)
    draw.line([(170,155),(167,212)],fill="#d7c7df",width=3)
    draw.line([(191,155),(195,207)],fill="#d7c7df",width=3)
    polygon([(151,267),(209,267),(220,304),(139,304)],"#65508e")
    draw.rounded_rectangle((143,37,217,116),radius=31,fill=skin,outline=ink,width=2)
    polygon([(140,79),(137,51),(143,30),(166,17),(192,18),(214,31),(221,55),(215,76),
             (206,52),(189,46),(174,61),(165,49),(147,76)],hair)
    polygon([(168,24),(173,10),(184,5),(196,10),(183,16),(180,24)],hair)
    for x in (162,198):
        draw.ellipse((x-10,70,x+10,83),fill="#fff1dd",outline=ink,width=1)
        draw.ellipse((x-4,70,x+4,83),fill="#7aa958",outline=ink,width=1)
        draw.rounded_rectangle((x-13,66,x+13,87),radius=5,outline=ink,width=2)
    draw.line([(175,74),(185,74)],fill=ink,width=2)
    draw.arc((170,89,190,102),0,180,fill=ink,width=2)

    source = output/"hoodie.png"
    image.save(source)
    parts = [
        {"id":"torso","parent":None,"pivot":[180,250],"z":40},
        {"id":"head","parent":"torso","pivot":[180,114],"z":60,"polygon":box(131,0,228,118)},
        {"id":"hair_tuft","parent":"head","pivot":[174,20],"z":61,"polygon":box(167,0,198,19)},
    ]
    for side,sign in (("l",1),("r",-1)):
        def mirror(points):
            return [(180+sign*(x-180),y) for x,y in points]
        entries = [
            ("arm","torso",(108,199),25,[(0,156),(123,156),(133,195),(116,241),(0,241)]),
            ("forearm","arm_"+side,(86,244),26,box(0,242,117,329)),
            ("hand","forearm_"+side,(66,329),27,box(0,329,100,378)),
            ("thigh","torso",(149,345),10,box(86,353,179,508)),
            ("shin","thigh_"+side,(142,505),11,box(86,505,179,641)),
            ("foot","shin_"+side,(136,637),12,box(85,638,179,690)),
        ]
        for name,parent,pivot,z,polygon_points in entries:
            parts.append({"id":name+"_"+side,"parent":parent,"pivot":mirror([pivot])[0],
                          "z":z,"polygon":mirror(polygon_points)})
    blink = [{"mask":box(x-10,69,x+10,84),"sample":[x,91],
              "stroke":[[x-8,74],[x,79],[x+8,74]]} for x in (162,198)]
    guide = {
        "schema_version":1,"id":"synthetic-hoodie","source":source.name,
        "git_blob_sha1":hashlib.sha1(f"blob {source.stat().st_size}\0".encode()+source.read_bytes()).hexdigest(),
        "coordinates":size,"base":"torso","parts":parts,"poses":[{"id":"neutral"},{"id":"wave","angles":{"arm_l":-14}}],
        "face":{"part":"head","blink":blink,
                "mouth":{"mask":box(168,91,192,105),"sample":[180,89],"oval":[172,94,188,103]}},
    }
    (output/"guide.json").write_text(json.dumps(guide,indent=2)+"\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))

"""Audit and compare exported Hybrid VRM with a Paper VRM baseline."""
import argparse
import json
from pathlib import Path
import struct
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

from forge import ALPHA, background, compare, contact_sheet
from rig import read_json, write_json


def read_glb(path):
    data = path.read_bytes()
    magic,version,size,json_bytes,kind = struct.unpack_from("<4sIII4s",data)
    if (magic,version,size,kind) != (b"glTF",2,len(data),b"JSON"):
        raise ValueError(f"Invalid GLB header: {path}")
    chunk_size,chunk_kind = struct.unpack_from("<I4s",data,20+json_bytes)
    binary = data[28+json_bytes:]
    if chunk_kind != b"BIN\x00" or len(binary) != chunk_size:
        raise ValueError(f"Invalid binary chunk: {path}")
    return json.loads(data[20:20+json_bytes]),binary


def structure(path):
    gltf,binary = read_glb(path)
    vrm = gltf["extensions"]["VRMC_vrm"]
    bones = vrm["humanoid"]["humanBones"]
    if vrm["specVersion"] != "1.0" or len(bones) < 15:
        raise ValueError(f"Invalid VRM humanoid: {path}")
    weight_ids = set()
    primitive_indices = []
    for mesh in gltf["meshes"]:
        for primitive in mesh["primitives"]:
            primitive_indices.append(primitive["indices"])
            weight_ids.add(primitive["attributes"]["WEIGHTS_0"])
    error = 0.
    for index in weight_ids:
        accessor = gltf["accessors"][index]
        if accessor["type"] != "VEC4" or accessor["componentType"] != 5126:
            raise ValueError("Unexpected weight accessor in the Blender export")
        view = gltf["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset",0)+accessor.get("byteOffset",0)
        for i in range(accessor["count"]):
            weights = struct.unpack_from("<4f",binary,start+i*view.get("byteStride",16))
            if not all(0<=value<=1 for value in weights):
                raise ValueError("Invalid normalized weight component")
            error = max(error,abs(1-sum(weights)))
    if error > 1e-5:
        raise ValueError(f"Skin weights are not normalized: {error}")
    return {"bytes":path.stat().st_size,"triangles":sum(gltf["accessors"][i]["count"]//3 for i in primitive_indices),
            "skin_weight_sets":sum(gltf["accessors"][i]["count"] for i in weight_ids),
            "max_weight_sum_error":error,
            "materials":len(gltf["materials"]),"textures":len(gltf["textures"]),"humanoid_assignments":len(bones),
            "mtoon_materials":sum("VRMC_materials_mtoon" in m.get("extensions",{}) for m in gltf["materials"]),
            "expressions":{key:len(value.get("morphTargetBinds",[]))
                           for key,value in vrm["expressions"]["preset"].items() if value.get("morphTargetBinds")}}


def load(path):
    with Image.open(path) as file:
        return file.convert("RGBA")


def frame(root,index):
    return root/"joint-frames"/f"{index:03d}.png"


def captures(root):
    viewer = read_json(root/"joint-viewer.json")
    return {name:i*viewer["framesPerCase"] for i,name in enumerate(
        dict.fromkeys(check["id"] for check in viewer["checks"]))}, viewer["framesPerCase"]


def silhouette(path):
    bbox = load(path).getchannel("A").point(ALPHA).getbbox()
    return 0 if bbox is None else bbox[2]-bbox[0]


def case_coverage(report):
    cases = {}
    for item in report["checks"]:
        maximum = max((value["coverage_loss"] for value in item["joint_pixels"].values()),default=0.)
        name = item["id"]
        cases[name] = max(maximum,cases.get(name,0.))
    return cases


def comparison(paper,hybrid,destination,toon=None,source=None):
    destination.mkdir(parents=True,exist_ok=True)
    before = read_json(paper/"joint-report.json")
    after = read_json(hybrid/"joint-report.json")
    old_indices,_ = captures(paper)
    new_indices,number = captures(hybrid)
    old_turn,new_turn = old_indices["turn"],new_indices["turn"]
    assets = [("Source PNG" if source else "Guided front reference",source or hybrid/"reference.png"),
              ("Paper front",paper/"front.png"),
              ("Hybrid front",hybrid/"front.png"),("Hybrid 45 degrees",hybrid/"hybrid-45.png"),
              ("Paper side",frame(paper,old_turn+3)),("Hybrid side",hybrid/"hybrid-90.png"),
              ("Hybrid back",hybrid/"hybrid-180.png"),("Hybrid opposite side",hybrid/"hybrid-270.png")]
    contact_sheet([(name,load(path)) for name,path in assets],destination/"profiles.png",columns=4)
    if toon:
        contact_sheet([(f"{label} / {angle}",load(root/f"hybrid-{angle}.png"))
                       for angle in (45,90,180) for label,root in (("Unlit",hybrid),("MToon",toon))],
                      destination/"shading.png",columns=2)
    motion_rows = []
    for name in ("arms-up","elbow-90","elbow-135","knee","squat","walk"):
        pick = 3 if name=="walk" else number//2
        for label,root,starts in (("Paper",paper,old_indices),("Hybrid",hybrid,new_indices)):
            motion_rows.append((f"{label} / {name}",load(frame(root,starts[name]+pick))))
    contact_sheet(motion_rows,destination/"pose-comparison.png",columns=4)
    result = {
        "paper":structure(paper/"paper-avatar.vrm"),"hybrid":structure(hybrid/"paper-avatar.vrm"),
        "neutral_paper":before["neutral"],"neutral_hybrid":after["neutral"],
        # At the same animation camera scale, quarter turn is exactly 90 degrees.
        "quarter_turn_width_px":{"paper":silhouette(frame(paper,old_turn+3)),
                                 "hybrid":silhouette(frame(hybrid,new_turn+3))},
        "hybrid_backing_topology":read_json(hybrid/"export.json")["relief"],
        "clipped_hybrid_frames":after["clipped_frames"],
        "peak_joint_coverage_losses":{"paper":case_coverage(before),"hybrid":case_coverage(after)},
    }
    if source:
        rendered = {label:load(root/"front.png") for label,root in (("paper",paper),("hybrid",hybrid))}
        original = load(source).resize(rendered["hybrid"].size,Image.Resampling.LANCZOS)
        result["original_png_comparison"] = {label:compare(original,image) for label,image in rendered.items()}
    if toon:
        result["mtoon"] = structure(toon/"paper-avatar.vrm")
    write_json(destination/"comparison.json",result)
    return result


def video(paper,hybrid,destination,voice_review=None,voice_wav=None):
    old,old_count = captures(paper)
    new,new_count = captures(hybrid)
    phases = [
        ("stand","正面",1.5,None),("turn","360° 回転・側面・背面",4,None),
        ("arms-up","両腕を上げる",2,None),("elbow-90","肘 90°",2,"rightLowerArm"),
        ("elbow-135","肘 135°",2,"rightLowerArm"),("knee","膝を曲げる",1.5,None),
        ("walk","足踏み",2,None),("wave","手を振る",2,None),
    ]
    for preset,caption in (("blink","まばたき"),("happy","笑顔"),("aa","あ"),("ih","い"),
                            ("ou","う"),("ee","え"),("oh","お")):
        phases.append((f"face-{preset}",caption,.5,"face"))
    speech = None
    if voice_review:
        manifest = read_json(voice_review/"viewer.json")
        phase = next(item for item in manifest["phases"] if item["id"]=="speech")
        speech = (phase["start"],phase["count"],manifest["fps"])
        seconds = speech[1]/speech[2]
        phases.append(("speech","ずんだもんの発話と口パク",seconds,"speech"))
    probe_files = {root:{c["filename"]:c["metrics"]["probes"] for c in read_json(root/"joint-viewer.json")["checks"]}
                   for root in (paper,hybrid)}
    fps = 30
    font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    title = ImageFont.truetype(font_path,44)
    label = ImageFont.truetype(font_path,34)
    out = destination/"comparison-portrait.mp4"
    command = ["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920",
               "-r",str(fps),"-i","-"]
    if speech:
        first,count,speech_fps = speech
        delay_ms = round(sum(round(fps*item[2]) for item in phases[:-1])*1000/fps)
        if voice_wav:
            delay_ms += round((manifest["speechStartSeconds"]-first/speech_fps)*1000)
            source = voice_wav
            trim = ""
        else:
            source = voice_review/"paper-motion.mp4"
            trim = f"atrim=start={first/speech_fps}:duration={count/speech_fps},asetpts=PTS-STARTPTS,"
        command += ["-i",str(source),
                    "-af",f"{trim}loudnorm=I=-16:TP=-1.5:LRA=11,adelay={delay_ms}:all=1,apad",
                    "-c:a","aac","-ar","48000","-b:a","128k","-shortest"]
    command += ["-c:v","libx264","-threads","3","-preset","veryfast","-crf","20",
                "-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    face_ratios = {root:1-read_json(root/"export.json")["reference_joints"]["head"][1]/
                        read_json(root/"export.json")["height_of_source_canvas_m"] for root in (paper,hybrid)}
    expected = 0
    with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
        for name,caption,seconds,probe in phases:
            count = round(fps*seconds)
            expected += count
            cached = {}
            for i in range(count):
                progress = i/(count-1)
                select = lambda n: n//2 if probe else round(progress*(n-1))
                if name.startswith("face-"):
                    key = (paper/f"{name}.png",hybrid/f"{name}.png")
                elif name == "speech":
                    first,source_count,_ = speech
                    key = (paper/"front.png",voice_review/"frames"/f"{first+round(progress*(source_count-1)):03d}.png")
                else:
                    key = frame(paper,old[name]+select(old_count)),frame(hybrid,new[name]+select(new_count))
                if key not in cached:
                    canvas = Image.new("RGB",(1080,1920),"#e2e7f2")
                    draw = ImageDraw.Draw(canvas)
                    draw.rectangle((0,0,1080,110),fill="#243247")
                    draw.text((540,52),caption,fill="white",font=title,anchor="mm")
                    for y,root,path,label_value in ((145,paper,key[0],"Paper VRM"),(1010,hybrid,key[1],"Hybrid VRM")):
                        rgba = load(path)
                        if probe in ("face","speech"):
                            mask = rgba.getchannel("A").point(ALPHA).getbbox()
                            if mask:
                                x0,y0,x1,y1 = mask
                                w = max(1,x1-x0)
                                h = round((y1-y0)*min(.55,face_ratios[root]+.075))
                                cx = (x1+x0)//2
                                crop = min(w//2,int(.9*h))
                                rgba = rgba.crop((cx-crop,y0,cx+crop,y0+h))
                        elif probe:
                            x,j = map(round,probe_files[root][path.name][probe])
                            half = round(rgba.height*.14)
                            rgba = rgba.crop((x-half,j-half,x+half,j+half))
                        pic = background(rgba)
                        pic = ImageOps.contain(pic,(980,785),Image.Resampling.LANCZOS)
                        canvas.paste(pic,((1080-pic.width)//2,y+55))
                        draw.text((48,y),label_value,fill="#20314a",font=label,anchor="lt")
                    if name=="speech":
                        draw.text((1020,1853),"VOICEVOX:ずんだもん",fill="#20314a",font=label,anchor="rt")
                    # This cache is bounded to the few repeated captured frames in a chapter.
                    cached.clear()
                    cached[key] = canvas.tobytes()
                process.stdin.write(cached[key])
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Portrait video encoding failed")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(out),"-f","null","-"],check=True)
    probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
       "-count_frames","-show_streams","-of","json",str(out)],text=True))["streams"][0]
    if (probe["width"],probe["height"],probe["r_frame_rate"],probe["codec_name"],int(probe["nb_read_frames"])) != (
            1080,1920,"30/1","h264",expected):
        raise RuntimeError("Unexpected portrait video format")
    audio = subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries",
                                    "stream=codec_name","-of","csv=p=0",str(out)],text=True).strip()
    if audio != ("aac" if speech else ""):
        raise RuntimeError("Unexpected portrait audio stream")
    return {"frames":expected,"fps":fps,"seconds":expected/fps,"dimensions":[1080,1920],"audio":audio or None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("paper","hybrid","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--mtoon",type=Path)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--portrait",action="store_true")
    parser.add_argument("--voice-review",type=Path)
    parser.add_argument("--voice-wav",type=Path)
    arguments = parser.parse_args()
    result = comparison(arguments.paper,arguments.hybrid,arguments.output,arguments.mtoon,arguments.source)
    if arguments.portrait:
        result["portrait"] = video(arguments.paper,arguments.hybrid,arguments.output,arguments.voice_review,arguments.voice_wav)
        write_json(arguments.output/"comparison.json",result)


if __name__ == "__main__":
    main()

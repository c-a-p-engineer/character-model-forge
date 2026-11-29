"""Prepare or encode a 27-second vertical VRM demo with the local three-vrm viewer."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageFont

FPS, DURATION = 30, 27
FIRST_VRM = 66
POST = "イラスト1枚から、動く3Dキャラクターへ。開発中のCharacter Model Forgeで生成したVRMを、手振り・足踏み・360°回転で紹介します。5母音の口パクも音声に同期。VOICEVOX:ずんだもん"
SILENT_POST = "イラスト1枚から、動く3Dキャラクターへ。開発中のCharacter Model Forgeで生成したVRMを、手振り・足踏み・360°回転で紹介します。"


def prepare(args):
    out = args.out
    out.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(args.vrm,out/"stylized-avatar.vrm")
    if args.manifest:
        shutil.copyfile(args.manifest,out/"stylized-export.json")
    else:
        (out/"stylized-export.json").write_text("{}\n")
    if args.art:
        shutil.copyfile(args.art,out/"original.png")
    clips = []
    for name,start,end in (("intro",3.05,10.),("body",10.15,18.),("turn",18.10,23.)):
        if args.voice is None:
            break
        folder = args.voice/name
        timing = json.loads((folder/"zundamon-timing.json").read_text())
        if start+timing["duration_seconds"]>end:
            raise ValueError(f"Speech doesn't fit the {name} chapter")
        audio = folder/"zundamon.wav"
        if not audio.is_file():
            raise FileNotFoundError(audio)
        clips.append({**timing,"start":start,"wav":str(audio.resolve())})
    (out/"sns-audio.json").write_text(json.dumps(clips,ensure_ascii=False,indent=2)+"\n")


def artwork(path):
    display = Image.new("RGB",(936,1248),"#f2efe7")
    if path.is_file():
        with Image.open(path) as opened:
            portrait = opened.convert("RGBA")
        portrait = portrait.crop(portrait.getchannel("A").point(lambda a:255 if a>=200 else 0).getbbox())
        portrait.thumbnail((815,993),Image.Resampling.LANCZOS)
        display.paste(portrait,((display.width-portrait.width)//2,(display.height-portrait.height)//2),portrait)
    return display


def plates(font_path, audio, has_art, viewer):
    font = lambda n: ImageFont.truetype(str(font_path),n,index=0)
    brand,heading,secondary,caption,small = (font(n) for n in (50,73,42,47,30))
    ink,sub,accent = "#282538","#595166","#8e4558"
    rows = [
        ("イラスト1枚から", "3Dキャラクターへ", "", ""),
        ("手振りと表情", "", "まばたきと口の動き", ""),
        ("全身が動く", "", "腕を広げて、軽く足踏み", ""),
        ("360° 回転", "", "横や後ろも見てね", ""),
        ("Character Model Forge", "", "AIによるVRM自動生成・開発中", ""),
    ]
    if not has_art:
        rows[0] = ("VRM動作デモ","","全身を映したモーション紹介","")
    if audio:
        rows[1] = (*rows[1][:2],"イラストから3Dキャラクターへ。","Character Model Forgeを開発中！")
        rows[2] = (*rows[2][:2],"まばたきや口パク、手振りに足踏み。","イラストのキャラクターが動きます。")
        rows[3] = (*rows[3][:2],"横や後ろも見てね。","もっとアニメらしいキャラクターへ。")
    elif not viewer["blink"] or not viewer["vowels"]:
        rows[1] = ("手を振る", "", "手と首の動き", "")
    for index,(title,second,line,extra) in enumerate(rows):
        still = Image.new("RGB",(1080,1920),"#f2efe7")
        draw = ImageDraw.Draw(still)
        if index<4:
            draw.text((540,194),"Character Model Forge",font=brand,anchor="mm",fill=accent)
        else:
            draw.text((540,194),"AIによるVRM自動生成",font=secondary,anchor="mm",fill=accent)
        draw.text((540,290 if not second else 270),title,font=heading,anchor="mm",fill=ink)
        if second:
            draw.text((540,363),second,font=heading,anchor="mm",fill=ink)
        if line:
            draw.text((540,1650),line,font=caption,anchor="mm",fill=ink)
        if extra:
            draw.text((540,1710),extra,font=secondary,anchor="mm",fill=sub)
        if audio:
            draw.text((540,1812),"VOICEVOX:ずんだもん",font=small,anchor="mm",fill=sub)
        yield still


def stage_frame(folder, index):
    with Image.open(folder/"sns-frames"/f"{max(index,FIRST_VRM):04d}.jpg") as source:
        return source.resize((936,1248),Image.Resampling.LANCZOS)


def frame_bounds(out):
    margins = [432,576,432,576]
    for i in range(FIRST_VRM,FPS*DURATION):
        with Image.open(out/"sns-frames"/f"{i:04d}.jpg") as frame:
            rgb=frame.convert("RGB")
            blank=Image.new("RGB",rgb.size,rgb.getpixel((0,0)))
            mb=ImageChops.difference(rgb,blank).convert("L").point(lambda x:255 if x>25 else 0).getbbox()
            if mb is None:
                raise ValueError(f"No visible model for frame {i}")
            current=(mb[0],mb[1],rgb.width-mb[2],rgb.height-mb[3])
            margins=[min(x,y) for x,y in zip(margins,current,strict=True)]
    if min(margins)<4:
        raise ValueError(f"Stage framing too close to an edge: {margins}")
    return margins


def encode(args):
    out=args.out
    clips=json.loads((out/"sns-audio.json").read_text())
    viewer=json.loads((out/"sns-viewer.json").read_text())
    margins=frame_bounds(out)
    required={"aa","ih","ou","ee","oh"}
    if clips and (not required.issubset(viewer["vowels"]) or not required.issubset(viewer["activeVisemes"])):
        raise ValueError("The spoken demo requires visible bindings and timed activity for all five vowels")
    original=out/"original.png"
    intro=artwork(original)
    backgrounds=list(plates(args.font, bool(clips),original.is_file(),viewer))
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size","1080x1920","-framerate",str(FPS),"-i","-"]
    for clip in clips:
        command.extend(["-i",clip["wav"]])
    if clips:
        delayed = [f"[{i+1}:a]adelay={round(clip['start']*1000)}:all=1[a{i}]"
                   for i,clip in enumerate(clips)]
        sources="".join(f"[a{i}]" for i in range(len(clips)))
        audio=f"{sources}amix=inputs={len(clips)}:normalize=0,apad=whole_dur=27,atrim=duration=27,loudnorm=I=-16:TP=-1.5:LRA=9[a]"
        command.extend(["-filter_complex",";".join([*delayed,audio]),"-map","0:v","-map","[a]",
                        "-c:a","aac","-b:a","160k","-ar","48000"])
    command.extend(["-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                    "-movflags","+faststart","-t",str(DURATION),str(out/"sns-demo.mp4")])
    with subprocess.Popen(command,stdin=subprocess.PIPE) as ffmpeg:
        for index in range(FPS*DURATION):
            t=index/FPS
            chapter=sum(t>=p for p in (3,10,18,23))
            frame=backgrounds[chapter].copy()
            if original.is_file() and index<FIRST_VRM:
                hero=intro
            else:
                hero=stage_frame(out,index)
                if original.is_file() and index<90:
                    u=(index-FIRST_VRM)/(90-FIRST_VRM)
                    hero=Image.blend(intro,hero,u*u*(3-2*u))
            frame.paste(hero,(72,392))
            ffmpeg.stdin.write(frame.tobytes())
            if index==118:
                frame.save(out/"thumbnail.png")
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Video encode failed")
    result=subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format",
                                    "-of","json",str(out/"sns-demo.mp4")],text=True)
    probe=json.loads(result)
    video,=[s for s in probe["streams"] if s["codec_type"]=="video"]
    audio=[s for s in probe["streams"] if s["codec_type"]=="audio"]
    if (video["codec_name"],video["width"],video["height"],video["r_frame_rate"],int(video["nb_frames"])) != (
        "h264",1080,1920,"30/1",810
    ) or abs(float(probe["format"]["duration"])-27)>.035 or len(audio)!=int(bool(clips)):
        raise ValueError("Unexpected video streams or frame count")
    if audio and (audio[0]["codec_name"]!="aac" or abs(float(audio[0]["duration"])-27)>.05):
        raise ValueError("Unexpected AAC duration")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(out/"sns-demo.mp4"),"-f","null","-"],check=True)
    assert len(POST)<=140
    (out/"post.txt").write_text((POST if clips else SILENT_POST)+"\n")
    report={"streams":probe["streams"], "duration_seconds":27,"decoded":True,
            "stage_min_margins_ltrb":margins, "voice":clips, "viewer":viewer,
            "vrm_sha256":hashlib.sha256((out/"stylized-avatar.vrm").read_bytes()).hexdigest()}
    (out/"sns-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="operation",required=True)
    first=sub.add_parser("prepare")
    for item in ("vrm","out"):
        first.add_argument(item,type=Path)
    for item in ("art","manifest","voice"):
        first.add_argument(f"--{item}",type=Path)
    second=sub.add_parser("encode")
    second.add_argument("out",type=Path)
    second.add_argument("--font",type=Path,default=Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"))
    args=parser.parse_args()
    (prepare if args.operation=="prepare" else encode)(args)


if __name__=="__main__":
    main()

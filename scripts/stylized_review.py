"""Compare the volumetric viewer renders and verify the decoded motion video."""
import argparse
from array import array
from pathlib import Path
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont

from forge import ALPHA, background, compare, contact_sheet, detached_alpha
from rig import read_json, write_json


def load(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def bounds(image):
    return image.getchannel("A").point(ALPHA).getbbox()


def aligned(image, height=552, canvas=(540, 720)):
    crop = image.crop(bounds(image))
    width = round(crop.width*height/crop.height)
    crop = crop.resize((width,height),Image.Resampling.LANCZOS)
    result = Image.new("RGBA",canvas)
    result.alpha_composite(crop,((canvas[0]-width)//2,(canvas[1]-height)//2))
    return result


def clipped(image):
    x0,y0,x1,y1 = bounds(image) or (0,0,0,0)
    return x0 == 0 or y0 == 0 or x1 == image.width or y1 == image.height


def audio_onset(path):
    pcm = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(path),
                                   "-map","0:a:0","-ac","1","-ar","16000","-f","s16le","-"])
    samples = array("h",pcm)
    # Require sustained energy across a 10 ms window so isolated codec
    # noise or a single sample cannot mark the beginning of the voice.
    for index in range(0,len(samples)-160,160):
        if sum(abs(sample) for sample in samples[index:index+160]) > 160*220:
            return index/16000
    raise ValueError("No audible signal found")


def make_video(root, viewer, voice):
    frames = sorted((root/"frames").glob("*.png"))
    if len(frames) != viewer["frameCount"]:
        raise ValueError("Incomplete viewer frame sequence")
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",22)
    speech = viewer.get("speech")
    if bool(speech) != bool(voice):
        raise ValueError("Viewer timing and local voice directory must be provided together")
    audio = []
    if speech:
        sample = voice/"zundamon.wav"
        with wave.open(str(sample),"rb") as wav:
            seconds = wav.getnframes()/wav.getframerate()
        if abs(seconds-speech["durationSeconds"]) > .02:
            raise ValueError("Speech WAV and phoneme timing durations differ")
        delay = round(speech["startSeconds"]*1000)
        audio = ["-i",str(sample),"-af",f"adelay={delay}:all=1,apad",
                 "-c:a","aac","-b:a","96k","-shortest"]
    with tempfile.TemporaryDirectory() as directory:
        for chapter in viewer["chapters"]:
            start = chapter["start"]
            for path in frames[start:start+chapter["count"]]:
                render = load(path)
                if chapter["id"] not in ("blink","speech","grip","cowlick") and clipped(render):
                    raise ValueError(f"Clipped full-body video frame: {path.name}")
                body = background(render)
                canvas = Image.new("RGB",(body.width,body.height+48),"#243247")
                canvas.paste(body,(0,48))
                ImageDraw.Draw(canvas).text((canvas.width//2,24),chapter["label"],
                                             anchor="mm",fill="white",font=font)
                if speech and chapter["id"] == "speech":
                    ImageDraw.Draw(canvas).text((canvas.width-12,canvas.height-8),speech["credit"],
                                                 anchor="rs",fill="#27354e",font=font)
                canvas.save(Path(directory)/path.name,compress_level=1)
        out = root/"stylized-motion.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-framerate",str(viewer["fps"]),
                        "-i",str(Path(directory)/"%03d.png"),*audio,"-c:v","libx264","-threads","2",
                        "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],check=True)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(out),"-f","null","-"],check=True)
    count = int(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames",
        "-show_entries","stream=nb_read_frames","-of","default=nw=1:nk=1",str(out)],text=True))
    if count != len(frames):
        raise ValueError(f"Decoded {count} frames instead of {len(frames)}")
    audio_check = None
    if speech:
        expected = speech["startSeconds"]+audio_onset(sample)
        actual = audio_onset(out)
        if abs(actual-expected) > .06:
            raise ValueError(f"Audio onset {actual:.3f}s disagrees with pose timeline {expected:.3f}s")
        audio_check = {"expected_onset_seconds":expected,"decoded_onset_seconds":actual}
    return count,audio_check


def review(root, original, paper=None, previous=None, voice=None):
    names = ("front","three-quarter","side","back","shoulder","elbow","knee","head-turn","face-open","blink")
    renders = {name:load(root/(name+".png")) for name in names}
    front = aligned(renders["front"])
    reference = aligned(load(original))
    comparison = [("Original (aligned)",reference)]
    if paper:
        comparison.append(("Paper VRM (aligned)",aligned(load(paper))))
    previous_render = aligned(load(previous)) if previous else None
    if previous_render:
        comparison.append(("Previous 3D (aligned)",previous_render))
    comparison.append(("Refined 3D (aligned)",front))
    contact_sheet(comparison,root/"comparison.png",columns=len(comparison))
    # This review backend's reference is the four-head design. Use an identical
    # head crop in neutral alignment so the eye shape can be checked directly.
    x0,y0,x1,y1 = bounds(reference)
    center=(x0+x1)//2
    height=y1-y0
    half=round(height*.24)
    head_box=(center-half,y0,center+half,y0+round(height*.365))
    faces=[("Original",reference.crop(head_box))]
    if previous_render:
        faces.append(("Previous 3D",previous_render.crop(head_box)))
    faces.append(("Current 3D",front.crop(head_box)))
    contact_sheet(faces,root/"head-comparison.png",columns=len(faces),cell_size=(280,250))

    contact_sheet(list(renders.items())[:8],root/"view-poses.png",columns=4)
    contact_sheet([(name,renders[name]) for name in ("face-open","blink")],root/"blink-comparison.png",columns=2)
    viseme_names = ("aa","ih","ou","ee","oh")
    contact_sheet([("Neutral",renders["face-open"])] +
                  [(name,load(root/f"viseme-{name}.png")) for name in viseme_names],
                  root/"visemes.png",columns=3)
    if (root/"grip.png").exists():
        contact_sheet([(caption,load(root/(name+".png"))) for caption,name in (
            ("Open hand","open-hand"),("Bent fingers","grip"),("Face","face-open"),("Tuft bend","cowlick")
        )],root/"detail-motion.png",columns=2)
    sizes = {}
    for name,image in renders.items():
        box = bounds(image)
        if not box:
            raise ValueError(f"Empty render: {name}")
        if name not in ("face-open","blink") and clipped(image):
            raise ValueError(f"Clipped full-body render: {name}")
        sizes[name] = {"width_px":box[2]-box[0],"height_px":box[3]-box[1],
                       "detached_quarter_pixels":detached_alpha(image.getchannel("A"))}
    side_ratio = sizes["side"]["width_px"]/sizes["front"]["width_px"]
    if side_ratio < .35:
        raise ValueError(f"Side silhouette is too thin: {side_ratio:.3f}")
    viewer = read_json(root/"stylized-viewer.json")
    count,audio = make_video(root,viewer,voice)
    write_json(root/"report.json",{"front_to_original":compare(reference,front),
        "views":sizes,"side_to_front_width_ratio":side_ratio,"viewer":viewer,"decoded_frames":count,
        "full_body_frames_unclipped":sum(chapter["count"] for chapter in viewer["chapters"]
                                        if chapter["id"] not in ("blink","speech","grip","cowlick")),
        "audio":audio, "previous_front_to_original":compare(reference,aligned(load(previous))) if previous else None})


def compare_face_flow(previous, current):
    """Matched close-ups isolate the local face and hair geometry change."""
    result = {}
    for name, views in (
        ("orbital-comparison", ("face-open", "face-quarter", "face-profile", "blink-quarter")),
        ("rear-flow-comparison", ("hair-rear-quarter", "hair-rear")),
    ):
        tiles=[]
        for view in views:
            before=load(previous/f"{view}.png")
            after=load(current/f"{view}.png")
            tiles.extend(((f"Before / {view}",before),(f"Current / {view}",after)))
            result[view]=compare(before,after)
        contact_sheet(tiles,current/f"{name}.png",columns=2,cell_size=(280,330))
    write_json(current/"face-flow-comparison.json",result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("--paper-front",type=Path)
    parser.add_argument("--previous-front",type=Path)
    parser.add_argument("--voice",type=Path)
    args = parser.parse_args()
    review(args.output,args.source,args.paper_front,args.previous_front,args.voice)


if __name__ == "__main__":
    main()

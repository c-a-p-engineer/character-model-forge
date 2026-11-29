"""Render image2live2d IRR keyforms and stream a narrated demo through FFmpeg."""
import argparse
import base64
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import os
import hashlib
import json
from pathlib import Path
import subprocess
from threading import Thread
from time import perf_counter

from PIL import Image, ImageDraw, ImageFont, ImageOps

from forge import contact_sheet
from rig import write_json
from rigging import load_rig
from timeline import CHAPTERS, FPS, LENGTH, SEED, VOICE_START, VOWELS, timeline

from playwright.sync_api import sync_playwright

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        return


@contextmanager
def viewer(root):
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=root))
    thread = Thread(target=server.serve_forever,daemon=True)
    thread.start()
    chromium = os.environ.get("CHROMIUM","/usr/bin/chromium")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chromium,args=["--no-sandbox",
                "--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/viewer.html?offline")
            page.wait_for_function("Boolean(window.forgePose || window.forgeError)",timeout=20000)
            error = page.evaluate("window.forgeError ?? null")
            if error:
                raise RuntimeError(error)
            try:
                yield page
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def render(page, shape, settings, width=320, scale=1):
    height = 2*round(width*shape[1]/shape[0]/2)
    data = page.evaluate("args => window.forgePose(...args)",
                         [settings,{"width":width,"height":height,"scale":scale}])
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGBA")


def pose_cases():
    poses = [(f"face-{ix}-{iy}",{"ParamAngleX":15*ix,"ParamAngleY":12*iy})
             for iy in (1,0,-1) for ix in (-1,0,1)]
    poses += [("blink",{"ParamEyeLOpen":0,"ParamEyeROpen":0}),
              ("gaze",{"ParamEyeBallX":.8}),
              ("happy",{"ParamMouthForm":.65,"ParamEyeLSmile":1,"ParamEyeRSmile":1}),
              ("surprise",{"ParamMouthOpenY":.85,"ParamMouthForm":-.7}),
              ("tilt",{"ParamAngleZ":13}),
              ("wave",{"ParamArmLA":8,"ParamArmLB":5}),
              ("arms",{"ParamArmLA":9.5,"ParamArmRA":9.5,"ParamArmLB":6,"ParamArmRB":6}),
              ("knees",{"ParamLegLA":4,"ParamLegRA":-4,"ParamLegLB":-7,"ParamLegRB":7}),
              ("step",{"ParamLegLA":5,"ParamLegLB":-6,"ParamLegRA":-1})]
    poses += [(v,{"ParamMouthOpenY":o,"ParamMouthForm":f}) for v,(o,f) in VOWELS.items()]
    return poses


def stills(page, shape, out):
    images = {}
    for name, settings in pose_cases():
        frame = render(page,shape,settings)
        frame.save(out/f"{name}.png")
        images[name]=frame
    front = images["face-0-0"]
    repeat = render(page,shape,{})
    if front.tobytes()!=repeat.tobytes():
        raise RuntimeError("Neutral rendering is not reproducible")
    contact_sheet([(n,im) for n,im in images.items() if n.startswith("face-")],
                  out/"faces.png",columns=3,cell_size=(200,317))
    contact_sheet([(n,im) for n,im in images.items() if not n.startswith("face-")],
                  out/"poses.png",columns=5,cell_size=(165,264))
    return {n:hashlib.sha256(im.tobytes()).hexdigest() for n,im in images.items()}


def video(model, page, shape, out, timing, wav, width, seconds):
    frame_count = round(FPS*seconds)
    motion = list(timeline(model,frame_count,timing,SEED))
    font = ImageFont.truetype(FONT,18)
    width_px,height_px=480,600
    command=["ffmpeg","-nostdin","-loglevel","error","-n","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{width_px}x{height_px}","-r",str(FPS),"-i","-"]
    if wav:
        command+=["-i",str(wav),"-map","0:v","-map","1:a","-af",f"adelay={1000*VOICE_START}:all=1,apad",
                  "-c:a","aac","-b:a","128k","-shortest"]
    path=out/"demo.mp4"
    command+=["-c:v","libx264","-threads","3","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as writer:
        for index,settings in enumerate(motion):
            t=index/FPS
            art=render(page,shape,settings,width,.91)
            art=ImageOps.contain(art,(440,520))
            card=Image.new("RGB",(width_px,height_px),"#f9f5fb")
            card.paste(art,((width_px-art.width)//2,52+(515-art.height)//2),art)
            label=next(label for at,label in reversed(CHAPTERS) if t>=at)
            pen=ImageDraw.Draw(card)
            pen.text((20,15),label,font=font,fill="#322039")
            if wav:
                pen.text((20,568),"VOICEVOX:ずんだもん",font=font,fill="#322039")
            writer.stdin.write(card.tobytes())
            if index%90==0:
                print(f"Frame {index}/{frame_count}",flush=True)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("FFmpeg failed")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
    report=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]))
    v=next(s for s in report["streams"] if s["codec_type"]=="video")
    if int(v["nb_frames"])!=frame_count or (wav is not None)!=any(s["codec_type"]=="audio" for s in report["streams"]):
        raise RuntimeError("Unexpected media stream layout")
    write_json(out/"streams.json",report)
    write_json(out/"timeline.json",{"version":1,"fps":FPS,"seed":SEED,"canvas":list(shape),
                                    "frames":motion,"license_notes":"uses the corresponding asset terms"})


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("rig",type=Path)
    cli.add_argument("source",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--wav",type=Path)
    cli.add_argument("--timing",type=Path)
    cli.add_argument("--seconds",type=float,default=LENGTH)
    cli.add_argument("--width",type=int,default=300)
    cli.add_argument("--still-only",action="store_true")
    a=cli.parse_args()
    if bool(a.wav)!=bool(a.timing) or not 0<a.seconds<=60 or not 100<=a.width<=800:
        cli.error("Use a matching WAV and phoneme JSON together and valid duration/width")
    a.out.mkdir(parents=True,exist_ok=False)
    model,_=load_rig(a.rig)
    with Image.open(a.source) as source:
        shape=source.size
    started = perf_counter()
    with viewer(a.rig) as page:
        write_json(a.out/"stills.json",stills(page,shape,a.out))
        if not a.still_only:
            video(model,page,shape,a.out,json.loads(a.timing.read_text()) if a.timing else None,a.wav,a.width,a.seconds)
        write_json(a.out/"render-report.json",{"renderer":page.evaluate("window.forgeGL()"),
                    "seconds":round(perf_counter()-started,3),"width":a.width,"fps":FPS})

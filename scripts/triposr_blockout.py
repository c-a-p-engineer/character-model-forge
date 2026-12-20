"""Offline CPU harness for upstream TripoSR; skimage is an optional MC replacement."""
import argparse
import importlib.util
import os
import sys
import time
import types
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--src",type=Path,required=True,help="pinned official repository root")
p.add_argument("--weights",type=Path,required=True,help="local directory with config.yaml and model.ckpt")
p.add_argument("--dino",type=Path,required=True,help="local official DINO-ViT config.json")
p.add_argument("--image",type=Path,required=True,help="front render of isolated subject")
p.add_argument("--out",type=Path,required=True)
p.add_argument("--res",type=int,default=128)
p.add_argument("--threads",type=int,default=5)
p.add_argument("--chunk",type=int,default=4096)
a=p.parse_args()
assert 64<=a.res<=256 and a.threads>0 and a.chunk>0
for f in (a.src/"tsr/system.py",a.weights/"config.yaml",a.weights/"model.ckpt",a.dino,a.image):
    if not f.is_file(): raise FileNotFoundError(f)
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1",TORCH_FORCE_WEIGHTS_ONLY_LOAD="1",CUDA_VISIBLE_DEVICES="")
sys.path.insert(0,str(a.src.resolve()))

import numpy as np
import torch
from PIL import Image

torch.set_num_threads(a.threads)
torch.set_num_interop_threads(1)
fallback = importlib.util.find_spec("torchmcubes") is None
if fallback:
    from skimage.measure import marching_cubes as sk_mc
    shim = types.ModuleType("torchmcubes")
    def marching_cubes(volume, level):
        # With positive density inside, ascent + normal/winding check below.
        v,f,_,_=sk_mc(volume.detach().cpu().numpy(), level=float(level),
                     gradient_direction="descent",allow_degenerate=False)
        # Upstream helper reverses torchmcubes xyz output back to tensor axis order.
        return (torch.from_numpy(v[:,::-1].copy()),
                torch.from_numpy(f.astype(np.int64,copy=True)))
    shim.marching_cubes=marching_cubes
    sys.modules["torchmcubes"]=shim

for optional in ('rembg','imageio'):
    if importlib.util.find_spec(optional) is None:
        placeholder=types.ModuleType(optional)
        def unused(name, module=optional):
            if name.startswith('__'): raise AttributeError(name)
            raise RuntimeError(f"Optional {module}.{name} is not allowed in this mesh-only run")
        placeholder.__getattr__=unused
        sys.modules[optional]=placeholder

from tsr.system import TSR
from tsr.models.tokenizers import image as dino

def local_only(*args,repo_id=None,filename=None,**kwargs):
    if args or (repo_id,filename)!=("facebook/dino-vitb16","config.json"):
        raise RuntimeError(f"Unexpected weights request: {repo_id}/{filename}")
    return str(a.dino.resolve())
dino.hf_hub_download=local_only

def step(name,t):
    print(f"{name}: {time.monotonic()-t:.3f} s",flush=True);return time.monotonic()

start=t=time.monotonic()
im=Image.open(a.image).convert("RGBA")
alpha=im.getchannel("A")
if alpha.getextrema()[0] < 255:
    im=im.crop(alpha.getbbox())
im.thumbnail((436,436), Image.Resampling.LANCZOS)
q=Image.new("RGBA",(512,512),(127,127,127,255))
q.alpha_composite(im, ((512-im.width)//2,(512-im.height)//2))
q=q.convert("RGB")
a.out.parent.mkdir(parents=True,exist_ok=True)
q.save(a.out.with_name(a.out.stem+"-input.png"))
t=step("Prepare input",t)
model=TSR.from_pretrained(str(a.weights.resolve()),"config.yaml","model.ckpt").eval()
model.renderer.set_chunk_size(a.chunk)
t=step("Safe weight load",t)
with torch.inference_mode():
    codes = model([q],device="cpu")
    t=step("CPU network inference",t)
    mesh, = model.extract_mesh(codes,True,resolution=a.res)
    t=step("Mesh extraction and colors",t)
if fallback and mesh.volume < 0:
    mesh.invert()
if not np.isfinite(mesh.vertices).all() or len(mesh.faces)==0:
    raise RuntimeError("Empty/non-finite mesh")
mesh.export(a.out)
step("Export",t); step("Total",start)
print(f"torch={torch.__version__} resolution={a.res} fallback_skimage={fallback} vertices={len(mesh.vertices)} faces={len(mesh.faces)} watertight={mesh.is_watertight} signed_volume={mesh.volume:.6g}",flush=True)

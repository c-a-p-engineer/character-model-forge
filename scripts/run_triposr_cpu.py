"""Run the pinned, CPU-adapted TripoSR with checked local weights and an RGBA image."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

from PIL import Image

REVISION = "107cefdc244c39106fa830359024f6a2f1c78871"
WEIGHT_FILES = {
    "model.ckpt": "429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee",
    "config.yaml": "74ca708ce086bf68e97709ea6b3d91f14717921c04691e84043f0eb8fcc68e62",
    "dino-config.json": "b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c",
}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def prepare_image(source, ratio=0.85, keep_frame=False):
    with Image.open(source) as image:
        rgba = image.convert("RGBA")
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] == 255:
        raise ValueError("An RGBA foreground with transparent background is required")
    bounds = alpha.point(lambda v: 255 if v >= 128 else 0).getbbox()
    if bounds is None:
        raise ValueError("No foreground with alpha >= 128")
    foreground = rgba if keep_frame else rgba.crop(bounds)
    size = round(max(foreground.size) / ratio)
    background = Image.new("RGB", (size, size), (128, 128, 128))
    offset = tuple((size - side) // 2 for side in foreground.size)
    background.paste(foreground, offset, foreground.getchannel("A"))
    return background.resize((512, 512), Image.Resampling.LANCZOS)


def run(args):
    revision = subprocess.check_output(
        ["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != REVISION:
        raise ValueError(f"Expected TripoSR revision {REVISION}, found {revision}")
    for name, expected in WEIGHT_FILES.items():
        if digest(args.weights / name) != expected:
            raise ValueError(f"SHA-256 mismatch for {name}")
    image = prepare_image(args.image, keep_frame=args.keep_frame)
    args.out.mkdir(parents=True, exist_ok=False)
    image.save(args.out / "input.png")

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    sys.path.insert(0, str(args.upstream.resolve()))
    import torch
    from omegaconf import OmegaConf
    from tsr.system import TSR

    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    torch.manual_seed(0)
    cfg = OmegaConf.load(args.weights / "config.yaml")
    OmegaConf.resolve(cfg)
    cfg.image_tokenizer.pretrained_model_name_or_path = str((args.weights / "dino-config.json").resolve())
    start = time.perf_counter()
    # Upstream weights contain the image tokenizer too. Only its config is needed separately.
    state = torch.load(args.weights / "model.ckpt", map_location="cpu", weights_only=True, mmap=True)
    model = TSR(cfg)
    model.load_state_dict(state, strict=True, assign=True)
    del state
    model.eval()
    model.renderer.set_chunk_size(args.chunk)
    loaded = time.perf_counter()
    print(f"Weights loaded in {loaded - start:.2f}s", flush=True)
    with torch.inference_mode():
        codes = model([image], device="cpu")
        encoded = time.perf_counter()
        print(f"Image encoded in {encoded - loaded:.2f}s", flush=True)
    for resolution in args.resolution:
        out = args.out if len(args.resolution) == 1 else args.out / str(resolution)
        out.mkdir(exist_ok=True)
        extract_start = time.perf_counter()
        with torch.inference_mode():
            mesh, = model.extract_mesh(codes, has_vertex_color=True, resolution=resolution)
        save_mesh(mesh, out, resolution, args, revision, start, loaded, encoded, extract_start)


def save_mesh(mesh, out, resolution, args, revision, start, loaded, encoded, extract_start):
    import numpy as np
    import torch

    extracted = time.perf_counter()
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("TripoSR returned an empty or nonfinite mesh")
    mesh.fix_normals(multibody=True)
    components = sorted((len(component.faces) for component in mesh.split(only_watertight=False)),
                        reverse=True)
    # TripoSR's front camera looks from +X, with +Y right and +Z up.
    # glTF uses +Z toward the front camera, +X right, and +Y up.
    mesh.apply_transform(np.array(((0, 1, 0, 0), (0, 0, 1, 0),
                                   (1, 0, 0, 0), (0, 0, 0, 1))))
    path = out / "mesh.glb"
    mesh.export(path, include_normals=True)
    report = {
        "source_revision": revision, "checkpoint_sha256": WEIGHT_FILES["model.ckpt"],
        "input_sha256": digest(args.image), "resolution": resolution, "threads": args.threads,
        "chunk_size": args.chunk, "keep_frame": args.keep_frame, "torch": torch.__version__, "vertices": len(mesh.vertices),
        "triangles": len(mesh.faces), "bytes": path.stat().st_size, "watertight": mesh.is_watertight,
        "winding_consistent": mesh.is_winding_consistent, "component_count": len(components),
        "largest_components_by_triangles": components[:10],
        "gltf_extents_xyz": mesh.extents.tolist(),
        "load_seconds": round(loaded - start, 3), "encode_seconds": round(encoded - loaded, 3),
        "extract_seconds": round(extracted - extract_start, 3),
        "elapsed_seconds": round(encoded - start + time.perf_counter() - extract_start, 3),
        "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    }
    (out / "inference.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "weights", "image", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--resolution", type=int, nargs="+", default=[96], choices=(64, 96, 128))
    cli.add_argument("--threads", type=int, default=2)
    cli.add_argument("--chunk", type=int, default=8192)
    cli.add_argument("--keep-frame", action="store_true", help="Preserve the supplied matched crop framing")
    run(cli.parse_args())

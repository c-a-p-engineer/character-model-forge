# TripoSR: optional CPU blockout from one image

This is an optional starting point for the **rough volume, pose and silhouette** of organic or anime-style characters. It is not the Forge default, a reusable humanoid rig, a production base mesh, a VRM exporter, or a replacement for the independent visual checks. For new hard-surface assets, follow the [mechanical route](robot-procedural-modeling.md). Skip this route if no image-to-mesh generator is allowed or there is no approved input image.

## What to do

1. Keep the source unchanged and record its rights and hash. Prefer one clean straight-on full-body A-pose with separated limbs, visible hands and feet, and no overlapping props. Isolate the silhouette with an RGBA mask; inspect edges, gaps between limbs and any cast shadow. Neutral grayscale is an option, not a requirement. A contact sheet is not a multi-view input: use separate approved side and rear drawings to review and correct the result, not tiled into the input image.
2. Run the whole-body pass first. Use it only if the joint gaps, relative proportions and front/side/rear volumes are plausible. When the face matters, run a separate crop of the same image with the head, hair outline and a short neck. Compare detail and identity before accepting the crop. Cropping increases how much of the input and reconstruction grid the head occupies; it is not proof that the hidden geometry is correct. Mark sides not visible in the input as inferred.
3. Preserve both raw outputs. For a hybrid candidate, align axes, scale and front/side landmarks, remove the low-detail head, and inspect neck/collar overlap and gaps from multiple sides. Overlapped head and body meshes are a static sketch, not a sewn surface. In Blender rebuild topology and insertion seams, model independent eyes, lids, mouth and fingers as needed, and then rig or follow the [target VRM checks](vrm-workflow.md). Do not attach the raw study to a production rig and call it finished.
4. Reload the actual GLB, check orientation, silhouette, normals, stray pieces and open edges, and retain front, oblique, side and rear views. A watertight result is neither the same as a clean surface nor evidence of animation readiness. Use [the reference-led review](reference-led-modeling.md) before changing the accepted asset. Save the executed inputs, versions, comparison and known limits outside the public skill when they contain private project imagery.

## Reproduce the local CPU path

- [TripoSR upstream MIT source](https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871), commit `107cefdc244c39106fa830359024f6a2f1c78871`. Review upstream code before running; do not install or run third-party agent instructions.
- Get `config.yaml` and `model.ckpt` from the [pinned Stability AI model](https://huggingface.co/stabilityai/TripoSR/tree/5b521936b01fbe1890f6f9baed0254ab6351c04a). The checkpoint is 1,677,246,742 bytes; compare its hash to the upstream LFS object: `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`. Get only `config.json` from [DINO's pinned revision](https://huggingface.co/facebook/dino-vitb16/blob/f205d5d8e640a89a2b8ef0369670dfc37cc07fc2/config.json); SHA-256 `b87c0270b97db085fd82cf114a761fd0f62ae7914fbd407c752a2260646b689c`. No additional DINO weights are needed for this runner. Do not use a third-party checkpoint.
- Isolated Linux Python 3.12; tested with torch `2.7.1+cpu`, transformers `4.48.3`, OmegaConf `2.3.0`, scikit-image `0.25.2`, Pillow, NumPy, einops and trimesh. Record exact installed versions in the run log. These are optional dependencies, not Forge's standard requirements. In this path scikit-image substitutes for native torchmcubes when that package is absent; record which ran. The local runner forces offline and weights-only loading, does not perform background removal, and preserves a 512 px copy of the actual input used.

```bash
# From the Forge root; use a fresh output directory and an isolated Python environment.
HF_HOME=/absolute/work/new-run/hf-cache python scripts/triposr_blockout.py \
  --src /absolute/reviewed/TripoSR --weights /absolute/pinned/weights \
  --dino /absolute/pinned/dino/config.json --image /absolute/input-a-pose.png \
  --out /absolute/work/new-run/body-rough.glb --res 256 --threads 6 --chunk 8192
```

Run the same command with a separate head crop and output name only when the body pass fails the face review. Use a hard time bound and lower the resolution or choose procedural modeling if resources are tight. Do not send the source to a hosted demo as a fallback without authorization.

## Observed scope

A headless CPU trial used a grayscale front A-pose and a head-only crop from the same illustration with mesh extraction resolution 256. The CPU runs including process startup took about 44 s for the body and 37 s for the head, excluding dependency/weight retrieval and rendering. The crop recovered readable eyes and a mouth shape lost in the body pass; the rear hair was inferred and the head mesh was not watertight. A separate static head/body placement reloaded in Blender as two colored meshes. No seam welding, animation, VRM export or universal quality or performance result is implied.

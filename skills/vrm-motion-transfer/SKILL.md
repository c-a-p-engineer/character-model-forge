---
name: vrm-motion-transfer
description: Compare one VRMA animation on two VRM 1.0 humanoids with synchronized playback and reproducible ankle, knee, and wrist measurements. Use for reusing locomotion and checking proportion changes, not for generating a character or proving mesh collision safety.
---

# VRM Motion Transfer

Goal: decide whether an existing clip transfers acceptably or needs a targeted change. Use the same VRMA bytes, clip index, timeline, ground and camera on both targets. Do not change the models to hide a retarget defect.

1. Keep the original Blender action and private production assets intact. Start with one cycle; export it independently as VRMA 1.0 with mapped humanoid rotations and hips translations. Add a second target with deliberately different leg proportions. Inspect whether toe, finger and auxiliary motion survives export; do not assume all Blender controls map to VRMA. If starting from no authored clip, use Forge's `scripts/vrma_gait.py SOURCE.vrm run OUT.vrma` for an original synthetic locomotion sample, not as an exporter of an existing authored performance.
2. From this skill directory run `npm ci --ignore-scripts`, then `python3 -m http.server 8768 --bind 127.0.0.1`. Open `http://127.0.0.1:8768/preview.html`; choose one `.vrma` and two self-contained `.vrm` files. This local viewer does not upload assets. Use the slider to pause at plant, toe-off, flight and next plant. Compare side and front views; use the bone overlay to distinguish tracking from skinning.
3. Save the JSON report. Ankle height is relative to the target's rest ankle; knee peak is relative to the target's hip joint; the palm score is a wrist orientation proxy (+1 up, −1 down) assuming a correct T-pose. These are joint-level checks, not mesh-sole contact, measured palm normals or an interference verdict. For a production delivery, inspect actual soles, cuffs, hands and auxiliary motion in the intended viewer. Note the viewer or clip not tested. For long or layered clothing, apply the [garment–limb penetration gate](../../references/avatar-deformation.md#check-skinned-clothing-against-the-body) to the final skinned meshes; include the actual thigh, shin and boot liner even when ankle metrics pass.
4. Enable **Forgeの足接地メタデータを使う** only when the Forge in-place clip has the documented stance fraction and treadmill speed. The tool compensates for each target's hips-height scale; report that assumption. It does not infer contact for an arbitrary clip or hold an identical treadmill speed across targets. For a fixed-speed acceptance test, use an explicit ground reference and measure against that fixed speed separately. Do not pick an arbitrary floor from the first frame.
5. Keep the common timeline and report one of: reusable as is, reusable with contact or wrist correction, or rig-specific only. A larger difference on the second rig is a review finding, not automatically a failure. If fixed target skin or footwear looks wrong, disclose it even when bone numbers are plausible.

## Reproduce the smoke test

Run `python3 fixture.py demo`, then from the Forge checkout run `python3 scripts/vrma_gait.py PATH/TO/demo/neutral-long-leg.vrm run PATH/TO/demo/run.vrma` (NumPy and SciPy). From this directory run:

```sh
node scripts/smoke.mjs demo/run.vrma demo/neutral-long-leg.vrm demo/neutral-short-leg.vrm
```

The generated fixtures contain only bones. Two visibly different proportions replay the same 0.76-second clip; the long-leg source is close to planted and the short-leg target drifts more. This test does not use or publish production models. Browser checks use locally served Three.js / Three-VRM pinned by the lockfile. The first version supports embedded VRM/VRMA 1.0 GLBs up to 64 MiB per file and motion clips up to 30 seconds; it needs WebGL.

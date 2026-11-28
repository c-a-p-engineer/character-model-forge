# External head study

The head lab compares actual Blender geometry on CPU using one orthographic camera, five azimuths, shared studio lights and a transparent background. Four candidates and an unfitted donor reference are generated in one process. Color views use each backend's native Blender materials. Clay views and a wireframe isolate the underlying geometry. The comparison uses the 4-head Forge checkpoint at `57345e6`; the production generator and original assets have no experimental donor dependency.

## Candidates and visual findings

| ID | Construction | Vertices | Triangles | Morphs | Five renders (s) | Visual finding |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| A | Current Forge checkpoint head and hair | 17,123 | 33,732 | 19 | 16.33 | Closest to the illustration's eye ink and mouth styling. The clay profile shows that most of the face remains a closed egg-shaped surface, with features on top. |
| B | Vivi face, hair and hair underlay fitted to Forge's face dimensions and feature rows | 11,915 | 15,220 | 41 | 16.31 | Modelled eyelid apertures, ears, mouth and jaw read clearly at 45° and in profile. The donor round eyes, hairstyle, triangular chin and facial paint differ from the illustration. The clay face ends behind the ears. Its donor scalp and hair normally cover that opening. |
| C | AniForge bmesh head, face cards, cap and hair locks with a local unit correction | 1,412 | 2,312 | 3 | 12.20 | The procedural bob shell obscures the eyes in this preset. The bands come from the hair shader's hard height-driven highlight. With hair hidden the skull still reads as a revolved form and the isolated nose remains visible from the side. |
| D | Fitted Vivi face with tinted red irises and Forge's tapered hair | 13,982 | 26,348 | 41 | 15.43 | Profile and 45° improve the impression of an actual face. Hair silhouette and palette are closer to the illustration than B. The round donor eyelids, weaker facial linework, pointed chin and hair-to-face seam still need correction. The test head ends at the jaw. |
| R | Licensed Vivi reference with native proportions and uniform display scaling | 11,915 | 15,220 | 41 | 15.79 | Reference for sculpted openings and how actual scalp, facial mesh and independent hair assemble. A different character and style for comparison. |

Keep **A** as the deliverable VRM and **D** as the head integration candidate. D uses 21.9% fewer head triangles in this scene. D's blink and `a` expressions visibly close the modelled eyelids and open the mouth. The head scene preserves the donor bone weights and does not transfer the face to the Forge humanoid. VRM 1.0 export, independent viewer playback, jaw and neck deformation, viseme blends, and aggregate commercial-quality scoring remain open for D. The existing A avatar remains 45,966 triangles and 1,976,040 bytes, with zero glTF Validator errors and warnings on replay.

Vivi is 18,089,136 bytes on disk (VRM0). The face material islands use 1,342 triangles for skin, 496 for mouth, 384 for eye lines, 224 for eyelashes, 96 for whites, 192 for irises, 192 for highlights, 160 for brows, and 64 for an extra eye layer. These come from the imported geometry, after the core Blender glTF importer welds compatible vertices. The painted surface and facial appendages retain their existing UVs. Face morph names, connectivity, UV entries and weight entries were checked for exact equality before and after fitting. Shape coordinates were remapped in their original coordinate system, with custom normals regenerated. That structural equality does not detect intersections. Use the clay, wireframe and expression renders for complementary evidence. Full normalized weight validation, the face-to-scalp contact envelope, and motion-related normal checks remain to be implemented for the candidate.

AniForge's README reports about 7,200 vertices and 98% quads. This four-head bob preset measured 6,492 vertices and 5,547 of 5,648 polygons as quads (98.2%) across the procedural head, face, hair, base body and clothes. The result is before subdivision and outline modifiers and excludes rigs and scenery. It is configuration-specific, so the 7,200 count does not directly reproduce. The 2,312 triangle count in the table covers the head only.

## Fit and quality decisions

- The target comes from the existing Forge skin bounds and annotated eye and mouth object rows. The original face art is shown beside the candidates. Landmark detection directly from the input PNG is not implemented in this head lab. Reference depth is unobserved. The fitter preserves donor depth-to-width ratio until capped by the target envelope.
- Inspect the iris position relative to the skull depth before fitting. Vivi's Blender import required a 180° correction relative to Forge. The first comparison accidentally placed the donor's back toward the front camera, where D looked like a faceless hair shell. A face-bearing front frame is now a visual gate.
- Scale width and depth linearly. Remap height through the chin, two feature rows, and crown with monotone cubic interpolation. Transform the absolute morph coordinates with the same map. A CPU, shape-preserving remap is quick and avoids row reversal, but moves entire rows and cannot correct individual eyelid corners, cheek curvature or neck junctions.
- Pinned AniForge generates an isolated nose component 1.000 m long for this preset because its lathe profile uses axial values 0 through 1 before rotating into the face. Its outlier depth compressed all other parts during registration. The adapter validates the outlier, finds its connected component, and scales its axial depth to 0.0171 m, retaining cross-section and connectivity. Hair occlusion remained after the repair. A shader-only change would remove bright bands while leaving the occlusion. The head lab deliberately records the unsubdivided geometry control; the pinned upstream add-on's final subdivided silhouette is outside that result.
- One front image and a transcribed rig are available for the fixture. There are no aligned original side and rear PNGs in this checkout. Additional-view A–E ablations, independent measurement of hidden scalp shape, and held-out character fitting remain unmeasured. A clay render demonstrates that the unseen donor profile still reproduces the donor's design.
- Keep the [four-band density baseline and MToon/Unlit controls](anime-3d-modeling.md) before making a shader or topology change. They use identical geometry families and camera settings across their controls. The head lab compares different topology families, so the triangle counts give resource context only.

## CPU replay

Use Blender 4.3.2 and the Python/Pillow installation in the project README. On a headless Linux run, EEVEE used Mesa software rendering, four samples, and Blender `-t 4`. The 360 × 360 run prepared the comparison in 1.65 s. The five color-view sets took about 76 s combined, plus six seconds for both expressions and the clay and wireframe renders. Times depend on shader cache and CPU. Cycles denoising did not work in this build of Blender and AniForge uses the EEVEE-only Shader to RGB node. The documented run uses EEVEE and Workbench. The studies produce PNGs, SVG and JSON. The standalone D Blender file is 2,209,296 bytes. Reopening it found 23 visible meshes, two source armatures and packed textures. Its front render reproduced the original D preview pixel for pixel. A and Vivi sizes record their complete source VRMs. B and C remain scene-only comparisons.

Recover A's `.blend` and VRM from the orbital/rear-flow checkpoint archive or [regenerate it](anime-3d-modeling.md#orbital-relief-and-rear-strand-flow). Obtain the exact Vivi binary and reviewed AniForge revision from [the research inventory](external-research.md). The loader rejects donor checksum mismatches, AniForge revisions other than the pinned commit, and tracked local changes. The network is needed only to acquire source inputs and can be disconnected for the commands below.

```bash
LIBGL_ALWAYS_SOFTWARE=1 blender -b output/anime-face-flow/stylized-avatar.blend -t 4 \
  --python-exit-code 1 --python scripts/external_head_study.py -- \
  --out output/external-head-study --size 360 \
  --config examples/experiments/blonde-red-eyes-head-study.json \
  --donor /path/to/Vivi.vrm --aniforge /path/to/AniForge \
  --baseline-vrm output/anime-face-flow/stylized-avatar.vrm
python scripts/external_head_sheets.py output/external-head-study \
  examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png --head-fraction .37
PYTHONPATH=scripts python -m unittest discover -s tests -v
```

Pass `--preview-blend output/external-head-study/hybrid-head.blend` to save a standalone D scene in place of the render sweep. The preview command only needs the baseline Blender project, fixture configuration and Vivi. The measurements below remain in the render report. The build passed all 20 repository tests, including three new cases for feature correspondences, monotonicity under tightly spaced landmarks and invalid inputs.

The survey preserves the original asset and diagnostic captures. A/B/C/D and Vivi each have five color previews. The clay and wireframe sheets cover A/B/C, with D sharing B's face mesh. The UV SVG uses Vivi's skin island. The report includes timings and the per-material/mesh breakdown. B and D are derived from Vivi by pixiv Inc. (CC0). C uses AniForge by the AniForge Contributors (MIT).

## Next implementation

1. Fit the donor eyelid corners and cheek/chin outline to reference landmarks, with verification against original art at 0° and 45°. Recover the eyelash and iris artwork on donor UVs without repainting whites or restricting blink. Use side and rear art when matching inputs become available.
2. Close the face-to-scalp and neck seams while keeping the hair roots separate. Check that fitted expression deltas preserve a closed blink and an unobstructed mouth through intermediate shapes. Reject excessive stretch and hair intersection. Compare the next candidate with D and A on a held-out character.
3. Once the head passes the visual gate, map its facial weights and expressions to the Forge full-body rig and test VRM 1.0 export with a separate viewer. Run the existing MToon/Unlit and motion baselines against the same topology. Expand the density and A–E input comparisons once the aligned inputs and second character are available.

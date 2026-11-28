# Blonde / red eyes — reference fixtures

Three AI-generated reference illustrations supplied by the repository owner for model-generation experiments. Original PNG bytes are preserved.

| File | Intended proportion | Role |
| --- | --- | --- |
| [blonde-red-eyes-4heads.png](blonde-red-eyes-4heads.png) | 4 heads | Primary development fixture |
| [blonde-red-eyes-2heads.png](blonde-red-eyes-2heads.png) | 2 heads | Chibi regression fixture |
| [blonde-red-eyes-6heads.png](blonde-red-eyes-6heads.png) | 6 heads | Longer-limbed regression fixture |

The numbers describe generation targets, not measured head-to-body ratios. Measure actual image geometry when building a rig. These are independent illustrations of the same design concept (short blonde hair, red eyes, white T-shirt, dark shorts, clog sandals), not pixel-identical rescalings or verified orthographic views.

Use each PNG as an immutable reference. Inspect its actual alpha channel and silhouette before processing; do not assume perfect transparency or infer hidden anatomy as fact. Keep any masks, reconstructed parts, landmarks, rigs, renders and reports in separate output directories. Develop on the four-head fixture, then run the same general pipeline on the two- and six-head fixtures. Per-image annotations are allowed if explicit and separate from reusable code.

## Four-head dataset

The four-head set includes the [front](blonde-red-eyes-4heads.png), [side](blonde-red-eyes-4heads-side.png), and [rear](blonde-red-eyes-4heads-back.png) illustrations. The two supplemental views preserve the original 1024 × 1536 PNGs supplied in `four-head-side-back.zip`. Their alignment and projection remain unverified. Check pose and landmarks before using them for mesh fitting.

The four-head dataset pairs the [front illustration](blonde-red-eyes-4heads.png) with its [part and joint guide](rig-4heads.json). The [3D detail landmarks](rig-4heads-detail.json) were transcribed visually from the displayed skeleton. The original color-coded part map and skeleton PNGs remain pending.

See [manifest.json](manifest.json) for source provenance and Git blob identifiers. These images were uploaded by the repository owner for testing. No additional asset license is asserted here; see the repository's license policy before redistribution outside its intended use.
